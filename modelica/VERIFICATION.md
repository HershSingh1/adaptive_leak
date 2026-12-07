# OpenModelica tube study: verification

Date: 2026-12-03. omc: OpenModelica v1.26.3 (64-bit). Commit: 8a4b02587525a03f77469f19bcde153d620fb908 (branch verify/openmodelica).

| Check | Result | Key numbers | Surprising |
|---|---|---|---|
| 1 Setup | PASS | Branch verify/openmodelica; `git status --short` empty; all 5 files present | Nothing |
| 2 omc | PASS | v1.26.3 | Installed but not on PATH; the Nov 16 run notes say it was not installed |
| 3 Compile | PASS | 178 equations, 178 variables; empty error string | Nothing |
| 4 Sealed tube | PASS | T_gas 293.000 to 297.998 K; expected 99.16324 Pa, observed 99.16324 Pa; error about 3e-12 %; 0 pump starts | omc warns about parameters overridden to zero; the result matches anyway |
| 5 omc vs Python mirror | **FAIL** | Max difference 1.379 Pa (limit 0.1); pump starts 27 and 27; 3 of 2881 samples over 0.1 Pa; median 0.0004 Pa | All 3 fall in or right at a 42 s pump-down, where a small timing shift gives a large pressure difference |
| 6 Pipeline | **FAIL** (flags below) | ref: 40 days, 2 seeds. omc: 40 days, 5 seeds | For seeds 1 and 2, no-leak false-alarm counts are identical in ref and omc |

## Check 5 follow-up (diagnostic, not part of the pass criterion)
A copy of the mirror run in memory with max_step=60 and rtol=1e-9 differs from the default mirror by up to 1.84 Pa and from omc by up to 0.68 Pa (3 samples over 0.1 Pa). The maximum pointwise difference therefore depends on solver settings. It still exceeds the limit.

**Which fit:** the three check 6 sections below were scored with the **quick-fit** `fitted.pkl`, on omc seeds 1-5. Those seeds are diagnostics only and are not results. For full-fit and final numbers see "Transfer study".

## Check 6, quick fit: no-leak runs (flag: more than 2 false alarms per 30 days)
| Detector | ref total | ref per 30 d | omc total | omc per 30 d |
|---|---|---|---|---|
| A Night-only level | 15 | 7.5 FLAG | 27 | 5.4 FLAG |
| B Static physics | 8 | 4.0 FLAG | 8 | 1.6 |
| C Adaptive, no guardrails | 5 | 2.5 FLAG | 16 | 3.2 FLAG |
| D Adaptive, all guardrails | 7 | 3.5 FLAG | 8 | 1.6 |

omc false alarms by seed (1 to 5): A 0,15,4,0,8; B 0,8,0,0,0; C 3,2,2,3,6; D 0,7,0,0,1.

## Check 6, quick fit: leak detection (flag: below 100 %)
| Leak | Detector | ref detected | omc detected |
|---|---|---|---|
| creep 0.3 | A | 2/2 | 5/5 |
| creep 0.3 | B | 2/2 | 3/5 FLAG |
| creep 0.3 | C | 2/2 | 5/5 |
| creep 0.3 | D | 2/2 | 5/5 |
| ramp 0.1 | A | 2/2 | 5/5 |
| ramp 0.1 | B | 2/2 | 2/5 FLAG |
| ramp 0.1 | C | 1/2 FLAG | 4/5 FLAG |
| ramp 0.1 | D | 2/2 | 5/5 |
| ramp 0.3 | A | 2/2 | 5/5 |
| ramp 0.3 | B | 2/2 | 4/5 FLAG |
| ramp 0.3 | C | 2/2 | 5/5 |
| ramp 0.3 | D | 2/2 | 5/5 |

