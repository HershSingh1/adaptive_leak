"""
transfer.py -- TUNE-seed harness for the truth_sim <-> OpenModelica transfer study.

  python modelica/transfer.py gen                       # run omc for the TUNE seeds (skips finished runs)
  python modelica/transfer.py score results/fitted.pkl  # score A-D on TUNE seeds, both simulators

Seed groups: TUNE = truth_sim 20000-20029 (split 'tune') and omc 1001-1030 (split 'tune').
TEST seeds (truth_sim 30000-30019, omc 2001-2030, split 'test') are only reachable with XFER_SPLIT=test.
"""
import argparse, os, pickle, sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import model as M, truth_sim as ts, modelica_adapter as ad, run_modelica as rm

OMC = r'C:\Program Files\OpenModelica1.26.3-64bit\bin\omc.exe'
DAYS = 40
CASES = [('none', 0.0), ('ramp', 0.3), ('creep', 0.3), ('ramp', 0.1)]
SPLIT = os.environ.get('XFER_SPLIT', 'tune')          # 'test' only for the single final scoring (phase4.py)
SEEDS = ({'truth': range(30000, 30020), 'omc': range(2001, 2031)} if SPLIT == 'test'
         else {'truth': range(20000, 20030), 'omc': range(1001, 1031)})
NAMES = ['A  Night-only level model', 'B  Static physics, calibrated once', 'C  Adaptive, no guardrails',
         'D  Adaptive, all guardrails']


def run_dir(seed, leak, size):
    return os.path.join(HERE, 'runs', SPLIT, f's{seed}_{leak}_{size}')


def scenario(seed, leak, size):
    return rm.build_scn(seed, leak, size, DAYS, split=SPLIT)


def gen_one(job):
    out = run_dir(*job)
    if os.path.exists(os.path.join(out, 'done')):
        return job, 'cached'
    try:
        rm.run_omc(scenario(*job), out, OMC)
        res = ad.read_csv(os.path.join(out, 'tube_res.csv'))
        if res['time'][-1] < DAYS * 86400 - 600:
            return job, 'TRUNCATED at day %.1f' % (res['time'][-1] / 86400)
        open(os.path.join(out, 'done'), 'w').close()
        return job, 'ok'
    except Exception as ex:
        return job, 'FAIL ' + str(ex)[:300]


def view(sim, seed, leak, size):
    scn = scenario(seed, leak, size)
    if sim == 'truth':
        return scn, ts.observations(ts.simulate(scn))
    out = run_dir(seed, leak, size)
    if not os.path.exists(os.path.join(out, 'done')):
        raise RuntimeError('missing omc run ' + out)
    par = rm.tr.modelica_params(scn)
    return scn, ad.to_view(ad.read_csv(os.path.join(out, 'tube_res.csv')), scn, par['tau0'], seed)


def score_one(job):
    sim, seed, leak, size, pkl = job[:5]
    names = job[5] if len(job) > 5 else NAMES
    guess, cfgs = pickle.load(open(pkl, 'rb'))
    scn, v = view(sim, seed, leak, size)
    rows = []
    for nm in names:
        al = [a for a, _ in M.run(v, cfgs[nm], guess)['alarms']]
        tw = cfgs[nm]['warm'] * 24.0
        rec = dict(sim=sim, seed=seed, leak=leak, size=size, det=nm[0])
        if leak == 'none':
            n = sum(a >= tw for a in al)
            rec.update(fa=n, fa30=n / (DAYS - cfgs[nm]['warm']) * 30)
        else:
            tl = scn['leak']['start_day'] * 24
            post = [a for a in al if a >= tl]
            rec.update(fa=sum(tw <= a < tl for a in al), detected=float(bool(post)),
                       delay_h=post[0] - tl if post else np.nan)
        rows.append(rec)
    return rows


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    w = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(c - w, 0), min(c + w, 1)


def boot_ci(x, n=5000):
    """95% CI of the mean, resampling whole runs."""
    r = np.random.default_rng(0)
    return tuple(np.percentile(r.choice(x, (n, len(x))).mean(1), [2.5, 97.5]))


def summarise(df):
    rows = []
    for (sim, det), g in df.groupby(['sim', 'det'], sort=True):
        null = g[g.leak == 'none']
        lo, hi = boot_ci(null.fa30.values)
        rec = {'sim': sim, 'det': det, 'FA/30d': '%.2f [%.2f, %.2f]' % (null.fa30.mean(), lo, hi)}
        for lk, sz in CASES[1:]:
            c = g[(g.leak == lk) & (g['size'] == sz)]
            k, n = int(c.detected.sum()), len(c)
            lo, hi = wilson(k, n)
            med = c.delay_h.median()
            rec[f'{lk} {sz} det'] = '%d/%d [%.0f-%.0f%%]' % (k, n, 100 * lo, 100 * hi)
            rec[f'{lk} {sz} delay h'] = '-' if np.isnan(med) else '%.0f' % med
        rows.append(rec)
    return pd.DataFrame(rows)


def score(pkl, workers=6, names=None):
    jobs = [(sim, s, lk, sz, os.path.abspath(pkl)) + ((names,) if names else ()) for sim in SEEDS for s in SEEDS[sim] for lk, sz in CASES]
    with Pool(workers) as p:
        return pd.DataFrame([r for rr in p.map(score_one, jobs) for r in rr])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['gen', 'score']); ap.add_argument('pkl', nargs='?')
    ap.add_argument('--workers', type=int, default=4); ap.add_argument('--csv')
    a = ap.parse_args()
    if a.cmd == 'gen':
        jobs = [(s, lk, sz) for s in SEEDS['omc'] for lk, sz in CASES]
        bad = 0
        with Pool(a.workers) as p:
            for i, (job, st) in enumerate(p.imap_unordered(gen_one, jobs)):
                bad += st not in ('ok', 'cached')
                print(f'{i + 1}/{len(jobs)} {job} {st}', flush=True)
        print('failed:', bad)
    else:
        df = score(a.pkl, a.workers)
        if a.csv:
            df.to_csv(a.csv, index=False)
        print(summarise(df).to_string(index=False))
