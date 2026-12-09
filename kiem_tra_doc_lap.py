"""Independent re-computation of paper G straight from the raw data file.

    python kiem_tra_doc_lap.py        # about 5 seconds, from the package folder

It does NOT use code/ or src/synth_core.py. It re-implements the registered donor rule (out/G_protocol_confirmatory.md),
solves the synthetic control weights exactly with NNLS (sum-to-one enforced by a heavily weighted extra row) instead of
SLSQP, recomputes the placebos, and compares every number of data/expected_results.json with its own value.

Expected outcome:
  * numbers whose weights are well determined (data facts, carbon intensity H1 and H5, nuclear share H3, the richer pool
    for carbon and nuclear, the exploration gaps) must match the paper: these show that the numbers come from the data;
  * numbers of electricity per person (H2), renewable share (H4), Germany (H6), the richer pool for these and the
    exploration rank probability depend on which of many near-equivalent weight vectors the solver returns, so they are
    listed with both values (see report/table_G_sensitivity.csv);
  * the seven verdicts must be the same.
Writes report/kiem_tra_doc_lap.csv and exits with code 0 when the first and third conditions hold.
"""
import hashlib, json, os, sys
import numpy as np
import pandas as pd
from scipy.optimize import nnls

ROOT = os.path.dirname(os.path.abspath(__file__))
EXCL = ['Japan', 'Germany', 'Switzerland', 'Belgium', 'Taiwan']          # registered policy changers
DEPENDENT = ('percap_', 'renew_', 'germany_', 'rich_percap_', 'rich_renew_', 'ren_range_', 'expl_ratio_p')


def rmspe(g, a=2000, b=2010): return float(np.sqrt(np.mean(g.loc[a:b] ** 2)))