## Check 6, quick fit: median delay in hours (detected runs only) and pre-leak false alarms, omc
| Leak | A | B | C | D |
|---|---|---|---|---|
| creep 0.3 | 88.3 / 13 | 189.2 / 4 | 92.0 / 11 | 111.2 / 3 |
| ramp 0.1 | 32.5 / 13 | 52.4 / 4 | 25.1 / 11 | 26.2 / 4 |
| ramp 0.3 | 28.4 / 12 | 64.5 / 4 | 16.6 / 11 | 18.9 / 4 |

"Detected" means any alarm after leak onset, so with false-alarm rates this high some detections could be chance.

# Transfer study (branch improve/tube-transfer)

Date: 2026-12-07. Goal: make the detectors work on both truth_sim and the OpenModelica tube. `TubeStudy.mo` was not edited.

## Seed groups
| Group | truth_sim | omc | Use |
|---|---|---|---|
| TUNE | 20000-20029 for scoring, 20000-20079 for threshold calibration | 1001-1030 | All choices |
| TEST | 30000-30019 | 2001-2030 | One final scoring |
| Diagnostic | - | 1-5 | Check 6 above; not results |

Runs are 40 days, with four cases per seed: no leak, ramp 0.3, creep 0.3, ramp 0.1. "Detected" means any alarm after leak onset.

## Fits
| Fit | D rho | D pause | h (A, B, C, D) | D h_d | D c_v |
|---|---|---|---|---|---|
| quick | 0.003 | 0.25 | 1.53, 21.6, 1.30, 4.72 | 21.2 | 3.0 |
| full | 0.03 | 0.25 | 4.03, 54.5, 1.36, 4.32 | 100 | 4.0 |
| final | 0.03 | 0.25 | 3.77, 14.5, 1.86, 5.44 | 28.2 | 7.5 |

## What changed
- `truth_sim.py`: the tune split now includes solar lag and wind/rain, in addition to second outgassing and seal aging. Train and test splits are unchanged.
- Thresholds (h, h_d, c_v): one set, calibrated on both simulators with equal weight, target 1 false alarm per 30 days. omc has no hold tests, so c_v comes from truth_sim only.
- `model.py`: unchanged. The learned aging term tried in fix 1 was removed before commit, so the aging (`AG_`) rows below cannot be rerun with this code.
- `modelica/transfer.py`, `phase3_*.py`, `phase4.py`: the harness and experiment scripts.
- Tried and not adopted: aging term, different rho or pause, different settle value, Ridge retrained with Modelica runs.

## Phase 1: quick fit vs full fit on TUNE
These used the **old** tune split (without solar lag and wind/rain), so they do not compare directly with later TUNE tables.

### Quick fit
| Sim | Det | FA/30d | Detected | Median delay h | ramp 0.3 / creep 0.3 / ramp 0.1 |
|---|---|---|---|---|---|
| omc | A | 2.27 | 88% | 40 | 28 / 26 / 25 |
| omc | B | 0.53 | 87% | 75 | 30 / 25 / 23 |
| omc | C | 3.20 | 92% | 23 | 30 / 28 / 25 |
| omc | D | 1.03 | 99% | 35 | 30 / 30 / 29 |
| truth | A | 1.20 | 77% | 51 | 29 / 21 / 19 |
| truth | B | 0.40 | 96% | 46 | 30 / 28 / 28 |
| truth | C | 0.60 | 96% | 18 | 30 / 29 / 27 |
| truth | D | 0.27 | 99% | 26 | 30 / 30 / 29 |

### Full fit
| Sim | Det | FA/30d | Detected | Median delay h | ramp 0.3 / creep 0.3 / ramp 0.1 |
|---|---|---|---|---|---|
| omc | A | 0.70 | 72% | 95 | 28 / 21 / 16 |
| omc | B | 0.03 | 77% | 144 | 27 / 24 / 18 |
| omc | C | 2.83 | 90% | 23 | 30 / 27 / 24 |
| omc | D | 1.27 | 99% | 32 | 30 / 30 / 29 |
| truth | A | 0.20 | 58% | 118 | 27 / 13 / 12 |
| truth | B | 0.03 | 96% | 93 | 30 / 28 / 28 |
| truth | C | 0.53 | 94% | 20 | 30 / 28 / 27 |
| truth | D | 0.27 | 99% | 26 | 30 / 30 / 29 |

