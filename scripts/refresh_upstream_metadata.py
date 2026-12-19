"""Explicit online refresh of candidate metadata. Never installs repository code.

Writes a separate review snapshot, not the curated audit/decisions.
Uses publicly available GitHub REST metadata and falls back to public pages.
"""
import argparse
import concurrent.futures
import datetime
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def fetch(url, accept, limit=5_000_000):
    req = urllib.request.Request(url, headers={"User-Agent": "KeraLLM-upstream-audit/1.0", "Accept": accept})
    with urllib.request.urlopen(req, timeout=20) as response:
        data = response.read(limit + 1)
        if len(data) > limit:
            raise ValueError("Response exceeds limit")
        return response.status, data.decode("utf-8")


def find_license(obj):
    if isinstance(obj, dict):
        if {"license", "isArchived", "isPrivate"} <= obj.keys():
            return obj
        values = obj.values()
    elif isinstance(obj, list):
        values = obj
    else:
        return None
    for value in values:
        found = find_license(value)
        if found is not None:
            return found
    return None


def lookup(name):
    if not NAME.fullmatch(name):
        raise ValueError("Invalid repository name")
    api = "https://api.github.com/repos/" + name
    page = "https://github.com/" + name
    result = {"requested": name, "status": "unverified", "metadata_url": api, "page_url": page}
    try:
        code, data = fetch(api, "application/vnd.github+json")
        obj = json.loads(data)
        license_info = obj.get("license") or {}
        result.update(status="verified", http_status=code, canonical=obj["full_name"],
                      license=license_info.get("spdx_id"), archived=obj.get("archived"),
                      default_branch=obj.get("default_branch"), verification="github_rest_api")
        return result
    except urllib.error.HTTPError as exc:
        result["http_status"] = exc.code
    except (OSError, KeyError, ValueError) as exc:
        result["api_error_type"] = type(exc).__name__
    try:
        code, html = fetch(page, "text/html")
        result["page_status"] = code
        match = re.search(r'<script type="application/json" data-target="react-app.embeddedData">(.*?)</script>', html, re.S)
        if not match:
            raise ValueError("Repository metadata missing")
        payload = json.loads(match.group(1))["payload"]
        repo = payload["codeViewLayoutRoute"]["repo"]
        meta = find_license(payload) or {}
        license_info = meta.get("license") or {}
        result.update(status="verified", canonical=repo["ownerLogin"] + "/" + repo["name"],
                      license=license_info.get("spdxId"), archived=repo.get("isArchived", meta.get("isArchived")),
                      default_branch=repo.get("defaultBranch"), verification="github_repository_page")
    except urllib.error.HTTPError as exc:
        result["page_status"] = exc.code
        if exc.code == 404:
            result["status"] = "not_found_or_inaccessible"
    except (OSError, KeyError, ValueError) as exc:
        result["page_error_type"] = type(exc).__name__
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New snapshot for human review")
    args = parser.parse_args()
    candidates = json.loads((ROOT / "docs/roadmap/upstream-candidates.json").read_text())["repositories"]
    names = sorted({r["requested"] for r in candidates} | {r["alternative_candidate"] for r in candidates if "alternative_candidate" in r})
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lookup, names))
    # Refuse to overwrite the curated decision files.
    if args.output.resolve() in {(ROOT / "docs/roadmap/upstream-audit.json").resolve(),
                                 (ROOT / "docs/roadmap/upstream-candidates.json").resolve()}:
        parser.error("Choose a separate refresh snapshot")
    args.output.write_text(json.dumps({"checked_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                                      "repositories": results}, indent=2) + "\n", encoding="utf-8")
    print("Checked", len(names), "distinct submitted and candidate paths; review differences before promotion")


if __name__ == "__main__":
    main()
