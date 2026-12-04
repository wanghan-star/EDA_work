# RTL optimization report: `fixed_point_subtractor`

- generated: 2026-12-04 04:19:13
- input: `/f/Projects/EDA_work/rtl_agent/cases/public/case3/rtl.v`
- design: top=fixed_point_subtractor, combinational, 3 ports, ~0 FF bits
- result: **OPTIMIZED**, verification tier: **strict**
- acceptance policy: formal `--accept bounded`, relaxed fallback on

## Metrics (Yosys + ABC, Nangate45; complete area incl. registers, longest-path delay)

| metric | baseline | optimized | change |
|---|---:|---:|---:|
| total area (um^2) | 423.206 | 421.344 | -0.4% |
| of which flip-flops | 0.000 | 0.000 | n/a |
| longest-path delay (ps) | 1152.03 | 1138.86 | -1.1% |
| cells on that path | 32 | 31 | -3.1% |
| synth flow: total area (um^2) | 428.792 | 430.920 | +0.5% |
| synth flow: of which flip-flops | 0.000 | 0.000 | n/a |
| synth flow: longest-path delay (ps) | 1194.69 | 1372.99 | +14.9% |
| synth flow: cells on that path | 32 | 32 | +0.0% |
| run_demo.sh area / ltp (no FFs, legacy) | 423.206 / 32 | 421.344 / 31 | |

Flow: read_verilog -sv; flatten; `proc; opt; memory; opt; techmap; opt` (run_demo.sh front end) or `synth -flatten`; dfflibmap -liberty; abc -liberty (default script + `stime -p`); stat -liberty. Delay = longest combinational path between ports/flip-flops reported by ABC `stime`; cells = cells on the longest such path (Yosys `sta` unit-delay model). A result counts if it gains under the run_demo front end; this one does not gain under `synth -flatten`.

## Equivalence evidence

- sim: 20010 vectors/cycles strict-VCD PASS; course stimuli PASS: case3_tb.v; formal: PROVED (ABC iprove: miter output is constant 0)
- checks: port/width identity, 4-state iverilog co-simulation with course-identical VCD event comparison (reset-first and pre-reset-X stimuli), Yosys/ABC formal proof (combinational: ABC iprove on a miter; sequential: SAT temporal induction / BMC).

## What changed (agent plan)

ABC logic re-synthesis (dc2x3) of the original RTL

## Cost

- LLM calls: 4, tokens: 11183 (prompt 8239, completion 2944, of which reasoning 0)
- wall time: 165.4s (LLM 30.9s)
- stop reason: no further gain

## Iterations

| id | origin | status | area | delay (ps) | note |
|---|---|---|---:|---:|---|
| c01 | init:conservative | no-gain | 425.6 | 1136.0 | [metrics] area 425.6, delay 1136.0 ps, depth 32 is not better than the baseline area 423.2 |
| c02 | init:datapath | fail-sim | 408.8 | 1191.1 | [simulation mismatch at (t=32000ps, random)] output `c`: expected 4294967295(0xffffffff),  |
| c03 | repair(c02) | fail-sim | 399.5 | 1195.5 | [simulation mismatch at (t=522000ps, random)] output `c`: expected 2147483646(0x7ffffffe), |
| c04 | init:logic | fail-sim | 335.7 | 1771.7 | [simulation mismatch at (t=32000ps, random)] output `c`: expected 4294967295(0xffffffff),  |
| c05 | resynth:deep(orig) | timing-worse | 421.1 | 1217.9 | [metrics] the design is functionally correct (verified) and its area is good (area 421.1,  |
| c06 | resynth:deep_s7(orig) | timing-worse | 389.7 | 1262.8 | [metrics] the design is functionally correct (verified) and its area is good (area 389.7,  |
| c07 | resynth:deep_l(orig) | no-gain | 431.5 | 1252.0 | [metrics] area 431.5, delay 1252.0 ps, depth 33 is not better than the baseline area 423.2 |
| c08 | resynth:deep_bd(orig) | no-gain | 426.1 | 1380.4 | [metrics] area 426.1, delay 1380.4 ps, depth 33 is not better than the baseline area 423.2 |
| c09 | resynth:syn3(orig) | no-gain | 497.2 | 920.6 | [metrics] area 497.2, delay 920.6 ps, depth 17 is not better than the baseline area 423.2, |
| c10 | resynth:syn4(orig) | no-gain | 465.2 | 1078.5 | [metrics] area 465.2, delay 1078.5 ps, depth 29 is not better than the baseline area 423.2 |
| c11 | resynth:syn2_dch(orig) | no-gain | 477.7 | 1107.9 | [metrics] area 477.7, delay 1107.9 ps, depth 21 is not better than the baseline area 423.2 |
| c12 **(final)** | resynth:dc2x3(orig) | verified | 421.3 | 1138.9 |  |

## Agent graph trace

setup(16.51s) -> arithmetic(0.07s) -> evaluate_arithmetic(0.0s) -> generate(13.94s) -> evaluate(5.25s) -> repair(6.3s) -> evaluate(3.84s) -> refine(10.03s) -> evaluate_refine(4.85s) -> resynth(36.07s) -> evaluate_resynth(43.99s) -> finalize(0.0s)
