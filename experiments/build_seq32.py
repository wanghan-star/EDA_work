"""Representative sequential benchmarks. Expand hardware lanes, no blank line padding."""

from seq32 import DEST, SHAPES


def lanes(n, template, start=0):
    return "\n".join(
        template.format(i=i, p=i - 1, j=i + 1, b=i * 8, k=i * 4, z=i * 6, h=1 << i)
        for i in range(start, start + n)
    )


def emit(name, desc, ports, decl, reset, body):
    pins = ["input clk", "input rst"] + ports.split(",")
    assert len(pins) == SHAPES[group][1], (name, len(pins))
    text = (
        "module "
        + name
        + "(\n    "
        + ",\n    ".join(pins)
        + "\n);\n"
        + decl
        + "\nalways @(posedge clk) begin\n    if (rst) begin\n"
    )
    text += "\n".join("        " + s.strip() for s in reset.strip().splitlines())
    text += (
        "\n    end else begin\n"
        + "\n".join("        " + s.rstrip() for s in body.strip().splitlines())
        + "\n    end\nend\nendmodule"
    )
    lines = [line.rstrip() for line in text.splitlines() if line.strip()]
    target = SHAPES[group][0]
    while len(lines) > target:
        opts = [
            (len(line) + len(lines[i + 1]), i)
            for i, line in enumerate(lines[:-1])
            if line.strip().endswith(";")
            and lines[i + 1].strip().endswith(";")
            and len(line) - len(line.lstrip())
            == len(lines[i + 1]) - len(lines[i + 1].lstrip())
        ]
        if not opts:
            break
        length, i = min(opts)
        if length > 122:
            break
        lines[i : i + 2] = [lines[i] + " " + lines[i + 1].strip()]
    while len(lines) < target:
        opts = [
            (len(line), i, sep)
            for i, line in enumerate(lines)
            for sep in (" <= ", " = ", " begin")
            if sep in line
            and line.endswith((";", " begin"))
            and (
                sep != " begin" or (line.endswith(" begin") and line.strip() != "begin")
            )
        ]
        if not opts:
            break
        _, i, sep = max(opts)
        line = lines[i]
        a, b = line.rsplit(sep, 1)
        indent = line[: len(line) - len(line.lstrip())]
        if sep == " begin":
            lines[i : i + 1] = [a, indent + "begin"]
        elif a.strip() and b.strip():
            lines[i : i + 1] = [a + sep.rstrip(), indent + "    " + b]
        else:
            break
    if len(lines) != target:
        raise ValueError((name, len(lines), target))
    folder = DEST / "inputs" / group / name
    folder.mkdir(exist_ok=True, parents=True)
    code = "\n".join(lines) + "\n"
    p = folder / "rtl.v"
    if (
        p.exists()
        and (DEST / (group + ".json")).exists()
        and p.read_text(encoding="utf8") != code
    ):
        raise RuntimeError("Sealed input")
    p.write_text(code, encoding="utf8")
    (folder / "description.txt").write_text(desc, encoding="utf8")


