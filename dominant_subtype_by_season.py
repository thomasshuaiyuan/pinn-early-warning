"""Dominant influenza subtype by season (KME, 6 Nov 2026: "Did you look at dominant subtype?").

Descriptive only. For each of the eight influenza seasons in supplementary_table_S1_seasons.csv:
  - share of positive specimens that were A(H1N1)pdm09, A(H3N2) and B over the season window
  - the same shares in the peak week and in the eight weeks before the 4.94% threshold crossing
    (crossing = first week of the window at or above 4.94%, the rule used for the figures)
  - whether the leading subtype changed within the season
and the lead times already reported in the manuscript (Fig 2 values), so the two can be read together.
No test is run: eight seasons split over three subtypes cannot support one.

Usage: python3 dominant_subtype_by_season.py <data_dir> <out_dir> [fig_values_check.csv]
"""
import sys, os
import pandas as pd

data_dir = sys.argv[1] if len(sys.argv) > 1 else '.'
out_dir = sys.argv[2] if len(sys.argv) > 2 else '.'
figvals = sys.argv[3] if len(sys.argv) > 3 else None
FLU_TH = 0.0494          # CHP laboratory-positivity baseline, as in make_figures_kme.py
DOMINANT = 0.50          # a subtype is called dominant at half or more of typed positives
CODOMINANT = 0.30        # a second subtype is named when it reaches this share

df = pd.read_csv(os.path.join(data_dir, 'flux_data.csv'))
for c in ('From', 'To'):
    df[c] = pd.to_datetime(df[c], format='%d/%m/%Y')       # CHP files are DD/MM/YYYY
df['date'] = df['From'] + (df['To'] - df['From']) / 2      # week midpoint, as in make_figures_kme.py
df = df.sort_values('date').reset_index(drop=True)
s1 = pd.read_csv(os.path.join(data_dir, 'supplementary_table_S1_seasons.csv'))
s1 = s1[s1.pathogen == 'Influenza']
NAMES = {'H1': 'H1N1pdm09', 'H3': 'H3N2', 'B': 'B'}

def shares(d):
    tot = d[['H1', 'H3', 'B']].sum()
    return (tot / tot.sum()), int(tot.sum())

def label(sh):
    o = sh.sort_values(ascending=False)
    if o.iloc[0] >= DOMINANT and o.iloc[1] < CODOMINANT:
        return NAMES[o.index[0]]
    return NAMES[o.index[0]] + ' with ' + NAMES[o.index[1]]

rows = []
for r in s1.itertuples():
    d = df[(df.date >= r.start_date) & (df.date <= r.end_date)]      # same window rule as the figures
    sh, n = shares(d)
    ipk = d.AandB_proportion.idxmax(); pk = d.loc[ipk]
    pk_sh, _ = shares(d.loc[[ipk]])
    x = d[d.AandB_proportion >= FLU_TH]                    # crossing as in flu_crossing(): first week at or above
    cross = x.index[0] if len(x) else None
    starts_above = bool(cross is not None and cross == d.index[0])
    if cross is not None:
        pre = df.loc[max(0, cross - 8):cross - 1]         # eight weeks before, from the full series
        pre_sh, pre_n = shares(pre)
        cross_date = df.date[cross].date()
    else:
        pre_sh, pre_n, cross_date = None, 0, None
    lead_wk = d[['H1', 'H3', 'B']].idxmax(axis=1)          # leading subtype each week
    lead_wk = lead_wk[d[['H1', 'H3', 'B']].sum(axis=1) >= 20]   # ignore weeks with <20 typed positives
    seq = [lead_wk.iloc[0]] if len(lead_wk) else []
    run = 1
    for a, b in zip(lead_wk.iloc[:-1], lead_wk.iloc[1:]):
        run = run + 1 if a == b else 1
        if b != seq[-1] and run >= 4:    # a change counts once it has held four weeks
            seq.append(b)
    rows.append(dict(
        season=r.season, window=f'{r.start_date} to {r.end_date}', typed_positives=n,
        pct_H1N1pdm09=round(100 * sh.H1, 1), pct_H3N2=round(100 * sh.H3, 1), pct_B=round(100 * sh.B, 1),
        dominant_computed=label(sh), dominant_in_S1=r.dominant_subtype,
        peak_week=pk.date.date(), peak_week_leading=NAMES[pk_sh.idxmax()], peak_week_share_pct=round(100 * pk_sh.max(), 1),
        threshold_crossing=cross_date, window_starts_above_threshold=starts_above,
        pre_crossing_8wk_leading=(NAMES[pre_sh.idxmax()] if pre_sh is not None else ''),
        pre_crossing_8wk_share_pct=(round(100 * pre_sh.max(), 1) if pre_sh is not None else ''),
        pre_crossing_8wk_typed=pre_n,
        leading_subtype_sequence=' then '.join(NAMES[x] for x in seq),
        classification=r.classification, peak_positivity_pct=r.peak_positivity_pct))
out = pd.DataFrame(rows)

if figvals:
    fv = pd.read_csv(figvals); fv = fv[fv.figure == 'Fig2']
    key = {'2023 summer': '2023 sum'}
    for q, col in [('Laboratory positivity', 'lead_days_positivity'), ('Admissions, all ages', 'lead_days_admissions_all')]:
        m = fv[fv.quantity == q].set_index('item').value
        out[col] = [m.get(key.get(s, s.split(' ')[0])) for s in out.season]

os.makedirs(out_dir, exist_ok=True)
out.to_csv(os.path.join(out_dir, 'dominant_subtype_by_season.csv'), index=False)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
print(out.T.to_string())
