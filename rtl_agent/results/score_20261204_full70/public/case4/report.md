# RTL optimization report: `div_16bit`

- generated: 2026-12-04 04:20:23
- input: `/f/Projects/EDA_work/rtl_agent/cases/public/case4/rtl.v`
- design: top=div_16bit, combinational, 4 ports, ~0 FF bits
- result: **NO-GAIN**
- acceptance policy: formal `--accept bounded`, relaxed fallback on

## Metrics (Yosys + ABC, Nangate45; complete area incl. registers, longest-path delay)

| metric | baseline | optimized | change |
|---|---:|---:|---:|
| total area (um^2) | 755.972 | 755.972 | +0.0% |
| of which flip-flops | 0.000 | 0.000 | n/a |
| longest-path delay (ps) | 3097.18 | 3097.18 | +0.0% |
| cells on that path | 63 | 63 | +0.0% |
| synth flow: total area (um^2) | 771.134 | 771.134 | +0.0% |
| synth flow: of which flip-flops | 0.000 | 0.000 | n/a |
| synth flow: longest-path delay (ps) | 3219.00 | 3219.00 | +0.0% |
| synth flow: cells on that path | 57 | 57 | +0.0% |
| run_demo.sh area / ltp (no FFs, legacy) | 755.972 / 63 | 755.972 / 63 | |

Flow: read_verilog -sv; flatten; `proc; opt; memory; opt; techmap; opt` (run_demo.sh front end) or `synth -flatten`; dfflibmap -liberty; abc -liberty (default script + `stime -p`); stat -liberty. Delay = longest combinational path between ports/flip-flops reported by ABC `stime`; cells = cells on the longest such path (Yosys `sta` unit-delay model). A result counts if it gains under the run_demo front end; this one does not gain under `synth -flatten`.

## Outcome

No verified candidate improved the design; the original RTL is emitted unchanged.

## Cost

- LLM calls: 5, tokens: 21249 (prompt 14284, completion 6965, of which reasoning 0)
- wall time: 235.2s (LLM 48.6s)
- stop reason: no further gain

## Iterations

| id | origin | status | area | delay (ps) | note |
|---|---|---|---:|---:|---|
| c01 | init:conservative | no-gain | 763.7 | 3225.4 | [metrics] area 763.7, delay 3225.4 ps, depth 60 is not better than the baseline area 756.0 |
| c02 | init:datapath | no-gain | 756.8 | 5433.8 | [metrics] area 756.8, delay 5433.8 ps, depth 111 is not better than the baseline area 756. |
| c03 | init:logic | no-gain | 756.0 | 3097.2 | [metrics] area 756.0, delay 3097.2 ps, depth 63 is not better than the baseline area 756.0 |
| c04 | resynth:deep(orig) | fail-sim | 716.3 | 3427.1 | [waveform-events] Output `result` has the same settled values but the original also produc |
| c05 | resynth:deep_s7(orig) | duplicate | 716.3 | 3427.1 | same area/delay/cell mix as a candidate already verified |
| c06 | resynth:deep_l(orig) | fail-sim | 733.6 | 3511.3 | [waveform-events] Output `result` has the same settled values but the original also produc |
| c07 | resynth:deep_bd(orig) | fail-sim | 647.4 | 4090.9 | [waveform-events] Output `result` has the same settled values but the original also produc |
| c08 | resynth:syn3(orig) | fail-sim | 693.5 | 3005.2 | [waveform-events] Output `result` has the same settled values but the original also produc |
| c09 | resynth:syn4(orig) | fail-sim | 735.5 | 2946.2 | [waveform-events] Output `result` has the same settled values but the original also produc |
| c10 | resynth:syn2_dch(orig) | fail-sim | 743.5 | 3012.1 | [waveform-events] Output `result` has the same settled values but the original also produc |
| c11 | resynth:dc2x3(orig) | no-gain | 775.9 | 3109.1 | [metrics] area 775.9, delay 3109.1 ps, depth 55 is not better than the baseline area 756.0 |
| c12 | rescue:minimal | no-gain | 756.8 | 5433.8 | [metrics] area 756.8, delay 5433.8 ps, depth 111 is not better than the baseline area 756. |
| c13 | init:pipeline | fail-sim | 699.8 | 4557.5 | [simulation mismatch at (t=12000ps, random)] output `odd`: expected 127(0x7f), got 0. |

## Agent graph trace

setup(18.69s) -> arithmetic(0.0s) -> evaluate_arithmetic(0.0s) -> generate(11.24s) -> evaluate(12.44s) -> refine(12.92s) -> evaluate_refine(2.58s) -> resynth(34.05s) -> evaluate_resynth(106.72s) -> rescue(7.57s) -> evaluate(12.41s) -> refine(13.28s) -> evaluate_refine(3.07s) -> finalize(0.0s)