## Phase 2: diagnosis
| Question | Finding |
|---|---|
| omc seed 2, full-fit D (4 alarms) | At fixed thresholds, turning the pause off gave 0 alarms; raising rho to 0.1 with the pause on gave 2. The pause was blocking learning |
| Is seal aging behind false alarms across TUNE seeds? | No: correlation 0.05. Seeds 1018 (14 alarms) and 1026 (8) dominate |
| Detector A on omc | No adapter bug (4.40 windows per day in both). Alarms follow a quiet calibration period and a noisier evaluation period (spread ratio 1.38 vs 1.00, correlation 0.91), linked to outdoor conditions |

The seed 2 finding did not hold once thresholds were recalibrated for each setting (Phase 3, fix 1).

## Phase 3: fixes, TUNE only
### Fix 1, aging term and rho / pause, old tune split
| Config | truth FA | truth det | omc FA | omc det |
|---|---|---|---|---|
| rho0.03_p0.25 | 0.27 | 0.99 | 1.27 | 0.99 |
| rho0.03_p0.5 | 0.37 | 1.00 | 1.37 | 0.99 |
| rho0.03_p0.75 | 0.37 | 1.00 | 1.30 | 0.97 |
| rho0.03_pNone | 0.33 | 0.99 | 1.43 | 0.97 |
| rho0.01_p0.25 | 0.13 | 1.00 | 0.43 | 0.97 |
| rho0.01_p0.5 | 0.17 | 1.00 | 0.73 | 0.98 |
| rho0.01_p0.75 | 0.17 | 1.00 | 0.80 | 0.96 |
| rho0.01_pNone | 0.23 | 1.00 | 0.77 | 0.94 |
| rho0.1_p0.25 | 0.43 | 0.96 | 1.87 | 0.98 |
| rho0.1_p0.5 | 0.37 | 0.96 | 2.27 | 0.93 |
| rho0.1_p0.75 | 0.27 | 0.96 | 2.40 | 0.93 |
| rho0.1_pNone | 0.40 | 0.96 | 2.37 | 0.93 |
| AG_rho0.03_p0.25 | 0.30 | 0.99 | 1.17 | 0.99 |
| AG_rho0.03_p0.5 | 0.37 | 0.99 | 1.57 | 0.99 |
| AG_rho0.01_p0.25 | 0.17 | 1.00 | 0.93 | 0.99 |
| AG_rho0.01_p0.5 | 0.17 | 1.00 | 1.00 | 0.99 |
| AG_rho0.1_p0.25 | 0.43 | 0.94 | 1.90 | 0.96 |
| AG_rho0.1_p0.5 | 0.37 | 0.94 | 2.30 | 0.93 |
| rho0.003_p0.25 | 0.10 | 0.99 | 0.10 | 0.88 |
| rho0.003_p0.5 | 0.10 | 0.99 | 0.30 | 0.90 |
| rho0.001_p0.25 | 0.10 | 0.98 | 0.07 | 0.81 |
| rho0.001_p0.5 | 0.10 | 0.99 | 0.07 | 0.82 |

rho 0.01 / pause 0.25 was adopted here, then dropped after the tune split changed.

### Fix 2, adapter
No adapter bug was found. Settle values 1, 2, 3 and 6 gave differences within noise (omc FA/30d: A 0.70, 0.47, 0.27, 0.27; D 1.27, 1.10, 1.07, 0.93). Not adopted.

### Tune split change, new baseline
Thresholds recalibrated on truth_sim only: h A 4.43, B 21.95, C 1.88, D 5.14; D h_d 48.6, c_v 7.6.

