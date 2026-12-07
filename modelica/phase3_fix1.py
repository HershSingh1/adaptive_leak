"""Phase 3 fix 1: retune rho/pause of D, or add the learned aging term.  TUNE seeds only.
Each candidate: recalibrate D's thresholds (h, h_d, c_v) on the 80 truth_sim tune seeds exactly as run_experiments does,
then score on the TUNE scoring seeds (truth 20000-29, omc 1001-30)."""
import os, sys, pickle, json, itertools, time
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]
import numpy as np, pandas as pd
import run_experiments as RE, transfer as T

DN = 'D  Adaptive, all guardrails'
OUT = os.path.join(ROOT, 'results', 'p3'); os.makedirs(OUT, exist_ok=True)


def metrics(df):
    rec = {}
    for sim in ('truth', 'omc'):
        d = df[df.sim == sim]
        rec[sim + '_FA'] = d[d.leak == 'none'].fa30.mean()
        det = [d[(d.leak == lk) & (d['size'] == sz)].detected.mean() for lk, sz in T.CASES[1:]]
        rec[sim + '_det'] = float(np.mean(det))
        for (lk, sz), x in zip(T.CASES[1:], det):
            rec[f'{sim}_{lk}{sz}'] = x
        rec[sim + '_delay_h'] = float(np.nanmedian(d[d.leak != 'none'].delay_h))
    return rec


def run_candidate(tag, over, guess, base_cfgs, workers=7):
    t0 = time.time()
    cfgs = {k: dict(v) for k, v in base_cfgs.items()}
    cfgs[DN] = dict(base_cfgs[DN], **over)
    with Pool(workers, initializer=RE._init, initargs=(guess, cfgs)) as pool:
        c, _ = RE.calibrate(DN, cfgs, guess, list(range(20000, 20080)), pool)
    cfgs[DN] = c
    pkl = os.path.join(OUT, tag + '.pkl'); pickle.dump((guess, cfgs), open(pkl, 'wb'))
    df = T.score(pkl, workers, names=[DN])
    df.to_csv(os.path.join(OUT, tag + '_scores.csv'), index=False)
    rec = dict(tag=tag, **{k: v for k, v in over.items()}, h=c['h'], h_d=c['h_d'], c_v=c['c_v'], **metrics(df), secs=time.time() - t0)
    return rec


if __name__ == '__main__':
    guess, base = pickle.load(open(os.path.join(ROOT, 'results', 'fitted_full.pkl'), 'rb'))
    cands = [(f'rho{r}_p{p}', dict(rho=r, pause=p, aging=False)) for r in (0.03, 0.01, 0.1) for p in (0.25, 0.5, 0.75, None)]
    cands += [(f'AG_rho{r}_p{p}', dict(rho=r, pause=p, aging=True)) for r in (0.03, 0.01, 0.1) for p in (0.25, 0.5)]
    rows = []
    for tag, over in cands:
        rec = run_candidate(tag, over, guess, base)
        rows.append(rec)
        pd.DataFrame(rows).to_csv(os.path.join(OUT, 'fix1_grid.csv'), index=False)
        print('%-16s h=%.2f h_d=%.1f c_v=%.1f | omc FA %.2f det %.2f | truth FA %.2f det %.2f | %.0fs' % (
            tag, rec['h'], rec['h_d'], rec['c_v'], rec['omc_FA'], rec['omc_det'], rec['truth_FA'], rec['truth_det'], rec['secs']), flush=True)
