"""Check a rerun of paper G against the registered numbers.

Run after `python run_all.py` (notebooks) or after the supervisor's scripts in code/ (both write the same files in out/):

    python kiem_tra_chay_lai.py            # from the package folder
    python kiem_tra_chay_lai.py --root D:\\TAIMMA\\TAIMMA_2027_HoaNguyen

It reads data/owid-energy-data.csv, out/G_protocol_confirmatory.md and the result files in out/, recomputes every
number that the manuscript and the supervisor's guide quote, and compares it with data/expected_results.json.
A number passes (KHOP) when, rounded to the digits printed in the paper, it equals the printed value.
The six verdicts (H1 to H6) and the post hoc verdict of H5 with the richer pool must also be unchanged.
Writes report/kiem_tra_chay_lai.csv and exits with code 0 when everything passes, 1 otherwise.
Needs only numpy and pandas.
"""
import argparse, hashlib, json, os, sys
import numpy as np
import pandas as pd

TAGS = ['carbon', 'percap', 'nuclear', 'renew', 'germany']


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''): h.update(block)
    return h.hexdigest()


def rmspe(g, a, b):
    return float(np.sqrt(np.mean(g.loc[a:b] ** 2)))


def compute(root):
    """Every checked quantity, recomputed from data/ and out/ (same definitions as code/analyzeG2.py and code/expG.py)."""
    out = os.path.join(root, 'out'); v = {}
    data = os.path.join(root, 'data', 'owid-energy-data.csv')
    v['data_sha256'] = sha256(data); v['protocol_sha256'] = sha256(os.path.join(out, 'G_protocol_confirmatory.md'))
    raw = pd.read_csv(data); v['rows'], v['cols'] = raw.shape
    d = raw[raw.year.between(2000, 2024) & raw.iso_code.notna()]; v['kept_rows'] = len(d)
    jp = d[d.country == 'Japan'].set_index('year')['carbon_intensity_elec']
    v['jp_peak_year'] = int(jp.loc[2011:2024].idxmax())

    S = pd.read_csv(os.path.join(out, 'G2_summary.csv')).set_index('tag')
    for t in TAGS:
        r = S.loc[t]
        v[f'{t}_n'] = int(r.n_donors); v[f'{t}_pre'] = float(r.pre_rmspe); v[f'{t}_base'] = float(r.base2010)
        v[f'{t}_m1215'] = float(r.m1215); v[f'{t}_m2024'] = float(r.m2024)
        v[f'{t}_rel1215'] = float(r.m1215 / r.base2010 * 100); v[f'{t}_rel2024'] = float(r.m2024 / r.base2010 * 100)

    def placebo_p(tag, col, sign):          # registered rule: keep placebos with pre RMSPE <= 2 x Japan's
        pl = pd.read_csv(os.path.join(out, f'G2_placebo_{tag}.csv'))
        k = pl[pl.pre <= 2 * S.loc[tag, 'pre_rmspe']]
        return len(k), float(((sign * k[col]) >= sign * S.loc[tag, col]).mean())
    v['carbon_kept'], v['carbon_p'] = placebo_p('carbon', 'm1215', 1)
    v['percap_kept'], v['percap_p'] = placebo_p('percap', 'm1215', -1)

    G3 = pd.read_csv(os.path.join(out, 'G3_robust.csv')).set_index('var')
    for t in ['carbon', 'percap', 'nuclear', 'renew']:
        r = G3.loc[t]
        v[f'rich_{t}_n'] = int(r.n_pool); v[f'rich_{t}_m1215'] = float(r.gap1215); v[f'rich_{t}_rel1215'] = float(r.rel_pct)
        v[f'rich_{t}_m2024'] = float(r.gap2024); v[f'rich_{t}_rel2024'] = float(r.gap2024 / S.loc[t, 'base2010'] * 100)
        v[f'rich_{t}_kept'] = int(r.kept); v[f'rich_{t}_p'] = float(r.p)

    top = dict(x.rsplit(':', 1) for x in S.loc['carbon', 'top'].split(';'))
    v['w_bolivia'] = float(top.get('Bolivia', np.nan)); v['w_bosnia'] = float(top.get('Bosnia and Herzegovina', np.nan))

    gap = pd.read_csv(os.path.join(out, 'G_gap_fossil_japan.csv'), index_col=0)['gap']
    plF = pd.read_csv(os.path.join(out, 'G_placebo_fossil.csv'))
    preF = rmspe(gap, 2000, 2010); ratioF = rmspe(gap, 2011, 2015) / max(preF, 1e-9)
    v['expl_m1115'] = float(gap.loc[2011:2015].mean()); v['expl_m1215'] = float(gap.loc[2012:2015].mean())
    v['expl_kept'] = int((plF.pre <= 2 * preF).sum()); v['expl_ratio_p'] = float((plF.ratio >= ratioF).mean())

    v['h5_ratio'] = v['carbon_m2024'] / v['carbon_m1215']; v['h5_ratio_pct'] = v['h5_ratio'] * 100
    v['rich_ratio'] = v['rich_carbon_m2024'] / v['rich_carbon_m1215']; v['rich_ratio_pct'] = v['rich_ratio'] * 100
    v['pool_min'] = min(v[f'{t}_n'] for t in TAGS); v['pool_max'] = max(v[f'{t}_n'] for t in TAGS)
    v['rich_min'] = min(v[f'rich_{t}_n'] for t in ['carbon', 'percap', 'nuclear', 'renew'])
    v['rich_max'] = max(v[f'rich_{t}_n'] for t in ['carbon', 'percap', 'nuclear', 'renew'])
    rn = [v['renew_m1215'], v['rich_renew_m1215'], v['renew_m2024'], v['rich_renew_m2024']]
    v['ren_range_min'], v['ren_range_max'] = min(rn), max(rn)

    # verdicts with the registered thresholds (out/G_protocol_confirmatory.md, code/analyzeG2.py)
    v['H1'] = v['carbon_rel1215'] >= 15 and v['carbon_p'] <= 0.05 and v['carbon_kept'] >= 10
    v['H2'] = v['percap_rel1215'] <= -5 and v['percap_p'] <= 0.10 and v['percap_kept'] >= 10
    v['H3'] = v['nuclear_m1215'] <= -15
    v['H4'] = v['renew_m2024'] >= 3
    v['H5'] = v['carbon_m2024'] <= 0.5 * v['carbon_m1215']
    v['H6'] = abs(v['germany_m1215']) <= 5
    v['H5_rich_post_hoc'] = v['rich_carbon_m2024'] <= 0.5 * v['rich_carbon_m1215']
    prim = open(os.path.join(out, 'G2_primary.txt'), encoding='utf-8').read().splitlines()
    v['primary_txt'] = {ln.split('\t')[0]: ln.split('\t')[-1] == 'SUPPORTED' for ln in prim if ln.strip()}
    return v