| Sim | Det | FA/30d | Detected | Median delay h | ramp 0.3 / creep 0.3 / ramp 0.1 |
|---|---|---|---|---|---|
| omc | A | 0.60 | 71% | 99 | 28 / 21 / 15 |
| omc | B | 0.27 | 90% | 84 | 30 / 26 / 25 |
| omc | C | 1.13 | 82% | 28 | 29 / 23 / 22 |
| omc | D | 0.77 | 98% | 38 | 30 / 29 / 29 |
| truth | A | 0.23 | 59% | 128 | 27 / 14 / 12 |
| truth | B | 0.07 | 83% | 75 | 28 / 26 / 21 |
| truth | C | 1.13 | 90% | 26 | 30 / 26 / 25 |
| truth | D | 0.27 | 96% | 35 | 30 / 29 / 27 |

### Fix 1 re-check, new tune split
| Config | truth FA | truth det | omc FA | omc det |
|---|---|---|---|---|
| nt_rho0.003_p0.25 | 0.13 | 0.90 | 0.33 | 0.91 |
| nt_rho0.003_p0.5 | 0.27 | 0.92 | 0.53 | 0.93 |
| nt_rho0.01_p0.25 | 0.17 | 0.93 | 0.50 | 0.97 |
| nt_rho0.01_p0.5 | 0.40 | 0.96 | 0.70 | 0.97 |
| nt_rho0.03_p0.25 | 0.27 | 0.96 | 0.77 | 0.98 |
| nt_rho0.03_p0.5 | 0.63 | 0.97 | 0.80 | 0.94 |

A tie with the baseline. Not adopted.

### Fix 3, Ridge retrained with Modelica runs
No gain on the old or new tune split. Not adopted (`results/p3/nt_fix3_scores.csv`).

### Fix 4, joint thresholds (adopted), cross-fitted
Thresholds from one half of the omc seeds are scored on the other half. The final fit uses all 30. truth_sim values are the average of the two folds.

| Sim | Det | FA/30d | Detected | Median delay h | ramp 0.3 / creep 0.3 / ramp 0.1 |
|---|---|---|---|---|---|
| omc | A | 0.90 | 73% | 83 | 28 / 21 / 17 |
| omc | B | 0.53 | 91% | 58 | 30 / 26 / 26 |
| omc | C | 1.17 | 82% | 28 | 29 / 23 / 22 |
| omc | D | 0.73 | 93% | 43 | 30 / 28 / 26 |
| truth | A | 0.27 | 63% | 120 | 27.5 / 15.5 / 13.5 |
| truth | B | 0.15 | 86% | 59 | 29 / 26 / 22 |
| truth | C | 1.17 | 90% | 26 | 30 / 26 / 25 |
| truth | D | 0.27 | 94% | 38 | 30 / 29 / 26 |

No change helped one simulator while hurting the other by more than 20 percent. D's omc detection fell from 98% to 93%.

## Phase 4: final scoring on TEST
Scored once, after the final thresholds were frozen. All 120 omc TEST runs completed. FA/30d intervals resample whole runs; rate intervals are Wilson; delay is the median over detected runs.

