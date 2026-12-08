"""Phase 3 fix 3: retrain the settings->starting-parameters (Ridge) model on truth_sim corpus + Modelica TUNE runs.
Cross-fitted so omc scoring is never in-sample: model A uses omc seeds 1001-1015 and scores 1016-1030, model B the reverse.
Usage: python modelica/phase3_fix3.py <base_pkl> <tag>"""
import os, sys, pickle, time
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]
import numpy as np, pandas as pd
import model as M, truth_sim as ts, run_experiments as RE, transfer as T, phase3_fix1 as P1

OUT = P1.OUT
NAMES = ['B  Static physics, calibrated once', 'C  Adaptive, no guardrails', 'D  Adaptive, all guardrails']


def omc_fit(seed):
    scn, v = T.view('omc', seed, 'none', 0.0)
    return v['settings'], M.fit_corpus_run(v, None)


if __name__ == '__main__':
    base_pkl, tag = sys.argv[1], sys.argv[2]
    guess0, base = pickle.load(open(base_pkl, 'rb'))
    with Pool(7) as pool:
        tr = pool.map(RE.corpus_job, range(10000, 10240), chunksize=8)          # same truth_sim corpus as run_experiments
        om = pool.map(omc_fit, list(T.SEEDS['omc']))
    st_t, p_t = [o[0] for o in tr], [o[1] for o in tr]
    folds = {'A': list(range(1001, 1016)), 'B': list(range(1016, 1031)), 'all': list(range(1001, 1031))}
    out = {}
    for k, seeds in folds.items():
        idx = [i for i, s in enumerate(T.SEEDS['omc']) if s in seeds]
        g = M.Guess().fit(st_t + [om[i][0] for i in idx], p_t + [om[i][1] for i in idx])
        cfgs = {n: dict(c) for n, c in base.items()}
        with Pool(7, initializer=RE._init, initargs=(g, cfgs)) as pool:
            for nm in NAMES:
                c, _ = RE.calibrate(nm, cfgs, g, list(range(20000, 20080)), pool)
                cfgs[nm] = c
        pkl = os.path.join(OUT, f'{tag}_guess{k}.pkl'); pickle.dump((g, cfgs), open(pkl, 'wb'))
        out[k] = pkl
        print(k, 'ridge R2', dict(zip(M.PN, np.round(g.r2, 2))), flush=True)
    # score: omc seeds 1016-30 with model A, 1001-15 with model B; truth with model 'all' (truth seeds are not in any corpus)
    parts = []
    for k, sim, seeds in (('A', 'omc', range(1016, 1031)), ('B', 'omc', range(1001, 1016)), ('all', 'truth', T.SEEDS['truth'])):
        saved = T.SEEDS
        T.SEEDS = {sim: seeds}
        parts.append(T.score(out[k], 7, names=NAMES))
        T.SEEDS = saved
    df = pd.concat(parts); df.to_csv(os.path.join(OUT, f'{tag}_scores.csv'), index=False)
    for nm in NAMES:
        d = df[df.det == nm[0]]
        print(nm[0], {s: dict(FA=round(d[(d.sim == s) & (d.leak == 'none')].fa30.mean(), 2),
                              det=round(d[(d.sim == s) & (d.leak != 'none')].detected.mean(), 2)) for s in ('truth', 'omc')})