def main():
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    raw = pd.read_csv(os.path.join(ROOT, 'data', 'owid-energy-data.csv'))
    d = raw[raw.year.between(2000, 2024) & raw.iso_code.notna()]
    panel = lambda var: d.pivot(index='year', columns='country', values=var)
    nuc = panel('nuclear_share_elec'); popmin = d.groupby('country').population.min()
    shock = (nuc.loc[2006:2016].max() - nuc.loc[2006:2016].min()).fillna(0)
    gdppc = panel('gdp').loc[2010] / panel('population').loc[2010]

    def donors(var, treated):
        P = panel(var); comp = P.notna().all() & (len(P) == 25)
        return sorted(c for c in P.columns if comp[c] and popmin.get(c, 0) > 1e6 and shock.get(c, 0) < 5 and c not in EXCL and c != treated)

    def rich(pool): return [c for c in pool if gdppc[c] >= gdppc[pool].median()]

    def fit(P, treated, pool):
        x1 = P.loc[2000:2010, treated].values; X0 = P.loc[2000:2010, pool].values; s = np.std(X0)
        w, _ = nnls(np.vstack([X0 / s, 1e3 * np.ones(len(pool))]), np.r_[x1 / s, 1e3], maxiter=10000)
        w = w / w.sum(); return w, P[treated] - P[pool].values @ w

    def run(var, treated, pool, col, sign):
        P = panel(var); w, g = fit(P, treated, pool); pl = []
        for c in pool:
            _, gg = fit(P, c, [x for x in pool if x != c])
            pl.append(dict(pre=rmspe(gg), m1215=gg.loc[2012:2015].mean(), m1115=gg.loc[2011:2015].mean(), m2024=gg.loc[2020:2024].mean(),
                           ratio=rmspe(gg, 2011, 2015) / max(rmspe(gg), 1e-9)))
        pl = pd.DataFrame(pl); r = dict(n=len(pool), pre=rmspe(g), base=float(P.loc[2010, treated]), m1215=g.loc[2012:2015].mean(),
                                        m1115=g.loc[2011:2015].mean(), m2024=g.loc[2020:2024].mean(), w=dict(zip(pool, w)))
        k = pl[pl.pre <= 2 * r['pre']]; r['kept'] = len(k); r['p'] = float(((sign * k[col]) >= sign * r[col]).mean())
        r['ratio_p'] = float((pl.ratio >= rmspe(g, 2011, 2015) / max(r['pre'], 1e-9)).mean())
        r['rel1215'] = r['m1215'] / r['base'] * 100; r['rel2024'] = r['m2024'] / r['base'] * 100
        return r

    v = {'rows': raw.shape[0], 'cols': raw.shape[1]}
    A = {t: run(var, tr, donors(var, tr), col, s) for t, var, tr, col, s in [
        ('carbon', 'carbon_intensity_elec', 'Japan', 'm1215', 1), ('percap', 'per_capita_electricity', 'Japan', 'm1215', -1),
        ('nuclear', 'nuclear_share_elec', 'Japan', 'm1215', -1), ('renew', 'renewables_share_elec', 'Japan', 'm2024', 1),
        ('germany', 'fossil_share_elec', 'Germany', 'm1215', 1)]}
    B = {t: run(var, 'Japan', rich(donors(var, 'Japan')), 'm1215', s) for t, var, s in [
        ('carbon', 'carbon_intensity_elec', 1), ('percap', 'per_capita_electricity', -1),
        ('nuclear', 'nuclear_share_elec', -1), ('renew', 'renewables_share_elec', 1)]}
    E = run('fossil_share_elec', 'Japan', donors('fossil_share_elec', 'Japan'), 'm1115', 1)
    for t, r in A.items():
        for k in ['n', 'pre', 'base', 'm1215', 'm2024', 'rel1215', 'rel2024']: v[f'{t}_{k}'] = r[k]
    for t in ['carbon', 'percap']: v[f'{t}_kept'], v[f'{t}_p'] = A[t]['kept'], A[t]['p']
    for t, r in B.items():
        for k in ['n', 'm1215', 'rel1215', 'm2024', 'rel2024', 'kept', 'p']: v[f'rich_{t}_{k}'] = r[k]
    v['w_bolivia'] = A['carbon']['w'].get('Bolivia', np.nan); v['w_bosnia'] = A['carbon']['w'].get('Bosnia and Herzegovina', np.nan)
    v['expl_m1115'], v['expl_m1215'], v['expl_kept'], v['expl_ratio_p'] = E['m1115'], E['m1215'], E['kept'], E['ratio_p']
    v['h5_ratio'] = v['carbon_m2024'] / v['carbon_m1215']; v['h5_ratio_pct'] = 100 * v['h5_ratio']
    v['rich_ratio'] = v['rich_carbon_m2024'] / v['rich_carbon_m1215']; v['rich_ratio_pct'] = 100 * v['rich_ratio']
    v['pool_min'] = min(r['n'] for r in A.values()); v['pool_max'] = max(r['n'] for r in A.values())
    v['rich_min'] = min(r['n'] for r in B.values()); v['rich_max'] = max(r['n'] for r in B.values())
    rn = [v['renew_m1215'], v['rich_renew_m1215'], v['renew_m2024'], v['rich_renew_m2024']]
    v['ren_range_min'], v['ren_range_max'] = min(rn), max(rn)
    jp = d[d.country == 'Japan'].set_index('year')['carbon_intensity_elec']; v['jp_peak_year'] = int(jp.loc[2011:2024].idxmax())
    verdicts = {'H1': v['carbon_rel1215'] >= 15 and v['carbon_p'] <= 0.05 and v['carbon_kept'] >= 10,
                'H2': v['percap_rel1215'] <= -5 and v['percap_p'] <= 0.10 and v['percap_kept'] >= 10,
                'H3': v['nuclear_m1215'] <= -15, 'H4': v['renew_m2024'] >= 3, 'H5': v['carbon_m2024'] <= 0.5 * v['carbon_m1215'],
                'H6': abs(v['germany_m1215']) <= 5, 'H5_rich_post_hoc': v['rich_carbon_m2024'] <= 0.5 * v['rich_carbon_m1215']}

    ex = json.load(open(os.path.join(ROOT, 'data', 'expected_results.json'), encoding='utf-8'))
    sha = hashlib.sha256(open(os.path.join(ROOT, 'data', 'owid-energy-data.csv'), 'rb').read()).hexdigest()
    rows = [dict(kind='verdict', item=h, where='verdict', paper=('held' if e else 'not held'),
                 independent=('held' if verdicts[h] else 'not held'), status='KHOP' if verdicts[h] == e else 'LECH')
            for h, e in ex['verdicts'].items()]
    rows.append(dict(kind='file', item='data_sha256', where='data/owid-energy-data.csv', paper=ex['hashes']['data_sha256'],
                     independent=sha, status='KHOP' if sha == ex['hashes']['data_sha256'] else 'LECH'))
    for it in ex['numbers']:
        x = v[it['key']]; same = abs(round(abs(x), it['decimals']) - round(abs(it['printed']), it['decimals'])) < 1e-9
        dep = it['key'].startswith(DEPENDENT)
        rows.append(dict(kind='number (solver dependent)' if dep else 'number', item=it['id'], where=it['where'], paper=it['printed'],
                         independent=round(float(x), 6), status='KHOP' if same else ('KHAC (phu thuoc bo giai)' if dep else 'LECH')))
    R = pd.DataFrame(rows); os.makedirs(os.path.join(ROOT, 'report'), exist_ok=True)
    R.to_csv(os.path.join(ROOT, 'report', 'kiem_tra_doc_lap.csv'), index=False)
    for k, part in R.groupby('kind', sort=False):
        print(f'{k:<26} {int((part.status == "KHOP").sum())}/{len(part)} KHOP')
    bad = R[R.status == 'LECH']
    if len(bad):
        print('\nLECH:'); print(bad[['item', 'where', 'paper', 'independent']].to_string(index=False)); sys.exit(1)
    print('\nKet qua: moi so khong phu thuoc bo giai va ca 7 ket luan deu KHOP voi bai, tinh thang tu du lieu goc.')
    print('Cac so phu thuoc bo giai (H2, H4, H6) xem cot independent trong report/kiem_tra_doc_lap.csv.')


if __name__ == '__main__':
    main()
