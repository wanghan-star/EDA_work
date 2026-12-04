# RTL optimization report: `verified_radix2_div`

- generated: 2026-12-04 04:08:14
- input: `/f/Projects/EDA_work/rtl_agent/cases/public/case8/rtl.v`
- design: top=verified_radix2_div, sequential, 9 ports, ~47 FF bits; clocks: clk(posedge); sync resets: rst(active-high)
- result: **OPTIMIZED**, verification tier: **strict**
- acceptance policy: formal `--accept bounded`, relaxed fallback on

## Metrics (Yosys + ABC, Nangate45; complete area incl. registers, longest-path delay)

| metric | baseline | optimized | change |
|---|---:|---:|---:|
| total area (um^2) | 421.610 | 396.340 | -6.0% |
| of which flip-flops | 149.226 | 144.704 | -3.0% |
| longest-path delay (ps) | 506.95 | 495.36 | -2.3% |
| cells on that path | 11 | 11 | +0.0% |
| synth flow: total area (um^2) | 404.586 | 391.286 | -3.3% |
| synth flow: of which flip-flops | 149.226 | 144.704 | -3.0% |
| synth flow: longest-path delay (ps) | 523.49 | 520.93 | -0.5% |
| synth flow: cells on that path | 11 | 11 | +0.0% |
| run_demo.sh area / ltp (no FFs, legacy) | 238.602 / 84 | 219.184 / 81 | |

Flow: read_verilog -sv; flatten; `proc; opt; memory; opt; techmap; opt` (run_demo.sh front end) or `synth -flatten`; dfflibmap -liberty; abc -liberty (default script + `stime -p`); stat -liberty. Delay = longest combinational path between ports/flip-flops reported by ABC `stime`; cells = cells on the longest such path (Yosys `sta` unit-delay model). A result counts if it gains under the run_demo front end; this one also gains under `synth -flatten`.

## Equivalence evidence

- sim: 15000 vectors/cycles strict-VCD PASS; course stimuli PASS: case8_tb.v; formal: PROVED (temporal induction succeeded (length 22))
- checks: port/width identity, 4-state iverilog co-simulation with course-identical VCD event comparison (reset-first and pre-reset-X stimuli), Yosys/ABC formal proof (combinational: ABC iprove on a miter; sequential: SAT temporal induction / BMC).

## What changed (agent plan)

ABC logic re-synthesis (dc2x3) of c06

## Cost

- LLM calls: 6, tokens: 29568 (prompt 18859, completion 10709, of which reasoning 0)
- wall time: 526.8s (LLM 89.3s)
- stop reason: budget exhausted

## Iterations

| id | origin | status | area | delay (ps) | note |
|---|---|---|---:|---:|---|
| c01 | init:conservative | no-gain | 421.6 | 506.8 | [metrics] area 421.6, delay 506.8 ps, depth 11 is not better than the baseline area 421.6, |
| c02 | init:sequential | relaxed | 411.0 | 484.4 | [simulation mismatch at cycle 4 (t=42000ps, no_reset_first)] output `result`: expected 'bx |
| c03 | init:storage | no-gain | 422.7 | 506.8 | [metrics] area 422.7, delay 506.8 ps, depth 11 is not better than the baseline area 421.6, |
| c04 | repair(c02) | no-gain | 421.6 | 506.9 | [metrics] area 421.6, delay 506.9 ps, depth 11 is not better than the baseline area 421.6, |
| c05 | init:datapath | format | - | - | No complete ```verilog block defining module `verified_radix2_div` was found. |
| c06 | repair(c05) | timing-worse | 415.8 | 647.8 | [metrics] the design is functionally correct (verified) and its area is good (area 415.8,  |
| c07 | resynth:deep(orig) | verified | 420.0 | 497.0 |  |
| c08 | resynth:deep_s7(orig) | duplicate | 420.0 | 497.0 | same area/delay/cell mix as a candidate already verified |
| c09 | resynth:deep_l(orig) | timing-worse | 417.4 | 518.8 | [metrics] the design is functionally correct (verified) and its area is good (area 417.4,  |
| c10 | resynth:deep_bd(orig) | verified | 415.8 | 488.0 |  |
| c11 | resynth:syn3(orig) | timing-worse | 412.6 | 560.8 | [metrics] the design is functionally correct (verified) and its area is good (area 412.6,  |
| c12 | resynth:syn4(orig) | verified | 415.2 | 482.2 |  |
| c13 | resynth:syn2_dch(orig) | verified | 416.0 | 469.4 |  |
| c14 | resynth:dc2x3(orig) | no-gain | 422.7 | 495.1 | [metrics] area 422.7, delay 495.1 ps, depth 12 is not better than the baseline area 421.6, |
| c15 | resynth:deep(c06) | timing-worse | 395.0 | 530.4 | [metrics] the design is functionally correct (verified) and its area is good (area 395.0,  |
| c16 | resynth:deep_s7(c06) | duplicate | 395.0 | 530.4 | same area/delay/cell mix as a candidate already verified |
| c17 | resynth:deep_l(c06) | timing-worse | 390.0 | 525.2 | [metrics] the design is functionally correct (verified) and its area is good (area 390.0,  |
| c18 | resynth:deep_bd(c06) | timing-worse | 407.5 | 510.9 | [metrics] the design is functionally correct (verified) and its area is good (area 407.5,  |
| c19 | resynth:syn3(c06) | no-gain | 422.1 | 568.5 | [metrics] area 422.1, delay 568.5 ps, depth 11 is not better than the baseline area 421.6, |
| c20 | resynth:syn4(c06) | verified | 409.1 | 447.2 |  |
| c21 | resynth:syn2_dch(c06) | verified | 403.0 | 458.7 |  |
| c22 **(final)** | resynth:dc2x3(c06) | verified | 396.3 | 495.4 |  |
| c23 | resynth:deep(c02) | verified | 397.7 | 503.4 |  |
| c24 | resynth:deep_s7(c02) | verified | 401.9 | 466.4 |  |
| c25 | resynth:deep_l(c02) | timing-worse | 401.7 | 533.6 | [metrics] the design is functionally correct (verified) and its area is good (area 401.7,  |
| c26 | resynth:deep_bd(c02) | timing-worse | 399.0 | 590.1 | [metrics] the design is functionally correct (verified) and its area is good (area 399.0,  |
| c27 | resynth:syn3(c02) | timing-worse | 418.4 | 530.4 | [metrics] the design is functionally correct (verified) and its area is good (area 418.4,  |
| c28 | resynth:syn4(c02) | timing-worse | 413.6 | 566.3 | [metrics] the design is functionally correct (verified) and its area is good (area 413.6,  |
| c29 | resynth:syn2_dch(c02) | verified | 403.0 | 473.0 |  |
| c30 | resynth:dc2x3(c02) | verified | 402.2 | 479.0 |  |

## Agent graph trace

setup(16.02s) -> arithmetic(0.0s) -> evaluate_arithmetic(0.0s) -> generate(17.56s) -> evaluate(31.01s) -> repair(16.15s) -> evaluate(2.94s) -> refine(32.52s) -> evaluate_refine(0.07s) -> repair(10.59s) -> evaluate(44.56s) -> resynth(51.39s) -> evaluate_resynth(158.2s) -> finalize(0.0s)
