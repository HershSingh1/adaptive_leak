import os, sys, pickle
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]
import pandas as pd, phase3_fix1 as P1
if __name__ == '__main__':
    guess, base = pickle.load(open(os.path.join(ROOT, 'results', 'fitted_full.pkl'), 'rb'))
    rows = []
    for r in (0.003, 0.001):
        for p in (0.25, 0.5):
            rec = P1.run_candidate(f'rho{r}_p{p}', dict(rho=r, pause=p, aging=False), guess, base); rows.append(rec)
            pd.DataFrame(rows).to_csv(os.path.join(P1.OUT, 'fix1b_grid.csv'), index=False)
            print('%-14s h=%.2f | omc FA %.2f det %.2f delay %.0f | truth FA %.2f det %.2f delay %.0f' % (rec['tag'], rec['h'], rec['omc_FA'], rec['omc_det'], rec['omc_delay_h'], rec['truth_FA'], rec['truth_det'], rec['truth_delay_h']), flush=True)
