"""Independent reference designs for the diagnosis only. Never called by the agent."""

from concurrent.futures import ThreadPoolExecutor

from lab_eval import JOBS, LAB, WORK, assess, write

TRAIN = ("prioritylog", "serialadd", "stepclock", "peakage")
HOLD = ("binconvert", "debouncebus", "patternwatch")


def designs():
    n = TRAIN[0]
    for i, sel in enumerate(
        [
            "wire [15:0] grant = x & ~(x>>1 | x>>2 | x>>3 | x>>4 | x>>5 | x>>6 | x>>7 | x>>8 | x>>9 | x>>10 | x>>11 | x>>12 | x>>13 | x>>14 | x>>15);",
            """wire [15:0] u=x|(x>>1);
wire [15:0] v=u|(u>>2);
wire [15:0] w=v|(v>>4);
wire [15:0] filled=w|(w>>8);
wire [15:0] grant=filled & ~(filled>>1);""",
            """wire [15:0] grant;
assign grant[15]=x[15];
genvar k;
generate for(k=0;k<15;k=k+1) begin
 assign grant[k]=x[k] && !(|x[15:k+1]);
end endgenerate""",
        ]
    ):
        yield (
            n,
            i,
            "wire [15:0] x=pending & mask;\n"
            + sel
            + """
wire [15:0] kept=pending & ~(grant & {16{service}});
wire [3:0] index={|(grant & 16'hff00),|(grant & 16'hf0f0),|(grant & 16'hcccc),|(grant & 16'haaaa)};
always @(posedge clk) begin
 if(rst || clear) begin pending<=0; id<=0; valid<=0; overflow<=0; end
 else begin
   pending<=kept | events;
   valid<=service && |x;
   if(service && |x) id<=index;
   overflow<= overflow | (|(kept & events));
 end
end""",
        )
    for i in range(3):
        shift = ["{open[6:0],1'b1}", "open | (open+1'b1)", "{open[6:0],1'b1}"][i]
        yield (
            TRAIN[1],
            i,
            """reg [8:0] answer;
reg [7:0] open;
always @(posedge clk) begin
 if (rst || load) open<=0;
 else if (advance) open<="""
            + shift
            + """;
 if ("""
            + ("rst || load" if i == 2 else "load")
            + """) answer<={1'b0,a}+{1'b0,b};
end
assign total=answer & {open[7],open};""",
        )
    for i in range(4):
        yield (
            TRAIN[2],
            i,
            """reg [11:0] remain, reload;
reg [6:0] div;
"""
            + (
                "reg [6:0] preset;"
                if i % 2
                else "reg [2:0] mode;\nwire [6:0] preset=(7'd1 << mode)-1'b1;"
            )
            + """
wire [6:0] initdiv=(7'd1 << prescale)-1'b1;
wire tick=run && div==0;
always @(posedge clk) begin
 if(rst) begin remain<=0; reload<=0; div<=0; pulse<=0; """
            + ("preset" if i % 2 else "mode")
            + """<=0; end
 else if(load) begin remain<=period; reload<=period; div<=initdiv; pulse<=0; """
            + ("preset<=initdiv;" if i % 2 else "mode<=prescale;")
            + """ end
 else begin
   pulse<=tick && remain==0;
   if(run) div<=(div==0)?preset:div-1'b1;
   if(tick) remain<=(remain==0)?reload:remain-1'b1;
 end
end""".replace("div-1'b1", "div+7'd127" if i >= 2 else "div-1'b1").replace(
                "remain-1'b1", "remain+12'd4095" if i >= 2 else "remain-1'b1"
            ),
        )
    for i, expr in enumerate(
        [
            "value>peak",
            "value[7:4]>peak[7:4] || (value[7:4]==peak[7:4] && value[3:0]>peak[3:0])",
            "({1'b0,peak}-{1'b0,value})>>8",
            "value>peak",
        ]
    ):
        yield (
            TRAIN[3],
            i,
            """reg [7:0] position;
wire take="""
            + expr
            + """;
always @(posedge clk) begin
 if(rst) begin position<=0; peak<=0; location<=0; end
 else if(restart) begin position<=sample; peak<= sample ? value : 0; location<=0; end
 else if(sample) begin
   if(take) begin peak<=value; location<=position; end
   """
            + (
                "if(!(&position)) position<=position+1'b1;"
                if i != 3
                else "position<=position+(!(&position));"
            )
            + """
 end
end""",
        )
    for i in range(3, 6):
        yield (
            TRAIN[1],
            i,
            """reg [8:0] answer;
reg [7:0] open;
always @(posedge clk) begin
 if (rst || load) open<=0;
 else if (advance) open<={open[6:0],1'b1};
 if (rst) answer<=0;
 else if(load) answer<={1'b0,a}+{1'b0,b};
end
assign total=answer & {open[7],open};""".replace(
                "{open[6:0],1'b1}",
                ["{open[6:0],1'b1}", "open | (open+1'b1)", "(open << 1)|1'b1"][i - 3],
            ),
        )
    for k in (3, 4, 5):
        yield (
            TRAIN[1],
            k + 3,
            f"""reg [7:0] visible;
reg [{k}:0] lo;
reg [{7 - k}:0] ah,bh;
reg [{8 - k}:0] hi;
always @(posedge clk) begin
 if (rst || load) visible<=0;
 else if (advance) visible<={{visible[6:0],1'b1}};
 if (rst) begin lo<=0; ah<=0; bh<=0; end
 else if(load) begin lo<=a[{k - 1}:0]+b[{k - 1}:0]; ah<=a[7:{k}]; bh<=b[7:{k}]; end
 hi<=ah+bh+lo[{k}];
end
assign total={{hi,lo[{k - 1}:0]}} & {{visible[7],visible}};""",
        )
    for i, fire in enumerate(
        [
            "divider==((7'd1<<mode)-1'b1)",
            "& (divider | (7'h7f<<mode))",
            "carry[mode]",
            "!(|( (divider+7'd1) & ((7'd1<<mode)-1'b1) ))",
        ]
    ):
        for j in range(2):
            yield (
                TRAIN[2],
                4 + i * 2 + j,
                """reg [11:0] elapsed,reload_value;
reg [6:0] divider;
reg [2:0] mode;
wire [7:0] carry;
assign carry[0]=1;
genvar k;
generate for (k=1;k<=7;k=k+1) begin
 assign carry[k]=&divider[k-1:0];
end endgenerate
wire fire="""
                + fire
                + """;
wire terminal=elapsed==reload_value;
always @(posedge clk) begin
 if (rst) begin elapsed<=0; reload_value<=0; divider<=0; mode<=0; pulse<=0; end
 else if(load) begin elapsed<=0; reload_value<=period; divider<=0; mode<=prescale; pulse<=0; end
 else begin
   pulse<=run && fire && terminal;
   if(run) divider<="""
                + ("fire?0:" if j else "")
                + """divider+1'b1;
   if(run && fire) elapsed<=terminal ? 0 : elapsed+1'b1;
 end
end""",
            )


def check(t):
    n, i, body = t
    header = JOBS[n][2].read_text().split(");", 1)[0] + ");\n"
    if "assign total=" in body:
        header = header.replace("output reg", "output")
    src = LAB / "teacher" / n / f"{i}.v"
    src.parent.mkdir(exist_ok=True, parents=True)
    src.write_text(header + body + "\nendmodule\n", encoding="utf8")
    r = assess(n, WORK / "teacher" / n / str(i), src)
    print(
        n,
        i,
        r["status"],
        *[round(100 * r.get(k, 0), 2) for k in ("area_gain", "delay_gain", "gain")],
        flush=True,
    )
    return dict(r, variant=i)


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        write(LAB / "teacher.json", list(pool.map(check, designs())))
