"""Phase 3 re-run in the new tune world (truth_sim tune split now has solar_lag + wind_rain on, like the Modelica tube).
Stage 1: baseline thresholds recalibrated for A-D (baseline configs from the full fit).  Stage 2: D rho/pause re-check. Stage 3: fix 3."""
import os, sys, pickle
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]
import pandas as pd, run_experiments as RE, transfer as T, phase3_fix1 as P1
OUT = P1.OUT
if __name__ == '__main__':
    guess, base = pickle.load(open(os.path.join(ROOT, 'results', 'fitted_full.pkl'), 'rb'))
    cfgs = {k: dict(v) for k, v in base.items()}
    with Pool(7, initializer=RE._init, initargs=(guess, cfgs)) as pool:
        for nm in T.NAMES:
            c, _ = RE.calibrate(nm, cfgs, guess, list(range(20000, 20080)), pool); cfgs[nm] = c
            print('recal', nm[0], 'h %.2f h_d %.1f c_v %.1f' % (c['h'], c['h_d'], c['c_v']), '(old: h %.2f h_d %.1f c_v %.1f)' % (base[nm]['h'], base[nm]['h_d'], base[nm]['c_v']), flush=True)
    pkl = os.path.join(OUT, 'nt_baseline.pkl'); pickle.dump((guess, cfgs), open(pkl, 'wb'))
    df = T.score(pkl, 7); df.to_csv(os.path.join(OUT, 'nt_baseline_scores.csv'), index=False)
    print(T.summarise(df).to_string(index=False), flush=True)
    rows = []
    for r in (0.003, 0.01, 0.03):
        for p in (0.25, 0.5):
            rec = P1.run_candidate(f'nt_rho{r}_p{p}', dict(rho=r, pause=p, aging=False), guess, cfgs); rows.append(rec)
            pd.DataFrame(rows).to_csv(os.path.join(OUT, 'nt_fix1_grid.csv'), index=False)
            print('%-16s h=%.2f | omc FA %.2f det %.2f delay %.0f | truth FA %.2f det %.2f delay %.0f' % (rec['tag'], rec['h'], rec['omc_FA'], rec['omc_det'], rec['omc_delay_h'], rec['truth_FA'], rec['truth_det'], rec['truth_delay_h']), flush=True)
