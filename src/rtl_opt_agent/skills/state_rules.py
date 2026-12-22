"""V5. One extra instruction for the sequential structure branch only."""

HEADER = "逐拍检查结构改写（只输出完整 RTL）。"
COMMON = (
    "保留原控制优先级和每个输出的更新条件，区分保持、清零与脉冲。"
    "非阻塞赋值读取旧值，同拍多写以最后一次生效为准。先确认状态如何对应，再改数据通路。"
)
RULES = (
    (
        "memory",
        {"HAS_STORAGE_ARRAY", "DECODED_STORAGE"},
        (
            "列出每个槽的读、写、失效条件。同拍读写要区分旧值与旁路，重复命中按原遍历顺序处理。"
            "仅当所有读取都被已复位的有效性状态屏蔽时，才可去掉内部数据复位。"
        ),
    ),
    (
        "scan",
        {"PRIORITY_SELECT", "BIT_PRIORITY", "LONG_PRIORITY"},
        (
            "变起点扫描优先使用掩码和两路固定优先编码。独热转索引时，索引第 k 位只对编号第 k 位为 1 的槽做或归约，"
            "也可用常量循环逐槽赋索引。逐一代入每个单独命中，核对下一拍起点、空集、停顿和末位回绕。"
        ),
    ),
    (
        "shift",
        {"VARIABLE_SHIFT", "TWO_WAY_SHIFT", "SLICE_TABLE"},
        (
            "若移位量随占用量变化，保留最大可达容量和数据顺序，推导同时进出时的偏移量。"
            "优先复用同一变移位再做常量移位，先扩足中间位宽。可由复位和全部增量证明恒零的低位才可删。"
        ),
    ),
    (
        "product",
        {"PRODUCTS", "SERIAL_PRODUCT_CANDIDATE"},
        (
            "先列出每个乘积的输入采样拍和使用拍。合并乘法时显式扩位，在原拍完成截位和舍入。"
            "仅当下游在无效拍不可见且不会反馈时，才可让中间寄存器每拍更新。"
        ),
    ),
    (
        "count",
        {"HAS_INCREMENT", "SUM_COMPARE", "COUNTED_SUM"},
        (
            "从复位值、最大可达值及饱和条件推导计数位宽，比较前的加一须能表示边界。"
            "区分实时门限和锁存配置。若改用剩余量表示，逐个验证重启、暂停和边界拍能否恢复原状态。"
        ),
    ),
    (
        "arithmetic",
        {"HAS_ARITH", "MULTI_ADD_SUB", "CLOCKED_ADD_SUB"},
        (
            "并行计算下一状态与输出，逐项核实谁取旧状态、谁取新结果。"
            "共享算术前要对齐截断点、符号扩展及进位宽度，保留同拍冲突和不更新的分支。"
        ),
    ),
)


def select(tag, circuit_type, flags):
    if tag != "D_structure" or circuit_type != "sequential":
        return "", ""
    for label, triggers, tip in RULES:
        if not triggers.isdisjoint(flags):
            return label, HEADER + COMMON + tip
    return "state", HEADER + COMMON