def small():
    emit(
        "tapdelay",
        "可选延迟线，读旧样本，支持移入和读出同拍",
        "input push,input read_en,input [7:0] data_in,input [3:0] tap,output reg [7:0] q",
        lanes(16, "reg [7:0] d{i};"),
        lanes(16, "d{i} <= 0;") + "\nq <= 0;",
        "if (push) begin\n    d0 <= data_in;\n"
        + lanes(15, "    d{i} <= d{p};", 1)
        + """
end
if (read_en) begin
    case (tap)
"""
        + lanes(16, "        4'd{i}: q <= d{i};")
        + """
    endcase
end""",
    )
    emit(
        "stepclock",
        "可编程节拍，配置锁存、分频、暂停和单拍到期",
        "input load,input run,input [11:0] period,input [2:0] prescale,output reg pulse",
        """reg [11:0] reload_value;
reg [11:0] elapsed;
reg [2:0] mode;
reg [7:0] divider;
reg fire;
always @* begin
    case (mode)
"""
        + lanes(8, "        3'd{i}: fire = (divider == 8'd{h} - 1);")
        + """
        default: fire = 0;
    endcase
end""",
        "elapsed <= 0;\nmode <= 0;\nreload_value <= 0;\ndivider <= 0;\npulse <= 0;",
        """pulse <= 0;
if (load) begin
    reload_value <= period;
    mode <= prescale;
    divider <= 0;
    elapsed <= 0;
end else if (run) begin
    if (fire) begin
        divider <= 0;
        if (elapsed >= reload_value) begin
            pulse <= 1;
            elapsed <= 0;
        end else begin
            elapsed <= elapsed + 1;
        end
    end else begin
        divider <= divider + 1;
    end
end""",
    )
    emit(
        "bitdeposit",
        "按装载掩码逐位写入，最低空位优先，允许暂停",
        "input load,input [11:0] mask,input shift,input din,output reg [11:0] result",
        "reg [11:0] remaining;",
        "remaining <= 0;\nresult <= 0;",
        """if (load) begin
    remaining <= mask;
    result <= 0;
end else if (shift) begin
"""
        + lanes(
            12,
            "    {cond} (remaining[{i}]) begin\n        remaining[{i}] <= 0;\n        result[{i}] <= din;\n    end".replace(
                "{cond}", "else if"
            ),
        ).replace("else if", "if", 1)
        + "\nend",
    )
    emit(
        "peakage",
        "分段峰值与到达位置，平局保留第一次命中",
        "input sample,input restart,input [7:0] value,output reg [7:0] peak,output reg [7:0] location",
        """reg [7:0] position;
reg seen;
reg greater;
wire [7:0] different = value ^ peak;
always @* begin
    greater = 0;
"""
        + lanes(
            8, "    if (different[{i}]) begin\n        greater = value[{i}];\n    end"
        )
        + "\nend",
        "seen <= 0;\nposition <= 0;\npeak <= 0;\nlocation <= 0;",
        """if (restart) begin
    position <= sample;
    seen <= sample;
    peak <= sample ? value : 0;
    location <= 0;
end else if (sample) begin
    seen <= 1;
    if (!seen || greater) begin
        peak <= value;
        location <= position;
    end
    if (position != 255) begin
        position <= position + 1;
    end
end""",
    )
    emit(
        "debouncebus",
        "八路独立三次采样去抖，锁存变化脉冲",
        "input enable,input clear,input [7:0] pins,output reg [7:0] stable,output reg [7:0] changed",
        "reg [7:0] prev_a;\nreg [7:0] prev_b;",
        "prev_a <= 0;\nprev_b <= 0;\nstable <= 0;\nchanged <= 0;",
        """changed <= 0;
if (clear) begin
    prev_a <= 0;
    prev_b <= 0;
    stable <= 0;
end else if (enable) begin
    prev_a <= pins;
    prev_b <= prev_a;
"""
        + lanes(
            8,
            """    if (prev_a[{i}] == pins[{i}] && prev_b[{i}] == pins[{i}]) begin
        changed[{i}] <= stable[{i}] != pins[{i}];
        stable[{i}] <= pins[{i}];
    end""",
        )
        + "\nend",
    )
    emit(
        "serialadd",
        "逐位串行加法，装载优先且可暂停",
        "input load,input advance,input [7:0] a,input [7:0] b,output reg [8:0] total",
        "reg [7:0] x,y;\nreg [3:0] pos;\nreg carry;\nwire [1:0] sum = {1'b0,x[0]} + y[0] + carry;",
        "x <= 0;\ny <= 0;\npos <= 8;\ncarry <= 0;\ntotal <= 0;",
        """if (load) begin
    x <= a;
    y <= b;
    pos <= 0;
    carry <= 0;
    total <= 0;
end else if (advance && pos < 8) begin
    x <= x >> 1;
    y <= y >> 1;
    pos <= pos + 1;
    carry <= sum[1];
    case (pos)
"""
        + lanes(
            8, "        4'd{i}: begin\n            total[{i}] <= sum[0];\n        end"
        )
        + """
    endcase
    if (pos == 7) begin
        total[8] <= sum[1];
    end
end""",
    )
    emit(
        "buslock",
        "固定优先总线仲裁，持有直到释放",
        "input [11:0] request,input release_bus,input freeze,output reg [11:0] grant,output reg busy",
        "reg [11:0] next_grant;\nalways @* begin\n    next_grant = 0;\n"
        + lanes(
            12, "    if (request[{i}]) begin\n        next_grant = 12'd{h};\n    end"
        )
        + "\nend",
        "grant <= 0;\nbusy <= 0;",
        """if (!freeze) begin
    if (!busy || release_bus) begin
        grant <= next_grant;
        if (next_grant == 0) begin
            busy <= 0;
        end else begin
            busy <= 1;
        end
    end
end""",
    )
    emit(
        "digitmeter",
        "六位十进制计数器，支持并行装入与进位传播",
        "input load,input inc,input [23:0] preset,output reg [23:0] digits,output reg wrap",
        "wire [6:0] carry;\nassign carry[0] = inc;\n"
        + lanes(6, "assign carry[{j}] = carry[{i}] && digits[{k} +: 4] == 9;"),
        "digits <= 0;\nwrap <= 0;",
        """wrap <= 0;
if (load) begin
    digits <= preset;
end else begin
    wrap <= carry[6];
"""
        + lanes(
            6,
            """    if (carry[{i}]) begin
        if (digits[{k} +: 4] == 9) begin
            digits[{k} +: 4] <= 0;
        end else begin
            digits[{k} +: 4] <= digits[{k} +: 4] + 1;
        end
    end""",
        )
        + "\nend",
    )


