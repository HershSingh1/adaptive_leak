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

## Check 6: no-leak runs (flag: more than 2 false alarms per 30 days)
| Detector | ref total | ref per 30 d | omc total | omc per 30 d |
|---|---|---|---|---|
| A Night-only level | 15 | 7.5 FLAG | 27 | 5.4 FLAG |
| B Static physics | 8 | 4.0 FLAG | 8 | 1.6 |
| C Adaptive, no guardrails | 5 | 2.5 FLAG | 16 | 3.2 FLAG |
| D Adaptive, all guardrails | 7 | 3.5 FLAG | 8 | 1.6 |

omc false alarms by seed (1 to 5): A 0,15,4,0,8; B 0,8,0,0,0; C 3,2,2,3,6; D 0,7,0,0,1.

## Check 6: leak detection (flag: below 100 %)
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

## Median delay in hours (detected runs only) and pre-leak false alarms, omc
| Leak | A | B | C | D |
|---|---|---|---|---|
| creep 0.3 | 88.3 / 13 | 189.2 / 4 | 92.0 / 11 | 111.2 / 3 |
| ramp 0.1 | 32.5 / 13 | 52.4 / 4 | 25.1 / 11 | 26.2 / 4 |
| ramp 0.3 | 28.4 / 12 | 64.5 / 4 | 16.6 / 11 | 18.9 / 4 |

"Detected" means any alarm after leak onset, so with false-alarm rates this high some detections could be chance.
