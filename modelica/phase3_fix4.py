"""Phase 3 fix 4: ONE threshold set (h, h_d, c_v) calibrated on truth_sim tune seeds AND omc no-leak runs together.
Pooled false-alarm rate = 0.5 * truth mean + 0.5 * omc mean, target 1 per 30 d (same 25 % / 15 % shares for D's frozen / hold channels as run_experiments).
Cross-fit: thresholds from omc 1001-15 are scored on omc 1016-30 and vice versa; 'all' uses all 30 (final thresholds)."""
import os, sys, pickle, time
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]
import numpy as np, pandas as pd
import model as M, truth_sim as ts, run_experiments as RE, transfer as T, phase3_fix1 as P1

G = {}
TRUTH_CAL = list(range(20000, 20080))
FA_T = 1.0


def _init(guess):
    G['g'] = guess


def view_for(sim, seed):
    if sim == 'truth':
        return ts.observations(ts.simulate(ts.make_scenario(seed, 'tune')))      # 60 days, as in calibration
    return T.view('omc', seed, 'none', 0.0)[1]


def rate_job(a):
    sim, seed, name, cfg = a
    v = view_for(sim, seed); w = cfg['warm']; days = v['days']
    base = dict(cfg, frozen=False, verify=False) if cfg['mode'] == 'KF' else cfg
    out = []
    for h in RE.H_GRID:
        al = M.run(v, base, G['g'], h=float(h))['alarms']
        out.append(RE.fa_rate(al, w * 24.0, days * 24.0))
    return sim, name, np.array(out)


def side_job(a):
    sim, seed, name, cfg, h = a
    v = view_for(sim, seed)
    r = M.run(v, dict(cfg, frozen=True, verify=True, h_d=1e9, c_v=1e9), G['g'], h=h)
    return sim, r['t'], r['d'], r['hold_r'], v['days']


def calibrate_joint(pool, cfgs, names, omc_seeds):
    out = {}
    for nm in names:
        cfg = cfgs[nm]
        sf = 0.25 if cfg.get('frozen') else 0.0; sv = 0.15 if cfg.get('verify') else 0.0
        jobs = [('truth', s, nm, cfg) for s in TRUTH_CAL] + [('omc', s, nm, cfg) for s in omc_seeds]
        res = pool.map(rate_job, jobs, chunksize=4)
        rt = np.mean([r for sim, _, r in res if sim == 'truth'], 0); ro = np.mean([r for sim, _, r in res if sim == 'omc'], 0)
        h = RE.pick(0.5 * rt + 0.5 * ro, RE.H_GRID, FA_T * (1 - sf - sv))
        new = dict(cfg, h=h, h_rate_truth=float(np.interp(h, RE.H_GRID, rt)), h_rate_omc=float(np.interp(h, RE.H_GRID, ro)))
        if cfg['mode'] == 'KF' and (sf or sv):
            side = pool.map(side_job, [('truth', s, nm, cfg, h) for s in TRUTH_CAL] + [('omc', s, nm, cfg, h) for s in omc_seeds], chunksize=4)
            w = cfg['warm']
            if sf:
                grid = np.array([2, 3, 4, 6, 8, 11, 15, 20, 30, 45, 70, 100.0])
                def rr(sim):
                    return np.array([np.mean([len(M.cusum_alarms(np.nan_to_num(d), ~np.isnan(d), t, g, M.K_DIV)) / max(days - w, 1) * 30
                                              for s_, t, d, _, days in side if s_ == sim]) for g in grid])
                new['h_d'] = RE.pick(0.5 * rr('truth') + 0.5 * rr('omc'), grid, FA_T * sf)
            if sv:                                   # omc views carry no hold tests, so c_v comes from truth_sim only
                grid = np.array([1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 14.0])
                rv = [np.mean([sum(1 for _, r in hold if r > g) / max(days - w, 1) * 30 for s_, _, _, hold, days in side if s_ == 'truth']) for g in grid]
                new['c_v'] = RE.pick(np.array(rv), grid, FA_T * sv)
        out[nm] = new
    return out


if __name__ == '__main__':
    guess, base = pickle.load(open(os.path.join(P1.OUT, 'nt_baseline.pkl'), 'rb'))      # configs from the baseline (new tune world)
    DN = T.NAMES[3]
    variants = {'D0.03': dict(rho=0.03, pause=0.25), 'D0.01': dict(rho=0.01, pause=0.25)}
    allrows = []
    folds = {'A': (range(1001, 1016), range(1016, 1031)), 'B': (range(1016, 1031), range(1001, 1016)), 'all': (range(1001, 1031), None)}
    with Pool(7, initializer=_init, initargs=(guess,)) as pool:
        for fk, (cal_s, score_s) in folds.items():
            for vk, over in variants.items():
                cfgs = {k: dict(v) for k, v in base.items()}
                cfgs[DN] = dict(base[DN], **over)
                names = T.NAMES if vk == 'D0.03' else [DN]
                cal = calibrate_joint(pool, cfgs, names, list(cal_s))
                cfgs.update(cal)
                pkl = os.path.join(P1.OUT, f'fix4_{fk}_{vk}.pkl'); pickle.dump((guess, cfgs), open(pkl, 'wb'))
                print(fk, vk, {n[0]: dict(h=round(c['h'], 2), h_d=round(c['h_d'], 1), c_v=round(c['c_v'], 2), truth_rate=round(c.get('h_rate_truth', np.nan), 2), omc_rate=round(c.get('h_rate_omc', np.nan), 2)) for n, c in cal.items()}, flush=True)
                if score_s is not None:
                    saved = T.SEEDS; T.SEEDS = {'truth': saved['truth'], 'omc': score_s}
                    df = T.score(pkl, 7, names=names); T.SEEDS = saved
                    df['fold'], df['variant'] = fk, vk; allrows.append(df)
    df = pd.concat(allrows); df.to_csv(os.path.join(P1.OUT, 'fix4_scores.csv'), index=False)
