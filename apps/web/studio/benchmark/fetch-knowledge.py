"""Build the attributed KeraKnowledge corpus from Wikipedia (CC BY-SA 4.0).

Fetches the plain-text introduction of selected Kerala topics from the English
and Malayalam Wikipedia APIs and stores each passage with its source URL, license
and retrieval date. Re-run to refresh the corpus.
"""
import datetime
import json
import pathlib
import time
import urllib.parse
import urllib.request

EN = ["Kerala", "Thiruvananthapuram", "Kochi", "Kerala backwaters", "Onam", "Malayalam",
      "Western Ghats", "Vembanad Lake", "Kathakali", "Sabarimala", "Periyar River", "Idukki district"]
ML = ["കേരളം", "തിരുവനന്തപുരം", "ഓണം", "മലയാളം", "കഥകളി", "ഇടുക്കി ജില്ല"]
LICENSE = "CC BY-SA 4.0"
UA = "KeraLLM-KeraKnowledge/1.0 (offline corpus builder)"


def fetch(lang, title):
    params = {"action": "query", "prop": "extracts|info", "explaintext": 1, "exintro": 1,
              "redirects": 1, "inprop": "url", "format": "json", "titles": title}
    url = f"https://{lang}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode())
    page = next(iter(data["query"]["pages"].values()))
    text = " ".join((page.get("extract") or "").split())
    if len(text) > 900:
        cut = text[:900]
        text = cut[: cut.rfind(". ") + 1] if ". " in cut else cut
    return {"title": page.get("title", title), "url": page.get("fullurl", f"https://{lang}.wikipedia.org/wiki/{urllib.parse.quote(title)}"),
            "text": text}


def main():
    rows, today = [], datetime.date.today().isoformat()
    for lang, titles in (("en", EN), ("ml", ML)):
        for title in titles:
            time.sleep(4)
            try:
                page = fetch(lang, title)
            except Exception as exc:  # pragma: no cover - network path
                print("skip", lang, title, exc)
                continue
            if len(page["text"]) < 40:
                print("skip (empty)", lang, title)
                continue
            rows.append({"id": f"kera-{len(rows) + 1:02d}", "lang": lang, **page,
                         "source": "Wikipedia", "license": LICENSE, "retrieved": today})
    out = pathlib.Path(__file__).with_name("knowledge") / "kerala-corpus.jsonl"
    out.parent.mkdir(exist_ok=True)
    if not rows:
        raise SystemExit("no passages fetched; existing corpus left untouched")
    out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    print(f"wrote {len(rows)} passages to {out}")


if __name__ == "__main__":
    main()