def medium():
    emit(
        "streamfifo",
        "六槽流式队列，满时允许同时出入，清空优先",
        "input flush,input put,input take,input [15:0] data_in,output reg [15:0] data_out,output full,output empty,output reg [2:0] count",
        """reg [15:0] mem[0:5];
reg [2:0] rd,wr;
assign full = count == 6;
assign empty = count == 0;
wire pop = take && !empty;
wire push = put && (!full || pop);""",
        "count <= 0;\nrd <= 0;\nwr <= 0;\ndata_out <= 0;\n"
        + lanes(6, "mem[{i}] <= 0;"),
        """if (flush) begin
    count <= 0;
    rd <= 0;
    wr <= 0;
    data_out <= 0;
end else begin
    if (push) begin
        case (wr)
"""
        + lanes(
            6,
            "            3'd{i}: begin\n                mem[{i}] <= data_in;\n            end",
        )
        + """
        endcase
        if (wr == 5) begin
            wr <= 0;
        end else begin
            wr <= wr + 1;
        end
    end
    if (pop) begin
        case (rd)
"""
        + lanes(
            6,
            "            3'd{i}: begin\n                data_out <= mem[{i}];\n            end",
        )
        + """
        endcase
        if (rd == 5) begin
            rd <= 0;
        end else begin
            rd <= rd + 1;
        end
    end
    case ({push,pop})
        2'b10: count <= count + 1;
        2'b01: count <= count - 1;
        default: count <= count;
    endcase
end""",
    )
    emit(
        "boxcar",
        "十六点滑动和流水线，逐样本门限和输出停顿",
        "input enable,input clear,input valid,input [7:0] x,input [11:0] threshold,output reg ready,output reg high,output reg [11:0] total",
        lanes(16, "reg [7:0] tap{i};")
        + "\n"
        + lanes(8, "reg [8:0] pair{i};")
        + """
reg [11:0] limit;
reg pending;
wire [11:0] sum = pair0+pair1+pair2+pair3+pair4+pair5+pair6+pair7;""",
        "pending <= 0;\ntotal <= 0;\nhigh <= 0;\nready <= 0;\nlimit <= 0;\n"
        + lanes(16, "tap{i} <= 0;")
        + "\n"
        + lanes(8, "pair{i} <= 0;"),
        """if (clear) begin
    ready <= 0;
    pending <= 0;
    high <= 0;
    total <= 0;
"""
        + lanes(16, "    tap{i} <= 0;")
        + """
end else if (enable) begin
    ready <= pending;
    pending <= valid;
    if (pending) begin
        total <= sum;
        high <= sum >= limit;
    end
    if (valid) begin
        limit <= threshold;
        tap0 <= x;
"""
        + lanes(15, "        tap{i} <= tap{p};", 1)
        + """
        pair0 <= x + tap0;
"""
        + "\n".join(
            f"        pair{i} <= tap{2 * i - 1} + tap{2 * i};" for i in range(1, 8)
        )
        + """
    end
end""",
    )
    emit(
        "pwmbank",
        "八通道脉宽调制，影子配置仅在帧边界生效",
        "input run,input sync,input write_en,input [2:0] addr,input [7:0] duty,input [7:0] period,output reg [7:0] pwm,output reg frame",
        "reg [7:0] phase;\nreg [7:0] last;\n"
        + lanes(8, "reg [7:0] live{i};\nreg [7:0] shadow{i};"),
        "phase <= 0;\nlast <= 0;\npwm <= 0;\nframe <= 0;\n"
        + lanes(8, "live{i} <= 0;\nshadow{i} <= 0;"),
        """frame <= 0;
if (write_en) begin
    case (addr)
"""
        + lanes(8, "        3'd{i}: shadow{i} <= duty;")
        + """
    endcase
end
if (sync || (run && phase == last)) begin
    phase <= 0;
    last <= period;
    frame <= 1;
"""
        + lanes(8, "    live{i} <= shadow{i};")
        + """
end else if (run) begin
    phase <= phase + 1;
end
if (sync) begin
    pwm <= 0;
end else if (run) begin
"""
        + lanes(
            8,
            "    if (phase < live{i}) begin\n        pwm[{i}] <= 1;\n    end else begin\n        pwm[{i}] <= 0;\n    end",
        )
        + "\nend",
    )
    emit(
        "sortpipe",
        "六路奇偶比较交换流水线，停顿时冻结有效链",
        "input advance,input valid,input [35:0] data_in,input flush,output reg [5:0] low,output reg [5:0] median,output reg [5:0] high,output reg ready",
        "reg [5:0] v;\n"
        + "\n".join(f"reg [5:0] s{i}_{k};" for i in range(6) for k in range(6)),
        "v <= 0;\nready <= 0;\nlow <= 0;\nmedian <= 0;\nhigh <= 0;\n"
        + "\n".join(f"s{i}_{k} <= 0;" for i in range(6) for k in range(6)),
        """if (flush) begin
    v <= 0;
    ready <= 0;
end else if (advance) begin
    v <= {v[4:0],valid};
    ready <= v[5];
    if (v[5]) begin
        low <= s5_0;
        median <= s5_2;
        high <= s5_5;
    end
"""
        + "\n".join(sortstage(i) for i in range(6))
        + "\nend",
    )
    emit(
        "prioritylog",
        "十六路事件积压，掩码过滤，清除后接收新事件",
        "input [15:0] events,input [15:0] mask,input service,input clear,output reg [15:0] pending,output reg [3:0] id,output reg valid,output reg overflow",
        """reg [3:0] selected;
reg [15:0] one;
reg any_hit;
wire [15:0] eligible = pending & mask;
always @* begin
    any_hit = 0;
    selected = 0;
    one = 0;
"""
        + lanes(
            16,
            "    if (eligible[{i}]) begin\n        any_hit = 1;\n        selected = {i};\n        one = 16'd{h};\n    end",
        )
        + "\nend",
        "pending <= 0;\nvalid <= 0;\nid <= 0;\noverflow <= 0;",
        """if (clear) begin
    pending <= 0;
    valid <= 0;
    overflow <= 0;
    id <= 0;
end else begin
    valid <= service && any_hit;
    if (service && any_hit) begin
        pending <= (pending & ~one) | events;
        id <= selected;
        if (|(pending & ~one & events)) begin
            overflow <= 1;
        end
    end else begin
        pending <= pending | events;
        if (|(pending & events)) begin
            overflow <= 1;
        end
    end
end""",
    )
    emit(
        "fieldmerge",
        "按命令组合位域并执行原子提交和撤销",
        "input [2:0] cmd,input [3:0] lane,input [3:0] data_in,input commit,input rollback,output reg [63:0] published,output reg [15:0] dirty,output reg changed",
        "reg [63:0] scratch;\nreg [3:0] old_value,new_value;\nalways @* begin\n    case (lane)\n"
        + lanes(16, "        4'd{i}: old_value = scratch[{k} +: 4];")
        + """
    endcase
    case (cmd)
        0: new_value = old_value;
        1: new_value = data_in;
        2: new_value = old_value | data_in;
        3: new_value = old_value & ~data_in;
        4: new_value = old_value ^ data_in;
        5: new_value = old_value + data_in;
        6: new_value = old_value > data_in ? old_value : data_in;
        7: new_value = old_value < data_in ? old_value : data_in;
    endcase
end""",
        "scratch <= 0;\npublished <= 0;\ndirty <= 0;\nchanged <= 0;",
        """changed <= 0;
if (rollback) begin
    scratch <= published;
    dirty <= 0;
end else if (commit) begin
    published <= scratch;
    changed <= |dirty;
    dirty <= 0;
end else if (new_value != old_value) begin
    case (lane)
"""
        + lanes(
            16,
            "        4'd{i}: begin\n            scratch[{k} +: 4] <= new_value;\n            dirty[{i}] <= 1;\n        end",
        )
        + "\n    endcase\nend",
    )
    emit(
        "macdigits",
        "八位移位累加乘法，支持偏置、取消和运算暂停",
        "input start,input cancel,input advance,input [7:0] a,input [7:0] b,input [15:0] bias,output reg [16:0] result,output reg busy",
        "reg [3:0] phase;\nreg [7:0] x;\nreg [7:0] y;\nreg [16:0] acc;\n"
        + lanes(8, "wire [16:0] partial{i} = y[{i}] ? ({{9'b0,x}} << {i}) : 0;"),
        "phase <= 0;\nx <= 0;\ny <= 0;\nacc <= 0;\nresult <= 0;\nbusy <= 0;",
        """if (cancel) begin
    phase <= 0;
    busy <= 0;
end else if (!busy) begin
    if (start) begin
        x <= a;
        y <= b;
        acc <= bias;
        phase <= 0;
        busy <= 1;
    end
end else if (advance) begin
    case (phase)
"""
        + lanes(
            7,
            "        4'd{i}: begin\n            if (y[{i}]) begin\n                acc <= acc + partial{i};\n            end\n            phase <= {j};\n        end",
        )
        + """
        default: begin
            result <= acc + partial7;
            busy <= 0;
            phase <= 0;
        end
    endcase
end""",
    )
    emit(
        "patternwatch",
        "八种字节序列匹配，独立屏蔽和粘滞告警",
        "input valid,input clear,input [7:0] data_in,input [7:0] enable,input [7:0] ack,output reg [7:0] alarm,output reg [7:0] pulse,output reg [7:0] counter",
        "reg [7:0] prev;\nreg have;\n"
        + "\n".join(
            f"wire hit{i} = have && prev == 8'h{a:02x} && data_in == 8'h{b:02x};"
            for i, (a, b) in enumerate(
                [
                    (0, 255),
                    (255, 0),
                    (85, 170),
                    (170, 85),
                    (13, 10),
                    (1, 2),
                    (127, 128),
                    (0, 0),
                ]
            )
        )
        + "\nwire any_hit = "
        + " | ".join(f"(enable[{i}] & hit{i})" for i in range(8))
        + ";",
        "prev <= 0;\nhave <= 0;\nalarm <= 0;\npulse <= 0;\ncounter <= 0;",
        """pulse <= 0;
if (clear) begin
    have <= 0;
    alarm <= 0;
    counter <= 0;
end else begin
    if (valid) begin
        prev <= data_in;
        have <= 1;
        if (any_hit && counter != 255) begin
            counter <= counter + 1;
        end
    end
"""
        + lanes(
            8,
            """    if (valid && enable[{i}] && hit{i}) begin
        pulse[{i}] <= 1;
        alarm[{i}] <= 1;
    end else if (ack[{i}]) begin
        alarm[{i}] <= 0;
    end""",
        )
        + "\nend",
    )