### TEST, OpenModelica (30 seeds)
| Fit | Det | FA/30d [95%] | No-leak runs with an alarm | Leaks detected [Wilson 95%] | Median delay h [95%] | ramp 0.3 / creep 0.3 / ramp 0.1 | Pre-leak false alarms |
|---|---|---|---|---|---|---|---|
| quick | A | 1.70 [1.00, 2.53] | 16/30 [36-70%] | 82/90 [83-95%] | 65 [54, 83] | 30 / 27 / 25 | 93 |
| quick | B | 0.10 [0.00, 0.27] | 2/30 [2-21%] | 74/90 [73-89%] | 77 [53, 97] | 29 / 24 / 21 | 1 |
| quick | C | 2.53 [1.73, 3.43] | 23/30 [59-88%] | 84/90 [86-97%] | 22 [18, 30] | 30 / 28 / 26 | 123 |
| quick | D | 0.40 [0.17, 0.67] | 9/30 [17-48%] | 88/90 [92-99%] | 28 [25, 51] | 30 / 29 / 29 | 11 |
| full | A | 0.47 [0.17, 0.83] | 8/30 [14-44%] | 66/90 [63-81%] | 103 [56, 150] | 28 / 20 / 18 | 24 |
| full | B | 0.00 [0.00, 0.00] | 0/30 [0-11%] | 64/90 [61-79%] | 147 [107, 177] | 28 / 19 / 17 | 0 |
| full | C | 2.33 [1.63, 3.10] | 25/30 [66-93%] | 85/90 [88-98%] | 25 [21, 34] | 29 / 28 / 28 | 123 |
| full | D | 0.40 [0.23, 0.60] | 11/30 [22-54%] | 85/90 [88-98%] | 28 [24, 38] | 30 / 28 / 27 | 14 |
| final | A | 0.53 [0.20, 0.93] | 9/30 [17-48%] | 68/90 [66-83%] | 112 [84, 150] | 29 / 20 / 19 | 33 |
| final | B | 0.07 [0.00, 0.17] | 2/30 [2-21%] | 79/90 [79-93%] | 60 [48, 91] | 30 / 26 / 23 | 1 |
| final | C | 1.07 [0.70, 1.43] | 19/30 [46-78%] | 80/90 [81-94%] | 26 [22, 42] | 29 / 27 / 24 | 42 |
| final | D | 0.17 [0.03, 0.30] | 5/30 [7-34%] | 82/90 [83-95%] | 35 [29, 57] | 30 / 27 / 25 | 8 |

Per leak case, final fit:

| Det | ramp 0.3 detected [95%], delay h [95%] | creep 0.3 detected [95%], delay h [95%] | ramp 0.1 detected [95%], delay h [95%] |
|---|---|---|---|
| A | 29/30 [83-99%], 38 [33, 95] | 20/30 [49-81%], 205 [142, 263] | 19/30 [46-78%], 145 [82, 215] |
| B | 30/30 [89-100%], 25 [20, 50] | 26/30 [70-95%], 142 [118, 193] | 23/30 [59-88%], 44 [37, 104] |
| C | 29/30 [83-99%], 14 [10, 18] | 27/30 [74-97%], 213 [117, 255] | 24/30 [63-90%], 25 [22, 29] |
| D | 30/30 [89-100%], 18 [15, 25] | 27/30 [74-97%], 112 [106, 166] | 25/30 [66-93%], 31 [28, 46] |

### TEST, truth_sim (20 seeds)
| Fit | Det | FA/30d [95%] | No-leak runs with an alarm | Leaks detected [Wilson 95%] | Median delay h [95%] | ramp 0.3 / creep 0.3 / ramp 0.1 | Pre-leak false alarms |
|---|---|---|---|---|---|---|---|
| quick | A | 1.85 [1.05, 2.80] | 16/20 [58-92%] | 51/60 [74-92%] | 53 [35, 63] | 20 / 17 / 14 | 45 |
| quick | B | 0.05 [0.00, 0.15] | 1/20 [1-24%] | 45/60 [63-84%] | 87 [61, 122] | 20 / 14 / 11 | 0 |
| quick | C | 3.75 [2.70, 4.80] | 18/20 [70-97%] | 57/60 [86-98%] | 25 [19, 34] | 20 / 20 / 17 | 153 |
| quick | D | 1.50 [0.55, 2.65] | 12/20 [39-78%] | 60/60 [94-100%] | 28 [24, 45] | 20 / 20 / 20 | 25 |
| full | A | 0.30 [0.05, 0.65] | 4/20 [8-42%] | 42/60 [57-80%] | 106 [70, 161] | 18 / 14 / 10 | 6 |
| full | B | 0.00 [0.00, 0.00] | 0/20 [0-16%] | 36/60 [47-71%] | 162 [132, 179] | 18 / 10 / 8 | 0 |
| full | C | 3.70 [2.75, 4.65] | 19/20 [76-99%] | 58/60 [89-99%] | 24 [19, 32] | 20 / 20 / 18 | 149 |
| full | D | 1.55 [0.70, 2.50] | 11/20 [34-74%] | 60/60 [94-100%] | 28 [23, 48] | 20 / 20 / 20 | 43 |
| final | A | 0.30 [0.05, 0.65] | 4/20 [8-42%] | 43/60 [59-81%] | 96 [61, 133] | 18 / 14 / 11 | 6 |
| final | B | 0.05 [0.00, 0.15] | 1/20 [1-24%] | 49/60 [70-89%] | 75 [48, 120] | 20 / 17 / 12 | 0 |
| final | C | 1.50 [0.90, 2.15] | 14/20 [48-85%] | 52/60 [76-93%] | 37 [23, 122] | 20 / 18 / 14 | 59 |
| final | D | 0.70 [0.20, 1.25] | 7/20 [18-57%] | 57/60 [86-98%] | 47 [30, 92] | 20 / 20 / 17 | 20 |

