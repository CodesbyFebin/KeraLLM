"""Refresh a bounded, independent CC0 geography corpus. Never reads benchmarks.
Run explicitly with network access; review the diff before committing.
"""
import json
import pathlib
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
PROPERTIES = ("P31", "P17", "P36", "P37", "P47", "P131", "P30", "P361", "P610", "P206", "P194", "P208")
USER_AGENT = "KeraLLM/4.0 (https://github.com/CodesbyFebin/KeraLLM; offline CC0 geography)"
cache = {}

def entity(qid):
    if qid not in cache:
        url = f"https://www.wikidata.org/wiki/Special:EntityData/{qid}.json"
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=40) as response:
            cache[qid] = json.load(response)["entities"][qid]
    return cache[qid]

def label(qid, lang):
    item = entity(qid)
    return item["labels"].get(lang, item["labels"].get("en", {"value": qid}))["value"]

def main():
    subject = entity("Q1186")
    rows = []
    for prop in PROPERTIES:
        for claim in subject["claims"].get(prop, []):
            if claim["rank"] == "deprecated" or claim.get("qualifiers"):
                continue
            value = claim["mainsnak"].get("datavalue", {}).get("value", {})
            if not isinstance(value, dict) or "id" not in value:
                continue
            target = value["id"]
            rows.append({
                "id": claim["id"], "subject": "Q1186", "property": prop, "object": target,
                "text": {lang: f"{label('Q1186', lang)} — {label(prop, lang)}: {label(target, lang)}."
                         for lang in ("en", "ml")},
                "source": f"https://www.wikidata.org/wiki/Q1186?oldid={subject['lastrevid']}",
                "license": "CC0-1.0",
            })
    payload = {"source": "Wikidata structured data", "license": "CC0-1.0",
               "licenseUrl": "https://www.wikidata.org/wiki/Wikidata:Licensing",
               "revision": subject["lastrevid"], "records": rows,
               "entityRevisions": {key: value["lastrevid"] for key, value in sorted(cache.items())}}
    (HERE / "kerala-wikidata.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Imported {len(rows)} independently sourced statements")

if __name__ == "__main__":
    main()
