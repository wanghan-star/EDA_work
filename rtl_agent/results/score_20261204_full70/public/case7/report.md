# RTL optimization report: `verified_adder_64bit`

- generated: 2026-12-04 04:03:58
- input: `/f/Projects/EDA_work/rtl_agent/cases/public/case7/rtl.v`
- design: top=verified_adder_64bit, sequential, 7 ports, ~360 FF bits; clocks: clk(posedge); async resets: rst_n(active-low)
- result: **OPTIMIZED**, verification tier: **strict**
- acceptance policy: formal `--accept bounded`, relaxed fallback on

## Metrics (Yosys + ABC, Nangate45; complete area incl. registers, longest-path delay)

| metric | baseline | optimized | change |
|---|---:|---:|---:|
| total area (um^2) | 2525.670 | 2449.328 | -3.0% |
| of which flip-flops | 1915.200 | 0.000 | -100.0% |
| longest-path delay (ps) | 659.13 | 614.71 | -6.7% |
| cells on that path | 18 | 15 | -16.7% |
| synth flow: total area (um^2) | 2471.140 | 2438.422 | -1.3% |
| synth flow: of which flip-flops | 1915.200 | 0.000 | -100.0% |
| synth flow: longest-path delay (ps) | 651.79 | 659.78 | +1.2% |
| synth flow: cells on that path | 18 | 18 | +0.0% |
| run_demo.sh area / ltp (no FFs, legacy) | 485.716 / 68 | 426.93 / 58 | |

Flow: read_verilog -sv; flatten; `proc; opt; memory; opt; techmap; opt` (run_demo.sh front end) or `synth -flatten`; dfflibmap -liberty; abc -liberty (default script + `stime -p`); stat -liberty. Delay = longest combinational path between ports/flip-flops reported by ABC `stime`; cells = cells on the longest such path (Yosys `sta` unit-delay model). A result counts if it gains under the run_demo front end; this one does not gain under `synth -flatten`.

## Equivalence evidence

- sim: 15000 vectors/cycles strict-VCD PASS; course stimuli PASS: case7_tb.v; formal: PROVED (temporal induction succeeded (length 4))
- checks: port/width identity, 4-state iverilog co-simulation with course-identical VCD event comparison (reset-first and pre-reset-X stimuli), Yosys/ABC formal proof (combinational: ABC iprove on a miter; sequential: SAT temporal induction / BMC).

## What changed (agent plan)

ABC logic re-synthesis (syn2_dch) of c01

## Cost

- LLM calls: 4, tokens: 20881 (prompt 12941, completion 7940, of which reasoning 0)
- wall time: 271.1s (LLM 54.5s)
- stop reason: no further gain

## Iterations

| id | origin | status | area | delay (ps) | note |
|---|---|---|---:|---:|---|
| c01 | arithmetic:fused_all | verified | 2412.4 | 659.1 |  |
| c02 | arithmetic:fused_0 | timing-worse | 2486.3 | 666.5 | [metrics] the design is functionally correct (verified) and its area is good (area 2486.3, |
| c03 | arithmetic:fused_1 | timing-worse | 2488.4 | 756.5 | [metrics] the design is functionally correct (verified) and its area is good (area 2488.4, |
| c04 | arithmetic:fused_2 | timing-worse | 2483.6 | 733.4 | [metrics] the design is functionally correct (verified) and its area is good (area 2483.6, |
| c05 | arithmetic:cla4_all | timing-worse | 2457.0 | 716.9 | [metrics] the design is functionally correct (verified) and its area is good (area 2457.0, |
| c06 | arithmetic:cla4_0 | timing-worse | 2502.8 | 706.3 | [metrics] the design is functionally correct (verified) and its area is good (area 2502.8, |
| c07 | arithmetic:cla4_1 | timing-worse | 2498.8 | 756.5 | [metrics] the design is functionally correct (verified) and its area is good (area 2498.8, |
| c08 | arithmetic:cla4_2 | timing-worse | 2497.2 | 726.3 | [metrics] the design is functionally correct (verified) and its area is good (area 2497.2, |
| c09 | arithmetic:cla8_all | verified | 2475.9 | 654.7 |  |
| c10 | arithmetic:cla8_0 | timing-worse | 2515.6 | 666.5 | [metrics] the design is functionally correct (verified) and its area is good (area 2515.6, |
| c11 | arithmetic:cla8_1 | timing-worse | 2506.5 | 666.5 | [metrics] the design is functionally correct (verified) and its area is good (area 2506.5, |
| c12 | arithmetic:cla8_2 | timing-worse | 2507.6 | 666.5 | [metrics] the design is functionally correct (verified) and its area is good (area 2507.6, |
| c13 | init:conservative | fail-sim | 1502.4 | 733.4 | [simulation mismatch at cycle 12 (t=125000ps, reset_first)] output `result`: expected 1096 |
| c14 | init:sequential | fail-sim | 2191.3 | 771.4 | [simulation mismatch at cycle 16 (t=165000ps, reset_first)] output `result`: expected 1392 |
| c15 | init:storage | no-gain | 2525.7 | 659.1 | [metrics] area 2525.7, delay 659.1 ps, depth 18 is not better than the baseline area 2525. |
| c16 | refine#1(c01) | not-better | 2412.4 | 659.1 |  |
| c17 | resynth:deep(orig) | no-gain | 2585.5 | 625.3 | [metrics] area 2585.5, delay 625.3 ps, depth 18 is not better than the baseline area 2525. |
| c18 | resynth:deep_s7(orig) | no-gain | 2588.2 | 655.3 | [metrics] area 2588.2, delay 655.3 ps, depth 18 is not better than the baseline area 2525. |
| c19 | resynth:deep_l(orig) | no-gain | 2585.5 | 625.3 | [metrics] area 2585.5, delay 625.3 ps, depth 18 is not better than the baseline area 2525. |
| c20 | resynth:deep_bd(orig) | no-gain | 2555.5 | 628.4 | [metrics] area 2555.5, delay 628.4 ps, depth 18 is not better than the baseline area 2525. |
| c21 | resynth:syn3(orig) | no-gain | 2605.5 | 780.3 | [metrics] area 2605.5, delay 780.3 ps, depth 15 is not better than the baseline area 2525. |
| c22 | resynth:syn4(orig) | no-gain | 2556.3 | 713.8 | [metrics] area 2556.3, delay 713.8 ps, depth 17 is not better than the baseline area 2525. |
| c23 | resynth:syn2_dch(orig) | no-gain | 2563.2 | 812.9 | [metrics] area 2563.2, delay 812.9 ps, depth 18 is not better than the baseline area 2525. |
| c24 | resynth:dc2x3(orig) | no-gain | 2552.5 | 658.0 | [metrics] area 2552.5, delay 658.0 ps, depth 18 is not better than the baseline area 2525. |
| c25 | resynth:dc2x3(c01) | not-better | 2475.1 | 643.8 |  |
| c26 **(final)** | resynth:syn2_dch(c01) | verified | 2449.3 | 614.7 |  |

## Agent graph trace

setup(16.75s) -> arithmetic(0.06s) -> evaluate_arithmetic(78.69s) -> generate(14.81s) -> evaluate(4.98s) -> refine(12.21s) -> evaluate_refine(2.38s) -> resynth(39.7s) -> evaluate_resynth(66.3s) -> finalize(0.0s)