def sortstage(i):
    r = []

    def x(k):
        return f"s{i - 1}_{k}" if i else f"data_in[{k * 6} +: 6]"

    for k in range(6):
        j = k + 1 if k % 2 == i % 2 else k - 1
        expr = x(k)
        if j in range(6):
            op = "<" if k < j else ">"
            expr = f"{x(k)} {op} {x(j)} ? {x(k)} : {x(j)}"
        r.append(f"    s{i}_{k} <= {expr};")
    return "\n".join(r)


def wide():
    def pins(n, port):
        return ",".join(port + str(i) for i in range(n))

    emit(
        "creditpool",
        "八路独立额度，归还先于消费，限额饱和",
        "input clear,input [7:0] give,input [7:0] take,"
        + pins(8, "input [3:0] limit")
        + ","
        + pins(8, "output reg [3:0] bal"),
        lanes(
            8,
            "wire [4:0] sum{i} = {{1'b0,bal{i}}} + give[{i}];\nwire [3:0] cap{i} = sum{i} > limit{i} ? limit{i} : sum{i}[3:0];",
        ),
        lanes(8, "bal{i} <= 0;"),
        lanes(
            8,
            """if (clear) begin
    bal{i} <= 0;
end else if (take[{i}] && cap{i} != 0) begin
    bal{i} <= cap{i} - 1;
end else begin
    bal{i} <= cap{i};
end""",
        ),
    )
    emit(
        "crossbar",
        "八入四出注册交叉开关，各输出独立选择及保持",
        "input [3:0] en,input clear,input [7:0] present,"
        + pins(8, "input [7:0] src")
        + ","
        + pins(4, "input [2:0] sel")
        + ","
        + pins(4, "output reg [7:0] dst"),
        lanes(4, "reg [7:0] route{i};")
        + "\nalways @* begin\n"
        + "\n".join(
            f"    case (sel{k})\n"
            + lanes(8, "        3'd{i}: route" + str(k) + " = src{i};")
            + "\n        default: route"
            + str(k)
            + " = 0;\n    endcase"
            for k in range(4)
        )
        + "\nend",
        lanes(4, "dst{i} <= 0;"),
        lanes(
            4,
            """if (clear) begin
    dst{i} <= 0;
end else if (en[{i}]) begin
    if (present[sel{i}]) begin
        dst{i} <= route{i};
    end else begin
        dst{i} <= 0;
    end
end""",
        ),
    )
    emit(
        "rankpick",
        "八路带权优先选择，屏蔽与同分顺序控制",
        "input strobe,input [7:0] mask,input prefer_high,input clear,input [7:0] eligible,input [5:0] floor_value,input freeze,"
        + pins(8, "input [5:0] score")
        + ",output reg [7:0] grant,output reg [2:0] id,output reg [5:0] best,output reg valid",
        """reg found;
reg [5:0] level;
reg [2:0] chosen;
reg [7:0] winners;
always @* begin
    found = 0;
    level = 0;
    chosen = 0;
    winners = 0;
"""
        + lanes(
            8,
            """    if (eligible[{i}] && !mask[{i}] && score{i} >= floor_value) begin
        if (!found || score{i} > level || (prefer_high && score{i} == level)) begin
            found = 1;
            level = score{i};
            chosen = {i};
            winners = {h};
        end
    end""",
        )
        + "\nend",
        "grant <= 0;\nid <= 0;\nbest <= 0;\nvalid <= 0;",
        """if (clear) begin
    grant <= 0;
    valid <= 0;
end else if (!freeze) begin
    valid <= strobe && found;
    if (strobe) begin
        grant <= winners;
        if (found) begin
            best <= level;
            id <= chosen;
        end
    end
end""",
    )
    emit(
        "samplehold",
        "八通道峰值保持，支持独立重置及全局衰减",
        "input [7:0] enable,input [7:0] erase,input decay,"
        + pins(8, "input [7:0] x")
        + ","
        + pins(8, "output reg [7:0] peak"),
        lanes(
            8,
            "wire [7:0] fall{i} = peak{i} - (peak{i} >> 2);\nwire [7:0] base{i} = decay ? fall{i} : peak{i};",
        ),
        lanes(8, "peak{i} <= 0;"),
        lanes(
            8,
            """if (erase[{i}]) begin
    peak{i} <= 0;
end else if (enable[{i}]) begin
    if (x{i} > base{i}) begin
        peak{i} <= x{i};
    end else begin
        peak{i} <= base{i};
    end
end else if (decay) begin
    peak{i} <= fall{i};
end""",
        ),
    )
    emit(
        "timeslice",
        "八路时分复用，独立配额与帧尾状态",
        "input run,input restart,input pause,input [7:0] active,input [7:0] skip,input sync,"
        + pins(8, "input [3:0] quota")
        + ",output reg [2:0] slot,output reg [7:0] select_out,output reg wrap,output reg [3:0] remaining,output reg valid",
        """reg [3:0] limit;
reg [7:0] mark;
reg allowed;
always @* begin
    case (slot)
"""
        + lanes(
            8,
            """        3'd{i}: begin
            limit = quota{i};
            mark = 8'd{h};
            allowed = active[{i}] && !skip[{i}];
        end""",
        )
        + """
        default: begin
            limit = 0;
            mark = 0;
            allowed = 0;
        end
    endcase
end""",
        "slot <= 0;\nselect_out <= 0;\nwrap <= 0;\nremaining <= 0;\nvalid <= 0;",
        """wrap <= 0;
if (restart) begin
    slot <= 0;
    remaining <= 0;
    select_out <= 0;
    valid <= 0;
end else if (sync) begin
    slot <= 0;
    remaining <= 0;
    valid <= 0;
end else if (run && !pause) begin
    if (!allowed) begin
        slot <= slot + 1;
        wrap <= slot == 7;
        remaining <= 0;
        valid <= 0;
        select_out <= 0;
    end else if (remaining == 1 || (remaining == 0 && limit <= 1)) begin
        remaining <= 0;
        slot <= slot + 1;
        wrap <= slot == 7;
        valid <= 1;
        select_out <= mark;
    end else begin
        valid <= 1;
        select_out <= mark;
        if (remaining == 0) begin
            remaining <= limit - 1;
        end else begin
            remaining <= remaining - 1;
        end
    end
end""",
    )
    emit(
        "sumtree",
        "十六输入分级加法树，四拍流水与停顿保持",
        "input advance,input clear,"
        + pins(16, "input [7:0] x")
        + ",output reg [11:0] total",
        lanes(8, "reg [8:0] p{i};")
        + "\n"
        + lanes(4, "reg [9:0] q{i};")
        + "\n"
        + lanes(2, "reg [10:0] r{i};")
        + "\n"
        + "\n".join(f"wire [8:0] part{i} = x{2 * i} + x{2 * i + 1};" for i in range(8)),
        lanes(8, "p{i} <= 0;")
        + "\n"
        + lanes(4, "q{i} <= 0;")
        + "\n"
        + lanes(2, "r{i} <= 0;")
        + "\ntotal <= 0;",
        "if (clear) begin\n"
        + lanes(8, "    p{i} <= 0;")
        + "\n"
        + lanes(4, "    q{i} <= 0;")
        + "\n"
        + lanes(2, "    r{i} <= 0;")
        + """
    total <= 0;
end else if (advance) begin
"""
        + lanes(8, "    p{i} <= part{i};")
        + "\n"
        + "\n".join(f"    q{i} <= p{2 * i} + p{2 * i + 1};" for i in range(4))
        + """
    r0 <= q0 + q1;
    r1 <= q2 + q3;
    total <= r0 + r1;
end""",
    )
    emit(
        "watchbank",
        "八个独立可重触发超时监视器，超时信号保持至确认",
        "input [7:0] kick,input [7:0] acknowledge,input step,"
        + pins(8, "input [5:0] duration")
        + ","
        + pins(8, "output reg expired"),
        lanes(8, "reg [5:0] left{i};"),
        lanes(8, "left{i} <= 0;\nexpired{i} <= 0;"),
        lanes(
            8,
            """if (kick[{i}]) begin
    left{i} <= duration{i};
    expired{i} <= 0;
end else begin
    if (acknowledge[{i}]) begin
        expired{i} <= 0;
    end
    if (step && left{i} != 0) begin
        left{i} <= left{i} - 1;
        if (left{i} == 1) begin
            expired{i} <= 1;
        end
    end
end""",
        ),
    )
    emit(
        "shadowmap",
        "双写配置表，跨端口写冲突及延迟发布",
        "input we_a,input we_b,input [2:0] addr_a,input [2:0] addr_b,input [7:0] data_a,input [7:0] data_b,input publish,input revert,input [7:0] mask,input swap_order,input clear,"
        + pins(8, "output reg [7:0] q"),
        lanes(
            8,
            "reg [7:0] d{i};\nwire wa{i} = we_a && addr_a == {i};\nwire wb{i} = we_b && addr_b == {i};",
        ),
        lanes(8, "q{i} <= 0;\nd{i} <= 0;"),
        lanes(
            8,
            """if (clear) begin
    d{i} <= 0;
    q{i} <= 0;
end else begin
    if (publish && mask[{i}]) q{i} <= d{i};
    if (revert) d{i} <= q{i};
    else if (wa{i} && wb{i}) d{i} <= swap_order ? data_a : data_b;
    else if (wa{i}) d{i} <= data_a;
    else if (wb{i}) d{i} <= data_b;
end""",
        ),
    )


