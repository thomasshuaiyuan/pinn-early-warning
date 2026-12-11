"""Add whole-window subtype shares to S5 Table (season definitions).

Usage: python3 update_S5_subtype.py <S5_Table.docx in> <dominant_subtype_by_season.csv> <S5_Table.docx out>

The "Dominant subtype" column is retitled "Leading subtype at peak" and each influenza row gains,
in parentheses, the percentage of typed positive specimens over the whole window that were
H1N1pdm09 / H3N2 / B, from dominant_subtype_by_season.py. One sentence is added to the legend.
Nothing else in the table is changed.
"""
import sys, csv, docx
src, shares_csv, out = sys.argv[1:4]
sh = {r['season']: r for r in csv.DictReader(open(shares_csv))}
d = docx.Document(src)
t = d.tables[0]
hdr = [c.text.strip() for c in t.rows[0].cells]
k = hdr.index('Dominant subtype')

def set_text(cell, text):          # keep the cell's existing run formatting
    runs = cell.paragraphs[0].runs
    if runs:
        runs[0].text = text
        for r in runs[1:]: r.text = ''
    else:
        cell.paragraphs[0].add_run(text)

set_text(t.rows[0].cells[k], 'Leading subtype at peak (% H1N1pdm09 / H3N2 / B over the window)')
n = 0
for row in t.rows[1:]:
    season, pathogen = row.cells[0].text.strip(), row.cells[1].text.strip()
    if pathogen != 'Influenza': continue
    r = sh[season]
    assert row.cells[k].text.strip() == r['dominant_in_S1'], season
    set_text(row.cells[k], f"{row.cells[k].text.strip()} ({r['pct_H1N1pdm09']} / {r['pct_H3N2']} / {r['pct_B']})")
    n += 1
assert n == 8
leg = [p for p in d.paragraphs if p.text.startswith('Start and end dates')][0]
leg.add_run(' Leading subtype: the subtype with the most positive specimens in the peak week (both peaks for 2017/18); '
            'in parentheses, the percentage of typed positive specimens over the whole window that were H1N1pdm09, H3N2 and B. '
            'RSV subgroup is not reported in the CHP data used here.')
d.save(out)
print('rows updated:', n)