def check(root, expected):
    v = compute(root); rows = []
    for k in ['data_sha256', 'protocol_sha256']:
        rows.append(dict(group='file', item=k, where=k, expected=expected['hashes'][k], new=v[k], ok=v[k] == expected['hashes'][k]))
    for h, exp in expected['verdicts'].items():
        ok = v[h] == exp
        if h in v['primary_txt']: ok = ok and v['primary_txt'][h] == exp
        rows.append(dict(group='verdict', item=h, where='out/G2_primary.txt' if h in v['primary_txt'] else 'out/G3_robust.csv',
                         expected='held' if exp else 'not held', new='held' if v[h] else 'not held', ok=ok))
    for it in expected['numbers']:
        new = v[it['key']]; d = it['decimals']
        ok = bool(np.isfinite(new)) and abs(round(abs(new), d) - round(abs(it['printed']), d)) < 1e-9
        rows.append(dict(group=it['source'], item=it['id'], where=it['where'], expected=it['printed'],
                         new=round(float(new), 6), registered_exact=it['registered_exact'], ok=ok))
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default=os.path.dirname(os.path.abspath(__file__)))
    a = ap.parse_args()
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    expected = json.load(open(os.path.join(a.root, 'data', 'expected_results.json'), encoding='utf-8'))
    R = check(a.root, expected)
    os.makedirs(os.path.join(a.root, 'report'), exist_ok=True)
    R.to_csv(os.path.join(a.root, 'report', 'kiem_tra_chay_lai.csv'), index=False)
    bad = R[~R.ok]
    for g, part in R.groupby('group', sort=False):
        print(f'{g:<12} {int(part.ok.sum())}/{len(part)} KHOP')
    if len(bad):
        print('\nLECH:')
        print(bad[['group', 'item', 'where', 'expected', 'new']].to_string(index=False))
        print('\nKet qua: CO SO LECH. Xem report/kiem_tra_chay_lai.csv'); sys.exit(1)
    print(f'\nKet qua: tat ca {len(R)} muc KHOP. Bang chi tiet: report/kiem_tra_chay_lai.csv')


if __name__ == '__main__':
    main()