def large():
    emit(
        "histogram",
        "十六桶事件直方图，快照读清后同拍可写",
        "input count_en,input [3:0] sample,input read_en,input [3:0] index,input clear,output reg [7:0] value",
        lanes(16, "reg [7:0] bin{i};"),
        "value <= 0;\n" + lanes(16, "bin{i} <= 0;"),
        """if (clear) begin
    value <= 0;
"""
        + lanes(16, "    bin{i} <= 0;")
        + """
end else begin
    if (read_en) begin
        case (index)
"""
        + lanes(16, "            4'd{i}: value <= bin{i};")
        + """
        endcase
    end
"""
        + lanes(
            16,
            """    if (read_en && index == {i}) begin
        if (count_en && sample == {i}) begin
            bin{i} <= 1;
        end else begin
            bin{i} <= 0;
        end
    end else if (count_en && sample == {i} && bin{i} != 255) begin
        bin{i} <= bin{i} + 1;
    end""",
        )
        + "\nend",
    )
    emit(
        "matchtable",
        "十二槽并行匹配表，更新、失效和查询动作按命令解码",
        "input [2:0] cmd,input [3:0] addr,input [7:0] key,input [7:0] data_in,output reg [7:0] data_out,output reg hit",
        lanes(
            12,
            "reg [7:0] key{i};\nreg [7:0] data{i};\nreg valid{i};\nwire match{i} = valid{i} && key{i} == key;",
        ),
        "hit <= 0;\ndata_out <= 0;\n"
        + lanes(12, "valid{i} <= 0;\nkey{i} <= 0;\ndata{i} <= 0;"),
        """hit <= 0;
case (cmd)
    1: begin
        case (addr)
"""
        + lanes(
            12,
            """            {i}: begin
                key{i} <= key;
                data{i} <= data_in;
                valid{i} <= 1;
            end""",
        )
        + """
        endcase
    end
    2: begin
"""
        + lanes(12, "        if (match{i}) valid{i} <= 0;")
        + """
    end
    3: begin
"""
        + lanes(
            12,
            """        if (match{i}) begin
            hit <= 1;
            data_out <= data{i};
        end""",
        )
        + """
    end
    4: begin
"""
        + lanes(12, "        valid{i} <= 0;")
        + """
    end
    default: hit <= 0;
endcase""",
    )
    emit(
        "extrema",
        "十六样本滑窗最大最小值和极差，支持使能及刷新",
        "input valid,input clear,input [7:0] data_in,output reg [7:0] minimum,output reg [7:0] maximum,output reg [7:0] spread",
        lanes(16, "reg [7:0] d{i};")
        + """
reg [7:0] largest, smallest;
always @* begin
    largest = d0;
    smallest = d0;
"""
        + lanes(
            15,
            """    if (d{i} > largest) begin
        largest = d{i};
    end
    if (d{i} < smallest) begin
        smallest = d{i};
    end""",
            1,
        )
        + "\nend",
        "minimum <= 0;\nmaximum <= 0;\nspread <= 0;\n" + lanes(16, "d{i} <= 0;"),
        """if (clear) begin
    minimum <= 0;
    maximum <= 0;
    spread <= 0;
"""
        + lanes(16, "    d{i} <= 0;")
        + """
end else if (valid) begin
    maximum <= largest;
    minimum <= smallest;
    spread <= largest - smallest;
    d0 <= data_in;
"""
        + lanes(15, "    d{i} <= d{p};", 1)
        + "\nend",
    )
    emit(
        "regalu",
        "十六字寄存器文件，双读一写和算逻运算",
        "input execute,input [2:0] op,input [3:0] src_a,input [3:0] src_b,input [7:0] immediate,output reg [7:0] result",
        lanes(16, "reg [7:0] r{i};")
        + """
reg [7:0] a,b,z;
always @* begin
    case (src_a)
"""
        + lanes(16, "        4'd{i}: a = r{i};")
        + """
    endcase
    case (src_b)
"""
        + lanes(16, "        4'd{i}: b = r{i};")
        + """
    endcase
    case (op)
        0: z = immediate;
        1: z = a + b;
        2: z = a - b;
        3: z = a & b;
        4: z = a | b;
        5: z = a ^ b;
        6: z = a < b ? a : b;
        7: z = (a >> b[2:0]);
    endcase
end""",
        "result <= 0;\n" + lanes(16, "r{i} <= 0;"),
        """if (execute) begin
    result <= z;
    case (src_a)
"""
        + lanes(16, "        4'd{i}: begin\n            r{i} <= z;\n        end")
        + "\n    endcase\nend",
    )
    emit(
        "sequencer",
        "十六阶段波形发生器，锁存初始步长并按阶段调制",
        "input start,input enable,input abort,input [7:0] step,output reg [11:0] value,output reg busy",
        """reg [4:0] phase;
reg [7:0] stride;
reg [2:0] dwell;
wire [11:0] delta = {4'b0,stride};""",
        "phase <= 0;\nstride <= 0;\ndwell <= 0;\nvalue <= 0;\nbusy <= 0;",
        """if (abort) begin
    busy <= 0;
    value <= 0;
    phase <= 0;
end else if (start) begin
    busy <= 1;
    phase <= 0;
    stride <= step;
    dwell <= 0;
    value <= 0;
end else if (enable && busy) begin
    case (phase)
"""
        + "\n".join(
            f"""        {i}: begin
            if (dwell == {i % 5}) begin
                dwell <= 0;
                phase <= {i + 1};
                value <= value {"+" if i < 8 else "-"} (delta << {i % 3});
            end else begin
                dwell <= dwell + 1;
            end
        end"""
            for i in range(16)
        )
        + """
        default: begin
            phase <= 0;
            busy <= 0;
        end
    endcase
end""",
    )
    emit(
        "dotpacket",
        "分组有符号移位加权累加，末拍舍入后输出",
        "input valid,input restart,input signed [9:0] data_in,input [3:0] mode,output reg signed [19:0] result,output reg ready",
        """reg signed [19:0] acc;
reg [3:0] index;
wire signed [19:0] sample = {{10{data_in[9]}},data_in};
reg signed [19:0] term;
always @* begin
    case (mode)
"""
        + "\n".join(
            f"""        {i}: begin
            term = (sample <<< {1 + i % 5}) {"+" if i % 2 else "-"} sample;
        end"""
            for i in range(16)
        )
        + """
        default: term = sample;
    endcase
end""",
        "index <= 0;\nacc <= 0;\nresult <= 0;\nready <= 0;",
        """ready <= 0;
if (restart) begin
    index <= 0;
    acc <= 0;
end else if (valid) begin
    case (index)
"""
        + "\n".join(
            f"""        {i}: begin
            if (mode[3] ^ 1'b{i % 2}) begin
                acc <= acc - (term >>> {i % 4});
            end else begin
                acc <= acc + (term >>> {i % 4});
            end
            index <= {i + 1};
        end"""
            for i in range(15)
        )
        + """
        default: begin
            result <= (acc + term + 20'sd4) >>> 3;
            ready <= 1;
            acc <= 0;
            index <= 0;
        end
    endcase
end""",
    )
    emit(
        "ticketqueue",
        "十二槽多路请求按年龄优先仲裁，饱和计数和平局优先级",
        "input [11:0] req,input accept,input hold,input clear,output reg [11:0] grant,output reg valid",
        lanes(12, "reg [4:0] age{i};")
        + """
reg [4:0] oldest;
reg found;
reg [11:0] chosen;
always @* begin
    oldest = 0;
    found = 0;
    chosen = 0;
"""
        + lanes(
            12,
            """    if (req[{i}] && (!found || age{i} > oldest)) begin
        found = 1;
        oldest = age{i};
        chosen = 12'd{h};
    end""",
        )
        + "\nend",
        "valid <= 0;\ngrant <= 0;\n" + lanes(12, "age{i} <= 0;"),
        """if (clear) begin
    valid <= 0;
    grant <= 0;
"""
        + lanes(12, "    age{i} <= 0;")
        + """
end else if (!hold) begin
    valid <= found;
    grant <= chosen;
"""
        + lanes(
            12,
            """    if (!req[{i}]) begin
        age{i} <= 0;
    end else if (accept && chosen[{i}]) begin
        age{i} <= 0;
    end else if (age{i} < 31) begin
        age{i} <= age{i} + 1;
    end""",
        )
        + "\nend",
    )
    emit(
        "binconvert",
        "移位加三法转换二进制到十进制，支持启动、停顿和取消",
        "input start,input step,input cancel,input [15:0] value,output reg [19:0] bcd,output reg done",
        """reg [15:0] source;
reg [4:0] pos;
reg [19:0] digits;
reg [19:0] corrected;
wire [19:0] next_digits = {corrected[18:0],source[15]};
always @* begin
"""
        + lanes(
            5,
            """    if (digits[{k} +: 4] >= 5) begin
        corrected[{k} +: 4] = digits[{k} +: 4] + 3;
    end else begin
        corrected[{k} +: 4] = digits[{k} +: 4];
    end""",
        )
        + "\nend",
        "source <= 0;\ndigits <= 0;\npos <= 16;\ndone <= 0;\nbcd <= 0;",
        """done <= 0;
if (cancel) begin
    pos <= 16;
    digits <= 0;
end else if (start) begin
    source <= value;
    pos <= 0;
    digits <= 0;
end else if (step) begin
    case (pos)
"""
        + lanes(
            15,
            """        {i}: begin
            source <= source << 1;
            digits <= next_digits;
            pos <= {j};
        end""",
        )
        + """
        15: begin
            bcd <= next_digits;
            done <= 1;
            pos <= 16;
        end
        default: pos <= 16;
    endcase
end""",
    )


if __name__ == "__main__":
    for group, generate in zip(SHAPES, (small, medium, wide, large), strict=True):
        generate()
