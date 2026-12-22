# DeepSeek 实验明细

已收到 148/148 份响应，共 536,819 tokens。缺失项不计零。原始降幅与入选收益均为百分数，负数代表退步。未验证通过的候选即使有综合指标也不计收益。

wh 为原五分支首轮，编号 0 至 4 对应 A 至 E。auto 为同提示独立采样，loop 为使用 auto0 后的反馈轮次。none 不加经验，manual 手选已有经验，new 加入冻结的新经验，plan 为逐题详细方案。每题的 Skill 比较仅取编号 0 和 1。

| 条件 | 完成 / 计划 | 输入 tokens | 输出 tokens | 有收益候选 |
|---|---:|---:|---:|---:|
| auto | 35 / 35 | 65995 | 92976 | 1 |
| loop | 28 / 28 | 94238 | 31950 | 2 |
| manual | 14 / 14 | 26330 | 32962 | 0 |
| new | 14 / 14 | 26692 | 34707 | 0 |
| none | 14 / 14 | 17876 | 16387 | 1 |
| plan | 8 / 8 | 13460 | 2710 | 7 |
| wh | 35 / 35 | 58736 | 21800 | 0 |

## 全部已完成响应

| 题目 | 条件 | 面积降幅 | 延时降幅 | 入选收益 | 状态 | tokens |
|---|---|---:|---:|---:|---|---:|
| binconvert | auto0 | — | — | 0.00 | invalid | 2756 |
| binconvert | auto1 | — | — | 0.00 | invalid | 6417 |
| binconvert | auto2 | — | — | 0.00 | invalid | 6417 |
| binconvert | auto3 | — | — | 0.00 | invalid | 6417 |
| binconvert | auto4 | — | — | 0.00 | invalid | 6417 |
| binconvert | loop1 | — | — | 0.00 | invalid | 3254 |
| binconvert | loop2 | — | — | 0.00 | invalid | 3313 |
| binconvert | loop3 | — | — | 0.00 | invalid | 3313 |
| binconvert | loop4 | — | — | 0.00 | invalid | 3313 |
| binconvert | manual0 | 1.93 | -24.84 | 0.00 | no_gain | 6416 |
| binconvert | manual1 | 31.47 | 18.81 | 0.00 | long_mismatch | 3113 |
| binconvert | new0 | 3.95 | -20.54 | 0.00 | no_gain | 5264 |
| binconvert | new1 | — | — | 0.00 | invalid | 6442 |
| binconvert | none0 | — | — | 0.00 | invalid | 4241 |
| binconvert | none1 | — | — | 0.00 | invalid | 5858 |
| binconvert | wh0 | — | — | 0.00 | invalid | 3254 |
| binconvert | wh1 | — | — | 0.00 | invalid | 2660 |
| binconvert | wh2 | 3.33 | -88.38 | 0.00 | no_gain | 1954 |
| binconvert | wh3 | — | — | 0.00 | invalid | 3576 |
| binconvert | wh4 | — | — | 0.00 | invalid | 2277 |
| debouncebus | auto0 | -4.35 | -1.97 | 0.00 | area | 3540 |
| debouncebus | auto1 | — | — | 0.00 | invalid | 5769 |
| debouncebus | auto2 | -4.35 | -1.97 | 0.00 | area | 5606 |
| debouncebus | auto3 | -7.21 | 12.32 | 0.00 | area | 4771 |
| debouncebus | auto4 | — | — | 0.00 | invalid | 5861 |
| debouncebus | loop1 | — | — | 0.00 | invalid | 4759 |
| debouncebus | loop2 | — | — | 0.00 | invalid | 7124 |
| debouncebus | loop3 | -6.47 | -3.56 | 0.00 | area | 6253 |
| debouncebus | loop4 | -6.47 | -3.56 | 0.00 | area | 2381 |
| debouncebus | manual0 | -6.47 | -3.56 | 0.00 | area | 3626 |
| debouncebus | manual1 | -4.67 | -33.35 | 0.00 | area | 4312 |
| debouncebus | new0 | -6.47 | -3.56 | 0.00 | area | 3484 |
| debouncebus | new1 | -4.35 | -1.97 | 0.00 | area | 5875 |
| debouncebus | none0 | -6.36 | -13.26 | 0.00 | area | 2535 |
| debouncebus | none1 | — | — | 0.00 | invalid | 2944 |
| debouncebus | wh0 | — | — | 0.00 | invalid | 2343 |
| debouncebus | wh1 | -6.47 | -3.56 | 0.00 | area | 1042 |
| debouncebus | wh2 | -4.98 | 22.79 | 0.00 | area | 1136 |
| debouncebus | wh3 | -3.61 | -6.54 | 0.00 | area | 2467 |
| debouncebus | wh4 | -3.61 | -6.54 | 0.00 | area | 1205 |
| patternwatch | auto0 | 1.09 | 1.48 | 1.24 | induction | 6289 |
| patternwatch | auto1 | 2.82 | -21.31 | 0.00 | no_gain | 4620 |
| patternwatch | auto2 | 4.36 | -24.69 | 0.00 | no_gain | 6289 |
| patternwatch | auto3 | -4.09 | -19.42 | 0.00 | area | 6289 |
| patternwatch | auto4 | — | — | 0.00 | invalid | 6289 |
| patternwatch | loop1 | — | — | 0.00 | invalid | 10454 |
| patternwatch | loop2 | -5.45 | -21.30 | 0.00 | area | 7080 |
| patternwatch | loop3 | -5.45 | -21.30 | 0.00 | area | 3627 |
| patternwatch | loop4 | -5.45 | -21.30 | 0.00 | area | 3631 |
| patternwatch | manual0 | -2.45 | -17.34 | 0.00 | area | 5019 |
| patternwatch | manual1 | -9.27 | -22.90 | 0.00 | area | 3761 |
| patternwatch | new0 | -3.09 | -12.60 | 0.00 | area | 6303 |
| patternwatch | new1 | -3.73 | -43.18 | 0.00 | area | 6303 |
| patternwatch | none0 | 0.27 | -50.08 | 0.00 | no_gain | 2157 |
| patternwatch | none1 | -5.27 | -24.52 | 0.00 | area | 2151 |
| patternwatch | wh0 | — | — | 0.00 | invalid | 3460 |
| patternwatch | wh1 | -3.73 | -26.87 | 0.00 | area | 2224 |
| patternwatch | wh2 | -9.27 | -36.76 | 0.00 | area | 1975 |
| patternwatch | wh3 | -9.27 | -36.76 | 0.00 | area | 3568 |
| patternwatch | wh4 | -3.73 | -26.87 | 0.00 | area | 2414 |
| peakage | auto0 | -4.06 | -7.60 | 0.00 | area | 2360 |
| peakage | auto1 | -5.42 | -7.60 | 0.00 | area | 3553 |
| peakage | auto2 | -2.48 | -16.07 | 0.00 | area | 2572 |
| peakage | auto3 | -4.06 | -7.60 | 0.00 | area | 2615 |
| peakage | auto4 | -0.45 | -4.52 | 0.00 | area | 1878 |
| peakage | loop1 | -1.02 | 4.61 | 0.00 | area | 3235 |
| peakage | loop2 | -1.24 | 4.61 | 0.00 | area | 3218 |
| peakage | loop3 | 1.02 | -6.64 | 0.00 | no_gain | 3511 |
| peakage | loop4 | -0.56 | -25.52 | 0.00 | area | 3662 |
| peakage | manual0 | 4.51 | -41.82 | 0.00 | no_gain | 3420 |
| peakage | manual1 | -6.55 | -3.70 | 0.00 | area | 2545 |
| peakage | new0 | 3.84 | -38.63 | 0.00 | no_gain | 3180 |
| peakage | new1 | 4.51 | -41.82 | 0.00 | no_gain | 3033 |
| peakage | none0 | 6.66 | -23.66 | 0.00 | no_gain | 2965 |
| peakage | none1 | -4.06 | -7.60 | 0.00 | area | 1199 |
| peakage | plan0 | 9.26 | -2.08 | 5.01 | pass_12 | 1712 |
| peakage | plan1 | 9.26 | -2.08 | 5.01 | pass_12 | 1712 |
| peakage | wh0 | 4.40 | -75.31 | 0.00 | no_gain | 2133 |
| peakage | wh1 | 2.82 | -30.19 | 0.00 | no_gain | 2324 |
| peakage | wh2 | — | — | 0.00 | invalid | 2443 |
| peakage | wh3 | — | — | 0.00 | invalid | 2250 |
| peakage | wh4 | -3.95 | -14.89 | 0.00 | area | 2194 |
| prioritylog | auto0 | — | — | 0.00 | invalid | 3426 |
| prioritylog | auto1 | — | — | 0.00 | invalid | 3442 |
| prioritylog | auto2 | — | — | 0.00 | invalid | 3520 |
| prioritylog | auto3 | — | — | 0.00 | invalid | 3175 |
| prioritylog | auto4 | — | — | 0.00 | invalid | 3546 |
| prioritylog | loop1 | — | — | 0.00 | invalid | 4910 |
| prioritylog | loop2 | — | — | 0.00 | invalid | 4919 |
| prioritylog | loop3 | — | — | 0.00 | invalid | 4919 |
| prioritylog | loop4 | — | — | 0.00 | invalid | 4919 |
| prioritylog | manual0 | — | — | 0.00 | invalid | 3716 |
| prioritylog | manual1 | — | — | 0.00 | invalid | 2936 |
| prioritylog | new0 | — | — | 0.00 | invalid | 2886 |
| prioritylog | new1 | — | — | 0.00 | invalid | 2962 |
| prioritylog | none0 | — | — | 0.00 | invalid | 2032 |
| prioritylog | none1 | — | — | 0.00 | invalid | 2053 |
| prioritylog | plan0 | 10.33 | -12.59 | 1.74 | pass_12 | 2449 |
| prioritylog | plan1 | 10.33 | -12.59 | 1.74 | pass_12 | 2443 |
| prioritylog | wh0 | — | — | 0.00 | invalid | 3132 |
| prioritylog | wh1 | — | — | 0.00 | invalid | 2890 |
| prioritylog | wh2 | — | — | 0.00 | invalid | 3056 |
| prioritylog | wh3 | — | — | 0.00 | invalid | 3347 |
| prioritylog | wh4 | — | — | 0.00 | invalid | 3159 |
| serialadd | auto0 | -2.14 | -18.50 | 0.00 | area | 1953 |
| serialadd | auto1 | — | — | 0.00 | invalid | 5751 |
| serialadd | auto2 | — | — | 0.00 | unchanged | 2128 |
| serialadd | auto3 | -9.36 | -56.43 | 0.00 | area | 5751 |
| serialadd | auto4 | — | — | 0.00 | unchanged | 2128 |
| serialadd | loop1 | -0.71 | -11.03 | 0.00 | area | 2431 |
| serialadd | loop2 | -2.14 | -18.50 | 0.00 | area | 2431 |
| serialadd | loop3 | -0.71 | -11.03 | 0.00 | area | 2431 |
| serialadd | loop4 | -2.14 | -18.50 | 0.00 | area | 2431 |
| serialadd | manual0 | — | — | 0.00 | invalid | 5750 |
| serialadd | manual1 | — | — | 0.00 | invalid | 5750 |
| serialadd | new0 | — | — | 0.00 | invalid | 2125 |
| serialadd | new1 | -2.14 | -18.50 | 0.00 | area | 1978 |
| serialadd | none0 | — | — | 0.00 | invalid | 1304 |
| serialadd | none1 | -4.78 | -20.53 | 0.00 | area | 1479 |
| serialadd | plan0 | 19.53 | -12.57 | 7.50 | pass_12 | 1941 |
| serialadd | plan1 | 19.53 | -12.57 | 7.50 | pass_12 | 1941 |
| serialadd | wh0 | 3.97 | -29.48 | 0.00 | no_gain | 2524 |
| serialadd | wh1 | 0.00 | 0.00 | 0.00 | no_gain | 1175 |
| serialadd | wh2 | — | — | 0.00 | unchanged | 1280 |
| serialadd | wh3 | -8.44 | -64.47 | 0.00 | area | 2857 |
| serialadd | wh4 | 0.00 | 0.00 | 0.00 | no_gain | 1317 |
| stepclock | auto0 | 3.22 | -39.42 | 0.00 | no_gain | 5757 |
| stepclock | auto1 | — | — | 0.00 | invalid | 5757 |
| stepclock | auto2 | 7.00 | -42.46 | 0.00 | no_gain | 4398 |
| stepclock | auto3 | — | — | 0.00 | invalid | 5757 |
| stepclock | auto4 | 0.00 | -25.66 | 0.00 | no_gain | 5757 |
| stepclock | loop1 | 5.35 | 3.48 | 4.64 | pass_12 | 6713 |
| stepclock | loop2 | 4.40 | 0.87 | 3.08 | pass_12 | 3559 |
| stepclock | loop3 | -5.11 | -14.98 | 0.00 | area | 6769 |
| stepclock | loop4 | 0.31 | -10.35 | 0.00 | no_gain | 7628 |
| stepclock | manual0 | 3.22 | -39.42 | 0.00 | no_gain | 4547 |
| stepclock | manual1 | 4.25 | -15.84 | 0.00 | no_gain | 4381 |
| stepclock | new0 | — | — | 0.00 | invalid | 5782 |
| stepclock | new1 | 7.63 | -77.19 | 0.00 | no_gain | 5782 |
| stepclock | none0 | 9.75 | 1.73 | 6.74 | pass_12 | 2024 |
| stepclock | none1 | 2.20 | -11.29 | 0.00 | no_gain | 1321 |
| stepclock | plan0 | 38.13 | 14.23 | 0.00 | counterexample | 1983 |
| stepclock | plan1 | 11.16 | -11.15 | 2.80 | pass_12 | 1989 |
| stepclock | wh0 | — | — | 0.00 | invalid | 2332 |
| stepclock | wh1 | 0.00 | 0.00 | 0.00 | no_gain | 1249 |
| stepclock | wh2 | -1.49 | -68.55 | 0.00 | area | 1311 |
| stepclock | wh3 | — | — | 0.00 | invalid | 2612 |
| stepclock | wh4 | 1.73 | -13.69 | 0.00 | no_gain | 1396 |