Per leak case, final fit:

| Det | ramp 0.3 detected [95%], delay h [95%] | creep 0.3 detected [95%], delay h [95%] | ramp 0.1 detected [95%], delay h [95%] |
|---|---|---|---|
| A | 18/20 [70-97%], 56 [38, 89] | 14/20 [48-85%], 207 [154, 288] | 11/20 [34-74%], 93 [37, 288] |
| B | 20/20 [84-100%], 42 [24, 54] | 17/20 [64-95%], 202 [128, 272] | 12/20 [39-78%], 48 [38, 132] |
| C | 20/20 [84-100%], 19 [12, 25] | 18/20 [70-97%], 195 [109, 320] | 14/20 [48-85%], 47 [22, 141] |
| D | 20/20 [84-100%], 24 [16, 29] | 20/20 [84-100%], 176 [115, 244] | 17/20 [64-95%], 42 [28, 62] |


### Final fit, TUNE vs TEST
| Sim | Det | FA/30d TUNE / TEST | Detected TUNE / TEST | Delay h TUNE / TEST | Worse on TEST |
|---|---|---|---|---|---|
| omc | A | 0.90 / 0.53 | 73% / 76% | 83 / 112 | delay |
| omc | B | 0.53 / 0.07 | 91% / 88% | 58 / 60 | detection, delay |
| omc | C | 1.17 / 1.07 | 82% / 89% | 28 / 26 | - |
| omc | D | 0.73 / 0.17 | 93% / 91% | 43 / 35 | detection |
| truth | A | 0.27 / 0.30 | 63% / 72% | 120 / 96 | FA |
| truth | B | 0.15 / 0.05 | 86% / 82% | 59 / 75 | detection, delay |
| truth | C | 1.17 / 1.50 | 90% / 87% | 26 / 37 | FA, detection, delay |
| truth | D | 0.27 / 0.70 | 94% / 95% | 38 / 47 | FA, delay |

## Conclusions
- **Final is not better than the baselines everywhere.** B gains the most: more detections and shorter delay than the full fit, with almost no false alarms.
- **C and D traded detection for fewer false alarms.** D on omc detects 82/90 in 35 h at 0.17 FA/30d; the quick fit detected 88/90 in 28 h at 0.40.
- **D remains the best overall,** with fewer than 1 FA/30d and at least 91% detection on both simulators.
- **Several TEST numbers are worse than TUNE** (table above). The largest is truth_sim D false alarms.
- C on truth_sim (1.50) is still above the target of 1.
- A, B and D are well below the target on TEST. Nothing was retuned after seeing TEST.

## Limitations
- truth_sim seeds 30000-30019 were not fully unseen: they were scored for false alarms with the quick fit during the earlier investigation, and `run_experiments.py` scores them as its E0 test split.
- Samples are small, and most intervals for D overlap between fits.
- Pooled detection intervals treat the three leak cases of a seed as independent, so they are too narrow.
- omc views have no hold tests, so D's verify channel never fires there.
- Pickles are not committed. The `phase3_*.py` scripts record the experiments in order; the old tune split results cannot be reproduced with the current `truth_sim.py`.
