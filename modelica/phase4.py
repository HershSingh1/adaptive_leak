"""Phase 4: single final scoring on the TEST seeds with the quick-fit, full-fit and final pickles.
Run with XFER_SPLIT=test after `transfer.py gen` has produced every omc TEST run.  Nothing is tuned here."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]
import numpy as np, pandas as pd, transfer as T

OUT = os.path.join(ROOT, 'results', 'p4'); os.makedirs(OUT, exist_ok=True)


def med_ci(x, n=5000):
    r = np.random.default_rng(0)
    return tuple(np.percentile(np.median(r.choice(x, (n, len(x))), 1), [2.5, 97.5]))


def table(df, fit):
    rows = []
    for (sim, det), g in df.groupby(['sim', 'det']):
        null, lk = g[g.leak == 'none'], g[g.leak != 'none']
        lo, hi = T.boot_ci(null.fa30.values)
        k, n = int((null.fa > 0).sum()), len(null)
        rec = dict(fit=fit, sim=sim, det=det, fa30=null.fa30.mean(), fa_lo=lo, fa_hi=hi, null_runs_alarmed=k, null_runs=n)
        rec['p_alarm_lo'], rec['p_alarm_hi'] = T.wilson(k, n)
        for key, c in [('all', lk)] + [(f'{a}{s}', lk[(lk.leak == a) & (lk['size'] == s)]) for a, s in T.CASES[1:]]:
            k, n = int(c.detected.sum()), len(c)
            d = c.delay_h.dropna().values
            lo, hi = T.wilson(k, n)
            dlo, dhi = med_ci(d) if len(d) else (np.nan, np.nan)
            rec.update({f'{key}_k': k, f'{key}_n': n, f'{key}_lo': lo, f'{key}_hi': hi,
                        f'{key}_delay': np.median(d) if len(d) else np.nan, f'{key}_dlo': dlo, f'{key}_dhi': dhi})
        rec['preleak_fa'] = int(lk.fa.sum())
        rows.append(rec)
    return rows


if __name__ == '__main__':
    assert T.SPLIT == 'test', 'run with XFER_SPLIT=test'
    done = os.path.join(OUT, 'summary.csv')
    assert not os.path.exists(done), 'TEST has already been scored once; refusing to overwrite'
    rows = []
    for fit in ('quick', 'full', 'final'):
        df = T.score(os.path.join(ROOT, 'results', f'fitted_{fit}.pkl'), 7)
        df.to_csv(os.path.join(OUT, f'scores_{fit}.csv'), index=False)
        rows += table(df, fit)
    t = pd.DataFrame(rows); t.to_csv(done, index=False)
    for r in t.itertuples():
        print('%-5s %-5s %s FA %.2f [%.2f,%.2f] runs>0 %d/%d | det %d/%d [%.0f-%.0f] delay %.0f [%.0f-%.0f] | r.3 %d c.3 %d r.1 %d | preFA %d' % (
            r.fit, r.sim, r.det, r.fa30, r.fa_lo, r.fa_hi, r.null_runs_alarmed, r.null_runs, r.all_k, r.all_n, 100 * r.all_lo, 100 * r.all_hi,
            r.all_delay, r.all_dlo, r.all_dhi, getattr(r, '_%d' % (t.columns.get_loc('ramp0.3_k') + 1)) if False else t.loc[r.Index, 'ramp0.3_k'],
            t.loc[r.Index, 'creep0.3_k'], t.loc[r.Index, 'ramp0.1_k'], r.preleak_fa))
