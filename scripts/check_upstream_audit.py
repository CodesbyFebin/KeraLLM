"""Check that every uploaded repository reference has an auditable disposition."""
import collections
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "docs/roadmap"
NAME = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
DECISIONS = {"new-integration", "existing-integration", "existing-optional", "reference-only",
             "license-review", "unresolved", "archived-reference"}


def main():
    candidates = json.loads((CATALOG / "upstream-candidates.json").read_text())
    audit = json.loads((CATALOG / "upstream-audit.json").read_text())
    expected = {r["requested"].casefold(): r for r in candidates["repositories"]}
    actual = {r["requested"].casefold(): r for r in audit["repositories"]}
    assert len(expected) == len(actual) == len(audit["repositories"]) == 146
    assert set(expected) == set(actual) and candidates["sources"] == audit["sources"]
    refs = [(ref["source"], ref["row"]) for r in actual.values() for ref in r["references"]]
    assert len(refs) == len(set(refs)) == 200
    assert set(refs) == {(source, i) for source in ("competitive", "platform") for i in range(1, 101)}
    packages = json.loads((ROOT / "apps/web/package.json").read_text())["dependencies"]
    requirements = (ROOT / "training/v3/requirements.txt").read_text().splitlines()
    for key, row in actual.items():
        assert NAME.fullmatch(row["requested"])
        assert expected[key]["references"] == row["references"]
        assert row["decision"] in DECISIONS and row["reason"]
        assert row["status"] in {"verified", "not_found_or_inaccessible", "unverified"}
        effective = row if row["status"] == "verified" else row.get("alternative", {})
        if effective.get("status") == "verified":
            assert NAME.fullmatch(effective["canonical"])
        if row["decision"] in {"new-integration", "existing-integration", "existing-optional"}:
            assert (ROOT / row["evidence"]).is_file()
        if row["decision"] == "new-integration":
            assert effective["status"] == "verified" and effective["license"] in {"MIT", "Apache-2.0"}
            package = row["package"]
            if "==" in package:
                assert package in requirements
            else:
                name, version = package.rsplit("@", 1)
                assert packages[name] == version
        if row["decision"] == "unresolved":
            assert effective.get("status") != "verified"
    counts = collections.Counter(r["decision"] for r in actual.values())
    assert counts["new-integration"] == 5
    print("PASS: 200 numbered references, 146 distinct names;", dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
