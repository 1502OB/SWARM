"""Add one bookmark per page to a combined Revit sheet-set PDF whose sheets use several number prefixes (e.g. B-P + S-P).

usage: python tools/bookmark_multi.py <in.pdf> <out.pdf> <sheets.json> <prefix>[,<prefix>...]
  sheets.json: a list of {"number": ..., "name": ...} or a snapshot JSON with revit.sheets (run snapshot).
  Each page's sheet number is the regex match set in the LARGEST font (the title block, as tools/bookmark_set.py);
  every page must resolve to a distinct known sheet number. Bookmark title: "<number> - <name>". Never overwrites out.
"""
import json
import os
import re
import sys

import pymupdf as fitz

src, out, sj, prefixes = sys.argv[1:5]
if os.path.exists(out):
    sys.exit("out exists: " + out)
d = json.load(open(sj, encoding="utf-8"))
sheets = d["revit"]["sheets"] if isinstance(d, dict) else d
names = {s["number"].strip(): s["name"].strip() for s in sheets}
rx = re.compile("(" + "|".join(re.escape(p) for p in prefixes.split(",")) + r")\d\.\d\d")


def sheet_number(pg):
    hits = []
    for b in pg.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            for sp in ln["spans"]:
                for m in rx.finditer(sp["text"]):
                    hits.append((round(sp["size"], 1), sp["bbox"][2] + sp["bbox"][3], m.group(0)))
    if not hits:
        return None
    hits.sort(reverse=True)
    return hits[0][2]


doc = fitz.open(src)
toc, seen, bad = [], set(), []
for i, pg in enumerate(doc):
    n = sheet_number(pg)
    if n is None or n not in names or n in seen:
        bad.append((i + 1, n))
        continue
    seen.add(n)
    toc.append([1, n + " - " + names[n], i + 1])
if bad:
    sys.exit("unresolved pages: " + repr(bad))
doc.set_toc(toc)
doc.save(out)
print("bookmarks", len(toc), "pages", len(doc), "->", out)
for t in toc:
    print(t[2], t[1])
