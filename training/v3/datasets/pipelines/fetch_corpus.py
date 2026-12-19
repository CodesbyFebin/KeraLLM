#!/usr/bin/env python3
"""Fetch a real Malayalam corpus from ml.wikipedia.org API.

Polite crawling: serial requests, 150ms gap, polite User-Agent, capped volumes.
Categories chosen to cover KeraBench domains: history, geography, culture,
science/tech, literature, Kerala-specific topics.

Writes: raw JSONL (one record per article) with provenance fields.
"""

import json
import os
import sys
import time
import urllib.parse
import urllib.request

API = "https://ml.wikipedia.org/w/api.php"
UA = os.environ.get("KERALLM_CRAWLER_USER_AGENT", "KeraLLM-dataset-builder/0.1 (https://github.com/CodesbyFebin/KeraLLM)")
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "raw")
os.makedirs(OUT_DIR, exist_ok=True)
OUT = os.path.join(OUT_DIR, "mlwiki_raw.jsonl")


def api(params, retries=3):
    params = {**params, "format": "json"}
    url = API + "?" + urllib.parse.urlencode(params)
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            if i == retries - 1:
                print("  FAILED", url[:120], e, file=sys.stderr)
                return None
            time.sleep(2 * (i + 1))


# ---- seed categories -> real category members ----
# Category names on ml.wikipedia (verified naming: 'വർഗ്ഗം:' prefix)
SEED_CATEGORIES = [
    "കേരളത്തിന്റെ ചരിത്രം",  # Kerala history
    "കേരളത്തിലെ ജില്ലകൾ",  # Kerala districts
    "കേരളത്തിലെ നഗരങ്ങൾ",  # Kerala cities
    "മലയാളം സാഹിത്യം",  # Malayalam literature
    "മലയാളം സിനിമ",  # Malayalam cinema
    "കേരളത്തിലെ ഉത്സവങ്ങൾ",  # Kerala festivals
    "കേരളത്തിലെ നദികൾ",  # Kerala rivers
    "ഇന്ത്യയുടെ ചരിത്രം",  # Indian history
    "ജീവശാസ്ത്രം",  # biology
    "ഭൗതികശാസ്ത്രം",  # physics
    "രസതന്ത്രം",  # chemistry
    "ഗണിതശാസ്ത്രം",  # mathematics
    "കമ്പ്യൂട്ടർ സയൻസ്",  # computer science
    "ലോകഭൂഗോളം",  # world geography
]
# high-value direct articles
SEED_TITLES = [
    "കേരളം",
    "മലയാളം",
    "മലയാള ഭാഷ",
    "തിരുവനന്തപുരം",
    "കൊച്ചി",
    "കോഴിക്കോട്",
    "തൃശ്ശൂർ",
    "കോട്ടയം",
    "ആലപ്പുഴ",
    "മലപ്പുറം",
    "പാലക്കാട്",
    "കണ്ണൂർ",
    "കൊല്ലം",
    "പത്തനംതിട്ട",
    "ഇടുക്കി",
    "വയനാട്",
    "കാസർഗോഡ്",
    "ഏറണാകുളം",
    "ഓണം",
    "വിഷു",
    "തൃശ്ശൂർ പൂരം",
    "കഥകളി",
    "മോഹിനിയാട്ടം",
    "കേരള സദ്യ",
    "അതിരപ്പള്ളി വെള്ളച്ചാട്ടം",
    "മുന്നാർ",
    "ആലപ്പുഴ കായൽ",
    "പെരിയാർ (നദി)",
    "കേരള ചരിത്രം",
    "ചേര സാമ്രാജ്യം",
    "തിരുവിതാംകൂർ",
    "കൊച്ചിൻ രാജ്യം",
    "മാപ്പിള ലഹള",
    "കേരളത്തിലെ കമ്മ്യൂണിസ്റ്റ് പ്രസ്ഥാനം",
    "ഐ. ടി. ഐ. ഒ. പനമ്പില്ലി",
    "വള്ളംകളി",
    "കളരിപ്പയറ്റ്",
    "ആയുർവേദം",
    "കേരള വാസ്തുവിദ്യ",
    "എം. ടി. വാസുദേവൻ നായർ",
    "ഒ. വി. വിജയൻ",
    "വൈക്കം മുഹമ്മദ് ബഷീർ",
    "തകഴി ശിവശങ്കരപ്പിള്ള",
    "എസ്. കെ. പൊറ്റെക്കാട്ട്",
    "കേരള സാഹിത്യ അക്കാദമി",
    "മലയാള സാഹിത്യം",
    "ജ്ഞാനപീഠം",
]


def category_members(cat, limit=120):
    members, cont = [], None
    while len(members) < limit:
        params = {
            "action": "query",
            "list": "categorymembers",
            "cmtitle": "വർഗ്ഗം:" + cat,
            "cmlimit": "max",
            "cmtype": "page",
        }
        if cont:
            params["cmcontinue"] = cont
        d = api(params)
        if not d:
            break
        for m in d["query"]["categorymembers"]:
            t = m["title"]
            if not t.startswith(("വർഗ്ഗം:", "പ്രത്യേകം:", "ഫയൽ:", "വിക്കിപീഡിയ:", "സഹായം:", "അംഗം:")):
                members.append(t)
        cont = d.get("continue", {}).get("cmcontinue")
        if not cont:
            break
    return members[:limit]


def fetch_extract(title):
    d = api(
        {
            "action": "query",
            "prop": "extracts|revisions",
            "explaintext": 1,
            "rvprop": "timestamp|revid",
            "titles": title,
        }
    )
    if not d:
        return None
    for p in d["query"]["pages"].values():
        if "missing" in p:
            return None
        text = p.get("extract", "")
        if not text:
            return None
        rev = (p.get("revisions") or [{}])[0]
        return {
            "id": "mlwiki-" + str(p.get("pageid", "")),
            "title": p["title"],
            "text": text,
            "url": "https://ml.wikipedia.org/wiki/" + urllib.parse.quote(p["title"].replace(" ", "_")),
            "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "revision_id": rev.get("revid"),
            "revision_ts": rev.get("timestamp"),
            "source": "ml.wikipedia.org",
            "license": "CC BY-SA 4.0 (Wikipedia content)",
        }


def main():
    titles = list(SEED_TITLES)
    print("Collecting category members...")
    for cat in SEED_CATEGORIES:
        ms = category_members(cat)
        print(f"  {cat}: {len(ms)} members")
        titles.extend(ms)
        time.sleep(0.15)
    # dedupe, keep order
    seen = set()
    ordered = []
    for t in titles:
        if t not in seen:
            seen.add(t)
            ordered.append(t)
    print(f"Total unique titles: {len(ordered)}")

    docs, errors = [], 0
    with open(OUT, "w", encoding="utf-8") as f:
        for i, t in enumerate(ordered):
            rec = fetch_extract(t)
            if rec and len(rec["text"]) >= 500:  # keep substantive articles only at RAW stage
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                docs.append(rec)
            else:
                errors += 1
            if (i + 1) % 50 == 0:
                print(f"  {i + 1}/{len(ordered)} fetched, {len(docs)} kept")
            time.sleep(0.15)  # ~6-7 req/s max, serial

    total_chars = sum(len(d["text"]) for d in docs)
    print(
        f"\nDONE: {len(docs)} articles, {errors} skipped/errors, {total_chars:,} chars "
        f"({total_chars / 1024 / 1024:.2f} MB)"
    )
    print("wrote", OUT)


if __name__ == "__main__":
    main()
