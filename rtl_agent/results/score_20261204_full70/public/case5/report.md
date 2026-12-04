# RTL optimization report: `verified_accu`

- generated: 2026-12-04 04:05:59
- input: `/f/Projects/EDA_work/rtl_agent/cases/public/case5/rtl.v`
- design: top=verified_accu, sequential, 6 ports, ~13 FF bits; clocks: clk(posedge); async resets: rst_n(active-low)
- result: **NO-GAIN**
- acceptance policy: formal `--accept bounded`, relaxed fallback on

## Metrics (Yosys + ABC, Nangate45; complete area incl. registers, longest-path delay)

| metric | baseline | optimized | change |
|---|---:|---:|---:|
| total area (um^2) | 149.226 | 149.226 | +0.0% |
| of which flip-flops | 69.160 | 69.160 | +0.0% |
| longest-path delay (ps) | 367.06 | 367.06 | +0.0% |
| cells on that path | 10 | 10 | +0.0% |
| synth flow: total area (um^2) | 157.472 | 157.472 | +0.0% |
| synth flow: of which flip-flops | 69.160 | 69.160 | +0.0% |
| synth flow: longest-path delay (ps) | 369.34 | 369.34 | +0.0% |
| synth flow: cells on that path | 10 | 10 | +0.0% |
| run_demo.sh area / ltp (no FFs, legacy) | 77.406 / 55 | 77.406 / 55 | |

Flow: read_verilog -sv; flatten; `proc; opt; memory; opt; techmap; opt` (run_demo.sh front end) or `synth -flatten`; dfflibmap -liberty; abc -liberty (default script + `stime -p`); stat -liberty. Delay = longest combinational path between ports/flip-flops reported by ABC `stime`; cells = cells on the longest such path (Yosys `sta` unit-delay model). A result counts if it gains under the run_demo front end; this one does not gain under `synth -flatten`.

## Outcome

No verified candidate improved the design; the original RTL is emitted unchanged.

## Cost

- LLM calls: 7, tokens: 19077 (prompt 13930, completion 5147, of which reasoning 0)
- wall time: 90.8s (LLM 63.5s)
- stop reason: no further gain

## Iterations

| id | origin | status | area | delay (ps) | note |
|---|---|---|---:|---:|---|
| c01 | init:conservative | no-gain | 149.2 | 367.1 | [metrics] area 149.2, delay 367.1 ps, depth 10 is not better than the baseline area 149.2, |
| c02 | init:sequential | no-gain | 149.2 | 367.1 | [metrics] area 149.2, delay 367.1 ps, depth 10 is not better than the baseline area 149.2, |
| c03 | init:storage | no-gain | 149.2 | 367.1 | [metrics] area 149.2, delay 367.1 ps, depth 10 is not better than the baseline area 149.2, |
| c04 | init:datapath | no-gain | 149.2 | 367.1 | [metrics] area 149.2, delay 367.1 ps, depth 10 is not better than the baseline area 149.2, |
| c05 | resynth:deep(orig) | no-gain | 152.2 | 482.9 | [metrics] area 152.2, delay 482.9 ps, depth 12 is not better than the baseline area 149.2, |
| c06 | resynth:deep_s7(orig) | no-gain | 151.9 | 546.2 | [metrics] area 151.9, delay 546.2 ps, depth 12 is not better than the baseline area 149.2, |
| c07 | resynth:deep_l(orig) | no-gain | 151.1 | 522.4 | [metrics] area 151.1, delay 522.4 ps, depth 12 is not better than the baseline area 149.2, |
| c08 | resynth:deep_bd(orig) | no-gain | 154.3 | 521.6 | [metrics] area 154.3, delay 521.6 ps, depth 13 is not better than the baseline area 149.2, |
| c09 | resynth:syn3(orig) | no-gain | 163.1 | 497.6 | [metrics] area 163.1, delay 497.6 ps, depth 10 is not better than the baseline area 149.2, |
| c10 | resynth:syn4(orig) | no-gain | 167.3 | 418.6 | [metrics] area 167.3, delay 418.6 ps, depth 10 is not better than the baseline area 149.2, |
| c11 | resynth:syn2_dch(orig) | no-gain | 157.7 | 522.9 | [metrics] area 157.7, delay 522.9 ps, depth 11 is not better than the baseline area 149.2, |
| c12 | resynth:dc2x3(orig) | no-gain | 155.6 | 438.5 | [metrics] area 155.6, delay 438.5 ps, depth 10 is not better than the baseline area 149.2, |
| c13 | rescue:pipeline | no-gain | 151.1 | 365.1 | [metrics] area 151.1, delay 365.1 ps, depth 10 is not better than the baseline area 149.2, |
| c14 | rescue:logic | no-gain | 152.7 | 456.2 | [metrics] area 152.7, delay 456.2 ps, depth 11 is not better than the baseline area 149.2, |
| c15 | init:minimal | no-gain | 149.2 | 367.1 | [metrics] area 149.2, delay 367.1 ps, depth 10 is not better than the baseline area 149.2, |

## Agent graph trace

setup(18.99s) -> arithmetic(0.0s) -> evaluate_arithmetic(0.0s) -> generate(13.06s) -> evaluate(5.61s) -> refine(9.37s) -> evaluate_refine(2.85s) -> resynth(11.26s) -> evaluate_resynth(8.66s) -> rescue(8.98s) -> evaluate(1.17s) -> refine(8.39s) -> evaluate_refine(1.88s) -> finalize(0.0s)