invalid 包括接口、编译或初步等价检查失败。area 表示面积增加，no_gain 表示面积未增但收益不为正。counterexample 表示形式验证反例，pass_12 表示通过 12 步检查。

## 历史 32 题自动复核

不调用 API。每格依次为面积降幅、延时降幅、收益和选中分支。original 表示回退。

| 模拟题 | V0 | V2 |
|---|---|---|
| bitdeposit | 4.44 / 0.34 / 2.90 / E_review | 0.00 / 0.00 / 0.00 / original |
| buslock | 7.96 / 2.95 / 6.09 / C_sta | 0.00 / 0.00 / 0.00 / original |
| debouncebus | 0.00 / 0.00 / 0.00 / original | 0.00 / 0.00 / 0.00 / original |
| digitmeter | 0.69 / 7.85 / 3.38 / A_safe | 0.69 / 7.85 / 3.38 / A_safe |
| peakage | 0.00 / 0.00 / 0.00 / original | 0.00 / 0.00 / 0.00 / original |
| serialadd | 0.00 / 0.00 / 0.00 / original | 0.00 / 0.00 / 0.00 / original |
| stepclock | 0.00 / 0.00 / 0.00 / original | 0.00 / 0.00 / 0.00 / original |
| tapdelay | 0.10 / 0.94 / 0.41 / A_safe | 0.10 / 0.94 / 0.41 / A_safe |
| boxcar | 19.78 / 54.00 / 32.62 / A_safe | 17.33 / 29.44 / 21.87 / A_safe |
| fieldmerge | 0.00 / 0.00 / 0.00 / original | 0.00 / 0.00 / 0.00 / original |
| macdigits | 42.94 / -14.54 / 21.39 / E_review | 42.94 / -14.54 / 21.39 / A_safe |
| patternwatch | 0.00 / 0.00 / 0.00 / original | 0.00 / 0.00 / 0.00 / original |
| prioritylog | 0.00 / 0.00 / 0.00 / original | 0.00 / 0.00 / 0.00 / original |
| pwmbank | 0.00 / 0.00 / 0.00 / original | 0.00 / 0.00 / 0.00 / original |
| sortpipe | 0.00 / 0.00 / 0.00 / original | 5.08 / 21.27 / 11.15 / iter2_r0 |
| streamfifo | 0.00 / 0.00 / 0.00 / original | 2.18 / 56.44 / 22.52 / A_safe |
| creditpool | 1.07 / 18.09 / 7.46 / E_review | 0.41 / 2.85 / 1.32 / A_safe |
| crossbar | 5.67 / -0.30 / 3.43 / B_area | 4.26 / -1.17 / 2.22 / B_area |
| rankpick | 0.00 / 0.00 / 0.00 / original | 3.98 / 49.47 / 21.04 / iter2_r0 |
| samplehold | 2.40 / 6.70 / 4.01 / C_sta | 2.02 / 7.50 / 4.07 / E_review |
| shadowmap | 0.00 / 0.00 / 0.00 / original | 0.00 / 0.00 / 0.00 / original |
| sumtree | 0.00 / 0.00 / 0.00 / original | 0.00 / 0.00 / 0.00 / original |
| timeslice | 0.00 / 0.00 / 0.00 / original | 0.74 / 7.93 / 3.43 / A_safe |
| watchbank | 0.04 / 11.26 / 4.25 / A_safe | 0.00 / 0.00 / 0.00 / original |
| binconvert | 0.00 / 0.00 / 0.00 / original | 0.00 / 0.00 / 0.00 / original |
| dotpacket | 49.44 / -12.65 / 26.16 / D_structure | 32.30 / 6.07 / 22.46 / A_safe |
| extrema | 7.40 / 65.76 / 29.28 / D_structure | 20.77 / 70.01 / 39.23 / D_structure |
| histogram | 0.41 / 7.81 / 3.19 / E_review | 0.41 / 7.81 / 3.19 / C_sta |
| matchtable | 4.75 / 11.67 / 7.34 / C_sta | 0.00 / 0.00 / 0.00 / original |
| regalu | 1.91 / 0.10 / 1.23 / iter2_r0 | 0.00 / 0.00 / 0.00 / original |
| sequencer | 41.62 / -37.61 / 11.91 / iter2_r0 | 0.00 / 0.00 / 0.00 / original |
| ticketqueue | 2.76 / 56.43 / 22.88 / A_safe | 1.06 / 44.52 / 17.36 / D_structure |
