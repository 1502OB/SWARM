"""Add one bookmark per page to a combined Revit sheet-set PDF.

usage: python tools/bookmark_set.py <in.pdf> <out.pdf> <names_dir> <prefix>
  names_dir/<SheetNumber>/Sheet-<name>.pdf supplies the sheet titles (e.g. visual/20261110/SET).
  Each page's sheet number (prefix + d.dd) is the match in the largest font (the title block), not a cross-reference;
  the numbers are checked to be in ascending order with no duplicates.
"""
import glob
import os
import re
import sys

import pymupdf as fitz

src, out, names_dir, prefix = sys.argv[1:5]
names = {}
for f in glob.glob(os.path.join(names_dir, prefix + "*", "*.pdf")):
    num = os.path.basename(os.path.dirname(f))
    n = os.path.splitext(os.path.basename(f))[0]
    names[num] = n[6:] if n.lower().startswith("sheet-") else n
rx = re.compile(re.escape(prefix) + r"\d\.\d\d")


def sheet_number(pg):
    """The title-block sheet number: the match set in the LARGEST font on the page, ties going to the match nearest
    the bottom-right corner. Notes, sheet indexes and 'REFER TO SHEET x' cross-references are small text; the old
    'last match in the page text' rule picked those (24-220 parking set, 2026-12-01: P-P0.01 on six plan sheets).
    Returns (number or None, problem or None)."""
    hits = []  # (font size, x1 + y1, number)
    for b in pg.get_text("dict")["blocks"]:
        for line in b.get("lines", []):
            for s in line["spans"]:
                for m in rx.findall(s["text"].replace(" ", "")):
                    hits.append((round(s["size"], 1), s["bbox"][2] + s["bbox"][3], m))
    if not hits:
        return None, f"no {prefix} sheet number found"
    top = max(h[0] for h in hits)
    biggest = {h[2] for h in hits if h[0] == top}
    num = max(h for h in hits if h[0] == top)[2]
    if len(biggest) > 1:
        return num, f"several numbers in the largest font ({top} pt): {', '.join(sorted(biggest))}; took {num}"
    return num, None


d = fitz.open(src)
toc, seen, problems = [], [], []
for i, pg in enumerate(d, 1):
    found, problem = sheet_number(pg)
    num = found or f"page {i}"
    if problem:
        problems.append(f"page {i}: {problem}")
    seen.append(num)
    toc.append([1, f"{num} - {names.get(num, '')}".rstrip(" -"), i])
if seen != sorted(seen):
    problems.append("pages not in sheet order: " + ", ".join(seen))
if len(set(seen)) != len(seen):
    problems.append("duplicate sheet numbers: " + ", ".join(seen))
d.set_toc(toc)
d.save(out, garbage=3, deflate=True)
r = d[0].rect
print(f"{out}: {len(d)} pages, {r.width / 72:.1f}x{r.height / 72:.1f} in")
for p in problems:
    print("PROBLEM", p)
