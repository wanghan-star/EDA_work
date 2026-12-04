// Logic re-synthesized by rtl_agent (ABC syn2_dch); registers and ports unchanged.
// Default parameters use the optimized implementation; overrides retain original semantics.
module rtlopt_78ddd3f77dac_original
#(
    parameter DATA_WIDTH = 64,
    parameter STG_WIDTH = 16
)
(
    input clk,
    input rst_n,
    input i_en,
    input [DATA_WIDTH-1:0] adda,
    input [DATA_WIDTH-1:0] addb,
    output [DATA_WIDTH:0] result,
    output reg o_en
);

reg stage1;
reg stage2;
reg stage3;

wire [STG_WIDTH-1:0] a1;
wire [STG_WIDTH-1:0] b1;
wire [STG_WIDTH-1:0] a2;
wire [STG_WIDTH-1:0] b2;
wire [STG_WIDTH-1:0] a3;
wire [STG_WIDTH-1:0] b3;
wire [STG_WIDTH-1:0] a4;
wire [STG_WIDTH-1:0] b4;

reg [STG_WIDTH-1:0] a2_ff1;
reg [STG_WIDTH-1:0] b2_ff1;

reg [STG_WIDTH-1:0] a3_ff1;
reg [STG_WIDTH-1:0] b3_ff1;
reg [STG_WIDTH-1:0] a3_ff2;
reg [STG_WIDTH-1:0] b3_ff2;

reg [STG_WIDTH-1:0] a4_ff1;
reg [STG_WIDTH-1:0] b4_ff1;
reg [STG_WIDTH-1:0] a4_ff2;
reg [STG_WIDTH-1:0] b4_ff2;
reg [STG_WIDTH-1:0] a4_ff3;
reg [STG_WIDTH-1:0] b4_ff3;

reg c1;
reg c2;
reg c3;
reg c4;

reg [STG_WIDTH-1:0] s1;
reg [STG_WIDTH-1:0] s2;
reg [STG_WIDTH-1:0] s3;
reg [STG_WIDTH-1:0] s4;

reg [STG_WIDTH-1:0] s1_ff1;
reg [STG_WIDTH-1:0] s1_ff2;
reg [STG_WIDTH-1:0] s1_ff3;

reg [STG_WIDTH-1:0] s2_ff1;
reg [STG_WIDTH-1:0] s2_ff2;

reg [STG_WIDTH-1:0] s3_ff1;

assign a1 = adda[STG_WIDTH-1:0];
assign b1 = addb[STG_WIDTH-1:0];
assign a2 = adda[STG_WIDTH*2-1:16];
assign b2 = addb[STG_WIDTH*2-1:16];
assign a3 = adda[STG_WIDTH*3-1:32];
assign b3 = addb[STG_WIDTH*3-1:32];
assign a4 = adda[STG_WIDTH*4-1:48];
assign b4 = addb[STG_WIDTH*4-1:48];

always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        stage1 <= 1'b0;
        stage2 <= 1'b0;
        stage3 <= 1'b0;
        o_en <= 1'b0;
    end
    else begin
        stage1 <= i_en;
        stage2 <= stage1;
        stage3 <= stage2;
        o_en <= stage3;
    end
end

always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        a2_ff1 <= 'd0;
        b2_ff1 <= 'd0;
        a3_ff1 <= 'd0;
        b3_ff1 <= 'd0;
        a3_ff2 <= 'd0;
        b3_ff2 <= 'd0;
        a4_ff1 <= 'd0;
        b4_ff1 <= 'd0;
        a4_ff2 <= 'd0;
        b4_ff2 <= 'd0;
        a4_ff3 <= 'd0;
        b4_ff3 <= 'd0;
    end
    else begin
        a2_ff1 <= a2;
        b2_ff1 <= b2;
        a3_ff1 <= a3;
        b3_ff1 <= b3;
        a3_ff2 <= a3_ff1;
        b3_ff2 <= b3_ff1;
        a4_ff1 <= a4;
        b4_ff1 <= b4;
        a4_ff2 <= a4_ff1;
        b4_ff2<= b4_ff1;
        a4_ff3 <= a4_ff2;
        b4_ff3 <= b4_ff2;
    end
end

always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        s1_ff1 <= 'd0;
        s1_ff2 <= 'd0;
        s1_ff3 <= 'd0;
        s2_ff1 <= 'd0;
        s2_ff2 <= 'd0;
        s3_ff1 <= 'd0;
    end
    else begin
        s1_ff1 <= s1;
        s1_ff2 <= s1_ff1;
        s1_ff3 <= s1_ff2;
        s2_ff1 <= s2;
        s2_ff2 <= s2_ff1;
        s3_ff1 <= s3;
    end
end

always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        c1 <= 1'b0;
        s1 <= 'd0;
    end
    else if (i_en) begin
        {c1, s1} <= a1 + b1;
    end
    else begin
        c1 <= c1;
        s1 <= s1;
    end
end

always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        c2 <= 1'b0;
        s2 <= 'd0;
    end
    else if (stage1) begin
        {c2, s2} <= a2_ff1 + b2_ff1 + c1;
    end
    else begin
        c2 <= c2;
        s2 <= s2;
    end
end

always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        c3 <= 1'b0;
        s3 <= 'd0;
    end
    else if (stage2) begin
        {c3, s3} <= a3_ff2 + b3_ff2 + c2;
    end
    else begin
        c3 <= c3;
        s3 <= s3;
    end
end

always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        c4 <= 1'b0;
        s4 <= 'd0;
    end
    else if (stage3) begin
        {c4, s4} <= a4_ff3 + b4_ff3 + c3;
    end
    else begin
        c4 <= c4;
        s4 <= s4;
    end
end

assign result = {c4, s4, s3_ff1, s2_ff2, s1_ff3};

endmodule
module verified_adder_64bit
#(
    parameter DATA_WIDTH = 64,
    parameter STG_WIDTH = 16
)
(
    input clk,
    input rst_n,
    input i_en,
    input [DATA_WIDTH-1:0] adda,
    input [DATA_WIDTH-1:0] addb,
    output [DATA_WIDTH:0] result,
    output wire o_en
);

generate
  if ((DATA_WIDTH === 32'b00000000000000000000000001000000) && (STG_WIDTH === 32'b00000000000000000000000000010000)) begin : rtlopt_default_config
wire [1-1:0] rtlopt_78ddd3f77dac_port_clk;
assign rtlopt_78ddd3f77dac_port_clk = clk;
wire [1-1:0] rtlopt_78ddd3f77dac_port_rst_n;
assign rtlopt_78ddd3f77dac_port_rst_n = rst_n;
wire [1-1:0] rtlopt_78ddd3f77dac_port_i_en;
assign rtlopt_78ddd3f77dac_port_i_en = i_en;
wire [64-1:0] rtlopt_78ddd3f77dac_port_adda;
assign rtlopt_78ddd3f77dac_port_adda = adda;
wire [64-1:0] rtlopt_78ddd3f77dac_port_addb;
assign rtlopt_78ddd3f77dac_port_addb = addb;
reg [65-1:0] rtlopt_78ddd3f77dac_port_result;
assign result = rtlopt_78ddd3f77dac_port_result;
reg [1-1:0] rtlopt_78ddd3f77dac_port_o_en;
assign o_en = rtlopt_78ddd3f77dac_port_o_en;

  
  
  
  
  
  
  
  
  
  
  
  
  
  
  reg _0000_;
  reg _0001_;
  reg _0002_;
  reg _0003_;
  reg _0004_;
  reg _0005_;
  reg _0006_;
  reg _0007_;
  reg _0008_;
  reg _0009_;
  reg _0010_;
  reg _0011_;
  reg _0012_;
  reg _0013_;
  reg _0014_;
  reg _0015_;
  reg _0016_;
  reg _0017_;
  reg _0018_;
  reg _0019_;
  reg _0020_;
  reg _0021_;
  reg _0022_;
  reg _0023_;
  reg _0024_;
  reg _0025_;
  reg _0026_;
  reg _0027_;
  reg _0028_;
  reg _0029_;
  reg _0030_;
  reg _0031_;
  reg _0032_;
  reg _0033_;
  reg _0034_;
  reg _0035_;
  reg _0036_;
  reg _0037_;
  reg _0038_;
  reg _0039_;
  reg _0040_;
  reg _0041_;
  reg _0042_;
  reg _0043_;
  reg _0044_;
  reg _0045_;
  reg _0046_;
  reg _0047_;
  reg _0048_;
  reg _0049_;
  reg _0050_;
  reg _0051_;
  reg _0052_;
  reg _0053_;
  reg _0054_;
  reg _0055_;
  reg _0056_;
  reg _0057_;
  reg _0058_;
  reg _0059_;
  reg _0060_;
  reg _0061_;
  reg _0062_;
  reg _0063_;
  reg _0064_;
  reg _0065_;
  reg _0066_;
  reg _0067_;
  reg _0068_;
  reg _0069_;
  reg _0070_;
  reg _0071_;
  reg _0072_;
  reg _0073_;
  reg _0074_;
  reg _0075_;
  reg _0076_;
  reg _0077_;
  reg _0078_;
  reg _0079_;
  reg _0080_;
  reg _0081_;
  reg _0082_;
  reg _0083_;
  reg _0084_;
  reg _0085_;
  reg _0086_;
  reg _0087_;
  reg _0088_;
  reg _0089_;
  reg _0090_;
  reg _0091_;
  reg _0092_;
  reg _0093_;
  reg _0094_;
  reg _0095_;
  reg _0096_;
  reg _0097_;
  reg _0098_;
  reg _0099_;
  reg _0100_;
  reg _0101_;
  reg _0102_;
  reg _0103_;
  reg _0104_;
  reg _0105_;
  reg _0106_;
  reg _0107_;
  reg _0108_;
  reg _0109_;
  reg _0110_;
  reg _0111_;
  reg _0112_;
  reg _0113_;
  reg _0114_;
  reg _0115_;
  reg _0116_;
  reg _0117_;
  reg _0118_;
  reg _0119_;
  reg _0120_;
  reg _0121_;
  reg _0122_;
  reg _0123_;
  reg _0124_;
  reg _0125_;
  reg _0126_;
  reg _0127_;
  reg _0128_;
  reg _0129_;
  reg _0130_;
  reg _0131_;
  reg _0132_;
  reg _0133_;
  reg _0134_;
  reg _0135_;
  reg _0136_;
  reg _0137_;
  reg _0138_;
  reg _0139_;
  reg _0140_;
  reg _0141_;
  reg _0142_;
  reg _0143_;
  reg _0144_;
  reg _0145_;
  reg _0146_;
  reg _0147_;
  reg _0148_;
  reg _0149_;
  reg _0150_;
  reg _0151_;
  reg _0152_;
  reg _0153_;
  reg _0154_;
  reg _0155_;
  reg _0156_;
  reg _0157_;
  reg _0158_;
  reg _0159_;
  reg _0160_;
  reg _0161_;
  reg _0162_;
  reg _0163_;
  reg _0164_;
  reg _0165_;
  reg _0166_;
  reg _0167_;
  reg _0168_;
  reg _0169_;
  reg _0170_;
  reg _0171_;
  reg _0172_;
  reg _0173_;
  reg _0174_;
  reg _0175_;
  reg _0176_;
  reg _0177_;
  reg _0178_;
  reg _0179_;
  reg _0180_;
  reg _0181_;
  reg _0182_;
  reg _0183_;
  reg _0184_;
  reg _0185_;
  reg _0186_;
  reg _0187_;
  reg _0188_;
  reg _0189_;
  reg _0190_;
  reg _0191_;
  reg _0192_;
  reg _0193_;
  reg _0194_;
  reg _0195_;
  reg _0196_;
  reg _0197_;
  reg _0198_;
  reg _0199_;
  reg _0200_;
  reg _0201_;
  reg _0202_;
  reg _0203_;
  reg _0204_;
  reg _0205_;
  reg _0206_;
  reg _0207_;
  reg _0208_;
  reg _0209_;
  reg _0210_;
  reg _0211_;
  reg _0212_;
  reg _0213_;
  reg _0214_;
  reg _0215_;
  reg _0216_;
  reg _0217_;
  reg _0218_;
  reg _0219_;
  reg _0220_;
  reg _0221_;
  reg _0222_;
  reg _0223_;
  reg _0224_;
  reg _0225_;
  reg _0226_;
  reg _0227_;
  reg _0228_;
  reg _0229_;
  reg _0230_;
  reg _0231_;
  reg _0232_;
  reg _0233_;
  reg _0234_;
  reg _0235_;
  reg _0236_;
  reg _0237_;
  reg _0238_;
  reg _0239_;
  reg _0240_;
  reg _0241_;
  reg _0242_;
  reg _0243_;
  reg _0244_;
  reg _0245_;
  reg _0246_;
  reg _0247_;
  reg _0248_;
  reg _0249_;
  reg _0250_;
  reg _0251_;
  reg _0252_;
  reg _0253_;
  reg _0254_;
  reg _0255_;
  reg _0256_;
  reg _0257_;
  reg _0258_;
  reg _0259_;
  reg _0260_;
  reg _0261_;
  reg _0262_;
  reg _0263_;
  reg _0264_;
  reg _0265_;
  reg _0266_;
  reg _0267_;
  reg _0268_;
  reg _0269_;
  reg _0270_;
  reg _0271_;
  reg _0272_;
  reg _0273_;
  reg _0274_;
  reg _0275_;
  reg _0276_;
  reg _0277_;
  reg _0278_;
  reg _0279_;
  reg _0280_;
  reg _0281_;
  reg _0282_;
  reg _0283_;
  reg _0284_;
  reg _0285_;
  reg [16:0] _0286_;
  reg [16:0] _0287_;
  reg [16:0] _0288_;
  reg [17:0] _0289_;
  reg [17:0] _0290_;
  reg [17:0] _0291_;
  reg [17:0] _0292_;
  reg [17:0] _0293_;
  reg [17:0] _0294_;
  reg [17:0] _0295_;
  reg [17:0] _0296_;
  reg [17:0] _0297_;
  reg [17:0] _0298_;
  reg [17:0] _0299_;
  reg [17:0] _0300_;
  reg [15:0] a2_ff1;
  reg [15:0] a3_ff1;
  reg [15:0] a3_ff2;
  reg [15:0] a4_ff1;
  reg [15:0] a4_ff2;
  reg [15:0] a4_ff3;
  reg [15:0] b2_ff1;
  reg [15:0] b3_ff1;
  reg [15:0] b3_ff2;
  reg [15:0] b4_ff1;
  reg [15:0] b4_ff2;
  reg [15:0] b4_ff3;
  reg c1;
  reg c2;
  reg c3;
  reg c4;
  reg [15:0] s1;
  reg [15:0] s1_ff1;
  reg [15:0] s1_ff2;
  reg [15:0] s2;
  reg [15:0] s2_ff1;
  reg [15:0] s3;
  reg stage1;
  reg stage2;
  reg stage3;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) c1 <= 1'h0;
    else if (rtlopt_78ddd3f77dac_port_i_en) c1 <= _0286_[15];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2[0] <= 1'h0;
    else if (stage1) s2[0] <= _0291_[1];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2[1] <= 1'h0;
    else if (stage1) s2[1] <= _0291_[2];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2[2] <= 1'h0;
    else if (stage1) s2[2] <= _0291_[3];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2[3] <= 1'h0;
    else if (stage1) s2[3] <= _0291_[4];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2[4] <= 1'h0;
    else if (stage1) s2[4] <= _0291_[5];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2[5] <= 1'h0;
    else if (stage1) s2[5] <= _0291_[6];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2[6] <= 1'h0;
    else if (stage1) s2[6] <= _0291_[7];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2[7] <= 1'h0;
    else if (stage1) s2[7] <= _0291_[8];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2[8] <= 1'h0;
    else if (stage1) s2[8] <= _0291_[9];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2[9] <= 1'h0;
    else if (stage1) s2[9] <= _0291_[10];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2[10] <= 1'h0;
    else if (stage1) s2[10] <= _0291_[11];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2[11] <= 1'h0;
    else if (stage1) s2[11] <= _0291_[12];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2[12] <= 1'h0;
    else if (stage1) s2[12] <= _0291_[13];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2[13] <= 1'h0;
    else if (stage1) s2[13] <= _0291_[14];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2[14] <= 1'h0;
    else if (stage1) s2[14] <= _0291_[15];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2[15] <= 1'h0;
    else if (stage1) s2[15] <= _0291_[16];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) c2 <= 1'h0;
    else if (stage1) c2 <= _0289_[16];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s3[0] <= 1'h0;
    else if (stage2) s3[0] <= _0295_[1];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s3[1] <= 1'h0;
    else if (stage2) s3[1] <= _0295_[2];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s3[2] <= 1'h0;
    else if (stage2) s3[2] <= _0295_[3];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s3[3] <= 1'h0;
    else if (stage2) s3[3] <= _0295_[4];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s3[4] <= 1'h0;
    else if (stage2) s3[4] <= _0295_[5];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s3[5] <= 1'h0;
    else if (stage2) s3[5] <= _0295_[6];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s3[6] <= 1'h0;
    else if (stage2) s3[6] <= _0295_[7];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s3[7] <= 1'h0;
    else if (stage2) s3[7] <= _0295_[8];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s3[8] <= 1'h0;
    else if (stage2) s3[8] <= _0295_[9];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s3[9] <= 1'h0;
    else if (stage2) s3[9] <= _0295_[10];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s3[10] <= 1'h0;
    else if (stage2) s3[10] <= _0295_[11];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s3[11] <= 1'h0;
    else if (stage2) s3[11] <= _0295_[12];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s3[12] <= 1'h0;
    else if (stage2) s3[12] <= _0295_[13];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s3[13] <= 1'h0;
    else if (stage2) s3[13] <= _0295_[14];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s3[14] <= 1'h0;
    else if (stage2) s3[14] <= _0295_[15];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s3[15] <= 1'h0;
    else if (stage2) s3[15] <= _0295_[16];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) c3 <= 1'h0;
    else if (stage2) c3 <= _0293_[16];
  reg \result_reg[48] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[48]  <= 1'h0;
    else if (stage3) \result_reg[48]  <= _0299_[1];
  reg \result_reg[49] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[49]  <= 1'h0;
    else if (stage3) \result_reg[49]  <= _0299_[2];
  reg \result_reg[50] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[50]  <= 1'h0;
    else if (stage3) \result_reg[50]  <= _0299_[3];
  reg \result_reg[51] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[51]  <= 1'h0;
    else if (stage3) \result_reg[51]  <= _0299_[4];
  reg \result_reg[52] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[52]  <= 1'h0;
    else if (stage3) \result_reg[52]  <= _0299_[5];
  reg \result_reg[53] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[53]  <= 1'h0;
    else if (stage3) \result_reg[53]  <= _0299_[6];
  reg \result_reg[54] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[54]  <= 1'h0;
    else if (stage3) \result_reg[54]  <= _0299_[7];
  reg \result_reg[55] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[55]  <= 1'h0;
    else if (stage3) \result_reg[55]  <= _0299_[8];
  reg \result_reg[56] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[56]  <= 1'h0;
    else if (stage3) \result_reg[56]  <= _0299_[9];
  reg \result_reg[57] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[57]  <= 1'h0;
    else if (stage3) \result_reg[57]  <= _0299_[10];
  reg \result_reg[58] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[58]  <= 1'h0;
    else if (stage3) \result_reg[58]  <= _0299_[11];
  reg \result_reg[59] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[59]  <= 1'h0;
    else if (stage3) \result_reg[59]  <= _0299_[12];
  reg \result_reg[60] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[60]  <= 1'h0;
    else if (stage3) \result_reg[60]  <= _0299_[13];
  reg \result_reg[61] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[61]  <= 1'h0;
    else if (stage3) \result_reg[61]  <= _0299_[14];
  reg \result_reg[62] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[62]  <= 1'h0;
    else if (stage3) \result_reg[62]  <= _0299_[15];
  reg \result_reg[63] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[63]  <= 1'h0;
    else if (stage3) \result_reg[63]  <= _0299_[16];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) c4 <= 1'h0;
    else if (stage3) c4 <= _0297_[16];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1[0] <= 1'h0;
    else if (rtlopt_78ddd3f77dac_port_i_en) s1[0] <= _0287_[0];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1[1] <= 1'h0;
    else if (rtlopt_78ddd3f77dac_port_i_en) s1[1] <= _0288_[1];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1[2] <= 1'h0;
    else if (rtlopt_78ddd3f77dac_port_i_en) s1[2] <= _0288_[2];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1[3] <= 1'h0;
    else if (rtlopt_78ddd3f77dac_port_i_en) s1[3] <= _0288_[3];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1[4] <= 1'h0;
    else if (rtlopt_78ddd3f77dac_port_i_en) s1[4] <= _0288_[4];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1[5] <= 1'h0;
    else if (rtlopt_78ddd3f77dac_port_i_en) s1[5] <= _0288_[5];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1[6] <= 1'h0;
    else if (rtlopt_78ddd3f77dac_port_i_en) s1[6] <= _0288_[6];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1[7] <= 1'h0;
    else if (rtlopt_78ddd3f77dac_port_i_en) s1[7] <= _0288_[7];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1[8] <= 1'h0;
    else if (rtlopt_78ddd3f77dac_port_i_en) s1[8] <= _0288_[8];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1[9] <= 1'h0;
    else if (rtlopt_78ddd3f77dac_port_i_en) s1[9] <= _0288_[9];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1[10] <= 1'h0;
    else if (rtlopt_78ddd3f77dac_port_i_en) s1[10] <= _0288_[10];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1[11] <= 1'h0;
    else if (rtlopt_78ddd3f77dac_port_i_en) s1[11] <= _0288_[11];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1[12] <= 1'h0;
    else if (rtlopt_78ddd3f77dac_port_i_en) s1[12] <= _0288_[12];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1[13] <= 1'h0;
    else if (rtlopt_78ddd3f77dac_port_i_en) s1[13] <= _0288_[13];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1[14] <= 1'h0;
    else if (rtlopt_78ddd3f77dac_port_i_en) s1[14] <= _0288_[14];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1[15] <= 1'h0;
    else if (rtlopt_78ddd3f77dac_port_i_en) s1[15] <= _0288_[15];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff1[0] <= 1'h0;
    else s1_ff1[0] <= s1[0];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff1[1] <= 1'h0;
    else s1_ff1[1] <= s1[1];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff1[2] <= 1'h0;
    else s1_ff1[2] <= s1[2];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff1[3] <= 1'h0;
    else s1_ff1[3] <= s1[3];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff1[4] <= 1'h0;
    else s1_ff1[4] <= s1[4];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff1[5] <= 1'h0;
    else s1_ff1[5] <= s1[5];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff1[6] <= 1'h0;
    else s1_ff1[6] <= s1[6];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff1[7] <= 1'h0;
    else s1_ff1[7] <= s1[7];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff1[8] <= 1'h0;
    else s1_ff1[8] <= s1[8];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff1[9] <= 1'h0;
    else s1_ff1[9] <= s1[9];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff1[10] <= 1'h0;
    else s1_ff1[10] <= s1[10];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff1[11] <= 1'h0;
    else s1_ff1[11] <= s1[11];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff1[12] <= 1'h0;
    else s1_ff1[12] <= s1[12];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff1[13] <= 1'h0;
    else s1_ff1[13] <= s1[13];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff1[14] <= 1'h0;
    else s1_ff1[14] <= s1[14];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff1[15] <= 1'h0;
    else s1_ff1[15] <= s1[15];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff2[0] <= 1'h0;
    else s1_ff2[0] <= s1_ff1[0];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff2[1] <= 1'h0;
    else s1_ff2[1] <= s1_ff1[1];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff2[2] <= 1'h0;
    else s1_ff2[2] <= s1_ff1[2];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff2[3] <= 1'h0;
    else s1_ff2[3] <= s1_ff1[3];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff2[4] <= 1'h0;
    else s1_ff2[4] <= s1_ff1[4];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff2[5] <= 1'h0;
    else s1_ff2[5] <= s1_ff1[5];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff2[6] <= 1'h0;
    else s1_ff2[6] <= s1_ff1[6];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff2[7] <= 1'h0;
    else s1_ff2[7] <= s1_ff1[7];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff2[8] <= 1'h0;
    else s1_ff2[8] <= s1_ff1[8];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff2[9] <= 1'h0;
    else s1_ff2[9] <= s1_ff1[9];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff2[10] <= 1'h0;
    else s1_ff2[10] <= s1_ff1[10];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff2[11] <= 1'h0;
    else s1_ff2[11] <= s1_ff1[11];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff2[12] <= 1'h0;
    else s1_ff2[12] <= s1_ff1[12];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff2[13] <= 1'h0;
    else s1_ff2[13] <= s1_ff1[13];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff2[14] <= 1'h0;
    else s1_ff2[14] <= s1_ff1[14];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s1_ff2[15] <= 1'h0;
    else s1_ff2[15] <= s1_ff1[15];
  reg \result_reg[0] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[0]  <= 1'h0;
    else \result_reg[0]  <= s1_ff2[0];
  reg \result_reg[1] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[1]  <= 1'h0;
    else \result_reg[1]  <= s1_ff2[1];
  reg \result_reg[2] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[2]  <= 1'h0;
    else \result_reg[2]  <= s1_ff2[2];
  reg \result_reg[3] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[3]  <= 1'h0;
    else \result_reg[3]  <= s1_ff2[3];
  reg \result_reg[4] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[4]  <= 1'h0;
    else \result_reg[4]  <= s1_ff2[4];
  reg \result_reg[5] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[5]  <= 1'h0;
    else \result_reg[5]  <= s1_ff2[5];
  reg \result_reg[6] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[6]  <= 1'h0;
    else \result_reg[6]  <= s1_ff2[6];
  reg \result_reg[7] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[7]  <= 1'h0;
    else \result_reg[7]  <= s1_ff2[7];
  reg \result_reg[8] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[8]  <= 1'h0;
    else \result_reg[8]  <= s1_ff2[8];
  reg \result_reg[9] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[9]  <= 1'h0;
    else \result_reg[9]  <= s1_ff2[9];
  reg \result_reg[10] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[10]  <= 1'h0;
    else \result_reg[10]  <= s1_ff2[10];
  reg \result_reg[11] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[11]  <= 1'h0;
    else \result_reg[11]  <= s1_ff2[11];
  reg \result_reg[12] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[12]  <= 1'h0;
    else \result_reg[12]  <= s1_ff2[12];
  reg \result_reg[13] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[13]  <= 1'h0;
    else \result_reg[13]  <= s1_ff2[13];
  reg \result_reg[14] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[14]  <= 1'h0;
    else \result_reg[14]  <= s1_ff2[14];
  reg \result_reg[15] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[15]  <= 1'h0;
    else \result_reg[15]  <= s1_ff2[15];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2_ff1[0] <= 1'h0;
    else s2_ff1[0] <= s2[0];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2_ff1[1] <= 1'h0;
    else s2_ff1[1] <= s2[1];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2_ff1[2] <= 1'h0;
    else s2_ff1[2] <= s2[2];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2_ff1[3] <= 1'h0;
    else s2_ff1[3] <= s2[3];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2_ff1[4] <= 1'h0;
    else s2_ff1[4] <= s2[4];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2_ff1[5] <= 1'h0;
    else s2_ff1[5] <= s2[5];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2_ff1[6] <= 1'h0;
    else s2_ff1[6] <= s2[6];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2_ff1[7] <= 1'h0;
    else s2_ff1[7] <= s2[7];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2_ff1[8] <= 1'h0;
    else s2_ff1[8] <= s2[8];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2_ff1[9] <= 1'h0;
    else s2_ff1[9] <= s2[9];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2_ff1[10] <= 1'h0;
    else s2_ff1[10] <= s2[10];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2_ff1[11] <= 1'h0;
    else s2_ff1[11] <= s2[11];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2_ff1[12] <= 1'h0;
    else s2_ff1[12] <= s2[12];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2_ff1[13] <= 1'h0;
    else s2_ff1[13] <= s2[13];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2_ff1[14] <= 1'h0;
    else s2_ff1[14] <= s2[14];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) s2_ff1[15] <= 1'h0;
    else s2_ff1[15] <= s2[15];
  reg \result_reg[16] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[16]  <= 1'h0;
    else \result_reg[16]  <= s2_ff1[0];
  reg \result_reg[17] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[17]  <= 1'h0;
    else \result_reg[17]  <= s2_ff1[1];
  reg \result_reg[18] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[18]  <= 1'h0;
    else \result_reg[18]  <= s2_ff1[2];
  reg \result_reg[19] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[19]  <= 1'h0;
    else \result_reg[19]  <= s2_ff1[3];
  reg \result_reg[20] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[20]  <= 1'h0;
    else \result_reg[20]  <= s2_ff1[4];
  reg \result_reg[21] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[21]  <= 1'h0;
    else \result_reg[21]  <= s2_ff1[5];
  reg \result_reg[22] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[22]  <= 1'h0;
    else \result_reg[22]  <= s2_ff1[6];
  reg \result_reg[23] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[23]  <= 1'h0;
    else \result_reg[23]  <= s2_ff1[7];
  reg \result_reg[24] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[24]  <= 1'h0;
    else \result_reg[24]  <= s2_ff1[8];
  reg \result_reg[25] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[25]  <= 1'h0;
    else \result_reg[25]  <= s2_ff1[9];
  reg \result_reg[26] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[26]  <= 1'h0;
    else \result_reg[26]  <= s2_ff1[10];
  reg \result_reg[27] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[27]  <= 1'h0;
    else \result_reg[27]  <= s2_ff1[11];
  reg \result_reg[28] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[28]  <= 1'h0;
    else \result_reg[28]  <= s2_ff1[12];
  reg \result_reg[29] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[29]  <= 1'h0;
    else \result_reg[29]  <= s2_ff1[13];
  reg \result_reg[30] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[30]  <= 1'h0;
    else \result_reg[30]  <= s2_ff1[14];
  reg \result_reg[31] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[31]  <= 1'h0;
    else \result_reg[31]  <= s2_ff1[15];
  reg \result_reg[32] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[32]  <= 1'h0;
    else \result_reg[32]  <= s3[0];
  reg \result_reg[33] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[33]  <= 1'h0;
    else \result_reg[33]  <= s3[1];
  reg \result_reg[34] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[34]  <= 1'h0;
    else \result_reg[34]  <= s3[2];
  reg \result_reg[35] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[35]  <= 1'h0;
    else \result_reg[35]  <= s3[3];
  reg \result_reg[36] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[36]  <= 1'h0;
    else \result_reg[36]  <= s3[4];
  reg \result_reg[37] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[37]  <= 1'h0;
    else \result_reg[37]  <= s3[5];
  reg \result_reg[38] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[38]  <= 1'h0;
    else \result_reg[38]  <= s3[6];
  reg \result_reg[39] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[39]  <= 1'h0;
    else \result_reg[39]  <= s3[7];
  reg \result_reg[40] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[40]  <= 1'h0;
    else \result_reg[40]  <= s3[8];
  reg \result_reg[41] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[41]  <= 1'h0;
    else \result_reg[41]  <= s3[9];
  reg \result_reg[42] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[42]  <= 1'h0;
    else \result_reg[42]  <= s3[10];
  reg \result_reg[43] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[43]  <= 1'h0;
    else \result_reg[43]  <= s3[11];
  reg \result_reg[44] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[44]  <= 1'h0;
    else \result_reg[44]  <= s3[12];
  reg \result_reg[45] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[45]  <= 1'h0;
    else \result_reg[45]  <= s3[13];
  reg \result_reg[46] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[46]  <= 1'h0;
    else \result_reg[46]  <= s3[14];
  reg \result_reg[47] ;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) \result_reg[47]  <= 1'h0;
    else \result_reg[47]  <= s3[15];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a2_ff1[0] <= 1'h0;
    else a2_ff1[0] <= rtlopt_78ddd3f77dac_port_adda[16];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a2_ff1[1] <= 1'h0;
    else a2_ff1[1] <= rtlopt_78ddd3f77dac_port_adda[17];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a2_ff1[2] <= 1'h0;
    else a2_ff1[2] <= rtlopt_78ddd3f77dac_port_adda[18];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a2_ff1[3] <= 1'h0;
    else a2_ff1[3] <= rtlopt_78ddd3f77dac_port_adda[19];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a2_ff1[4] <= 1'h0;
    else a2_ff1[4] <= rtlopt_78ddd3f77dac_port_adda[20];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a2_ff1[5] <= 1'h0;
    else a2_ff1[5] <= rtlopt_78ddd3f77dac_port_adda[21];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a2_ff1[6] <= 1'h0;
    else a2_ff1[6] <= rtlopt_78ddd3f77dac_port_adda[22];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a2_ff1[7] <= 1'h0;
    else a2_ff1[7] <= rtlopt_78ddd3f77dac_port_adda[23];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a2_ff1[8] <= 1'h0;
    else a2_ff1[8] <= rtlopt_78ddd3f77dac_port_adda[24];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a2_ff1[9] <= 1'h0;
    else a2_ff1[9] <= rtlopt_78ddd3f77dac_port_adda[25];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a2_ff1[10] <= 1'h0;
    else a2_ff1[10] <= rtlopt_78ddd3f77dac_port_adda[26];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a2_ff1[11] <= 1'h0;
    else a2_ff1[11] <= rtlopt_78ddd3f77dac_port_adda[27];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a2_ff1[12] <= 1'h0;
    else a2_ff1[12] <= rtlopt_78ddd3f77dac_port_adda[28];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a2_ff1[13] <= 1'h0;
    else a2_ff1[13] <= rtlopt_78ddd3f77dac_port_adda[29];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a2_ff1[14] <= 1'h0;
    else a2_ff1[14] <= rtlopt_78ddd3f77dac_port_adda[30];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a2_ff1[15] <= 1'h0;
    else a2_ff1[15] <= rtlopt_78ddd3f77dac_port_adda[31];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b2_ff1[0] <= 1'h0;
    else b2_ff1[0] <= rtlopt_78ddd3f77dac_port_addb[16];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b2_ff1[1] <= 1'h0;
    else b2_ff1[1] <= rtlopt_78ddd3f77dac_port_addb[17];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b2_ff1[2] <= 1'h0;
    else b2_ff1[2] <= rtlopt_78ddd3f77dac_port_addb[18];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b2_ff1[3] <= 1'h0;
    else b2_ff1[3] <= rtlopt_78ddd3f77dac_port_addb[19];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b2_ff1[4] <= 1'h0;
    else b2_ff1[4] <= rtlopt_78ddd3f77dac_port_addb[20];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b2_ff1[5] <= 1'h0;
    else b2_ff1[5] <= rtlopt_78ddd3f77dac_port_addb[21];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b2_ff1[6] <= 1'h0;
    else b2_ff1[6] <= rtlopt_78ddd3f77dac_port_addb[22];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b2_ff1[7] <= 1'h0;
    else b2_ff1[7] <= rtlopt_78ddd3f77dac_port_addb[23];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b2_ff1[8] <= 1'h0;
    else b2_ff1[8] <= rtlopt_78ddd3f77dac_port_addb[24];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b2_ff1[9] <= 1'h0;
    else b2_ff1[9] <= rtlopt_78ddd3f77dac_port_addb[25];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b2_ff1[10] <= 1'h0;
    else b2_ff1[10] <= rtlopt_78ddd3f77dac_port_addb[26];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b2_ff1[11] <= 1'h0;
    else b2_ff1[11] <= rtlopt_78ddd3f77dac_port_addb[27];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b2_ff1[12] <= 1'h0;
    else b2_ff1[12] <= rtlopt_78ddd3f77dac_port_addb[28];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b2_ff1[13] <= 1'h0;
    else b2_ff1[13] <= rtlopt_78ddd3f77dac_port_addb[29];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b2_ff1[14] <= 1'h0;
    else b2_ff1[14] <= rtlopt_78ddd3f77dac_port_addb[30];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b2_ff1[15] <= 1'h0;
    else b2_ff1[15] <= rtlopt_78ddd3f77dac_port_addb[31];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff1[0] <= 1'h0;
    else a3_ff1[0] <= rtlopt_78ddd3f77dac_port_adda[32];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff1[1] <= 1'h0;
    else a3_ff1[1] <= rtlopt_78ddd3f77dac_port_adda[33];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff1[2] <= 1'h0;
    else a3_ff1[2] <= rtlopt_78ddd3f77dac_port_adda[34];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff1[3] <= 1'h0;
    else a3_ff1[3] <= rtlopt_78ddd3f77dac_port_adda[35];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff1[4] <= 1'h0;
    else a3_ff1[4] <= rtlopt_78ddd3f77dac_port_adda[36];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff1[5] <= 1'h0;
    else a3_ff1[5] <= rtlopt_78ddd3f77dac_port_adda[37];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff1[6] <= 1'h0;
    else a3_ff1[6] <= rtlopt_78ddd3f77dac_port_adda[38];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff1[7] <= 1'h0;
    else a3_ff1[7] <= rtlopt_78ddd3f77dac_port_adda[39];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff1[8] <= 1'h0;
    else a3_ff1[8] <= rtlopt_78ddd3f77dac_port_adda[40];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff1[9] <= 1'h0;
    else a3_ff1[9] <= rtlopt_78ddd3f77dac_port_adda[41];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff1[10] <= 1'h0;
    else a3_ff1[10] <= rtlopt_78ddd3f77dac_port_adda[42];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff1[11] <= 1'h0;
    else a3_ff1[11] <= rtlopt_78ddd3f77dac_port_adda[43];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff1[12] <= 1'h0;
    else a3_ff1[12] <= rtlopt_78ddd3f77dac_port_adda[44];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff1[13] <= 1'h0;
    else a3_ff1[13] <= rtlopt_78ddd3f77dac_port_adda[45];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff1[14] <= 1'h0;
    else a3_ff1[14] <= rtlopt_78ddd3f77dac_port_adda[46];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff1[15] <= 1'h0;
    else a3_ff1[15] <= rtlopt_78ddd3f77dac_port_adda[47];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff1[0] <= 1'h0;
    else b3_ff1[0] <= rtlopt_78ddd3f77dac_port_addb[32];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff1[1] <= 1'h0;
    else b3_ff1[1] <= rtlopt_78ddd3f77dac_port_addb[33];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff1[2] <= 1'h0;
    else b3_ff1[2] <= rtlopt_78ddd3f77dac_port_addb[34];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff1[3] <= 1'h0;
    else b3_ff1[3] <= rtlopt_78ddd3f77dac_port_addb[35];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff1[4] <= 1'h0;
    else b3_ff1[4] <= rtlopt_78ddd3f77dac_port_addb[36];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff1[5] <= 1'h0;
    else b3_ff1[5] <= rtlopt_78ddd3f77dac_port_addb[37];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff1[6] <= 1'h0;
    else b3_ff1[6] <= rtlopt_78ddd3f77dac_port_addb[38];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff1[7] <= 1'h0;
    else b3_ff1[7] <= rtlopt_78ddd3f77dac_port_addb[39];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff1[8] <= 1'h0;
    else b3_ff1[8] <= rtlopt_78ddd3f77dac_port_addb[40];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff1[9] <= 1'h0;
    else b3_ff1[9] <= rtlopt_78ddd3f77dac_port_addb[41];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff1[10] <= 1'h0;
    else b3_ff1[10] <= rtlopt_78ddd3f77dac_port_addb[42];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff1[11] <= 1'h0;
    else b3_ff1[11] <= rtlopt_78ddd3f77dac_port_addb[43];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff1[12] <= 1'h0;
    else b3_ff1[12] <= rtlopt_78ddd3f77dac_port_addb[44];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff1[13] <= 1'h0;
    else b3_ff1[13] <= rtlopt_78ddd3f77dac_port_addb[45];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff1[14] <= 1'h0;
    else b3_ff1[14] <= rtlopt_78ddd3f77dac_port_addb[46];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff1[15] <= 1'h0;
    else b3_ff1[15] <= rtlopt_78ddd3f77dac_port_addb[47];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff2[0] <= 1'h0;
    else a3_ff2[0] <= a3_ff1[0];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff2[1] <= 1'h0;
    else a3_ff2[1] <= a3_ff1[1];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff2[2] <= 1'h0;
    else a3_ff2[2] <= a3_ff1[2];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff2[3] <= 1'h0;
    else a3_ff2[3] <= a3_ff1[3];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff2[4] <= 1'h0;
    else a3_ff2[4] <= a3_ff1[4];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff2[5] <= 1'h0;
    else a3_ff2[5] <= a3_ff1[5];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff2[6] <= 1'h0;
    else a3_ff2[6] <= a3_ff1[6];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff2[7] <= 1'h0;
    else a3_ff2[7] <= a3_ff1[7];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff2[8] <= 1'h0;
    else a3_ff2[8] <= a3_ff1[8];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff2[9] <= 1'h0;
    else a3_ff2[9] <= a3_ff1[9];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff2[10] <= 1'h0;
    else a3_ff2[10] <= a3_ff1[10];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff2[11] <= 1'h0;
    else a3_ff2[11] <= a3_ff1[11];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff2[12] <= 1'h0;
    else a3_ff2[12] <= a3_ff1[12];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff2[13] <= 1'h0;
    else a3_ff2[13] <= a3_ff1[13];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff2[14] <= 1'h0;
    else a3_ff2[14] <= a3_ff1[14];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a3_ff2[15] <= 1'h0;
    else a3_ff2[15] <= a3_ff1[15];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff2[0] <= 1'h0;
    else b3_ff2[0] <= b3_ff1[0];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff2[1] <= 1'h0;
    else b3_ff2[1] <= b3_ff1[1];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff2[2] <= 1'h0;
    else b3_ff2[2] <= b3_ff1[2];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff2[3] <= 1'h0;
    else b3_ff2[3] <= b3_ff1[3];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff2[4] <= 1'h0;
    else b3_ff2[4] <= b3_ff1[4];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff2[5] <= 1'h0;
    else b3_ff2[5] <= b3_ff1[5];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff2[6] <= 1'h0;
    else b3_ff2[6] <= b3_ff1[6];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff2[7] <= 1'h0;
    else b3_ff2[7] <= b3_ff1[7];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff2[8] <= 1'h0;
    else b3_ff2[8] <= b3_ff1[8];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff2[9] <= 1'h0;
    else b3_ff2[9] <= b3_ff1[9];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff2[10] <= 1'h0;
    else b3_ff2[10] <= b3_ff1[10];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff2[11] <= 1'h0;
    else b3_ff2[11] <= b3_ff1[11];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff2[12] <= 1'h0;
    else b3_ff2[12] <= b3_ff1[12];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff2[13] <= 1'h0;
    else b3_ff2[13] <= b3_ff1[13];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff2[14] <= 1'h0;
    else b3_ff2[14] <= b3_ff1[14];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b3_ff2[15] <= 1'h0;
    else b3_ff2[15] <= b3_ff1[15];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff1[0] <= 1'h0;
    else a4_ff1[0] <= rtlopt_78ddd3f77dac_port_adda[48];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff1[1] <= 1'h0;
    else a4_ff1[1] <= rtlopt_78ddd3f77dac_port_adda[49];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff1[2] <= 1'h0;
    else a4_ff1[2] <= rtlopt_78ddd3f77dac_port_adda[50];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff1[3] <= 1'h0;
    else a4_ff1[3] <= rtlopt_78ddd3f77dac_port_adda[51];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff1[4] <= 1'h0;
    else a4_ff1[4] <= rtlopt_78ddd3f77dac_port_adda[52];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff1[5] <= 1'h0;
    else a4_ff1[5] <= rtlopt_78ddd3f77dac_port_adda[53];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff1[6] <= 1'h0;
    else a4_ff1[6] <= rtlopt_78ddd3f77dac_port_adda[54];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff1[7] <= 1'h0;
    else a4_ff1[7] <= rtlopt_78ddd3f77dac_port_adda[55];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff1[8] <= 1'h0;
    else a4_ff1[8] <= rtlopt_78ddd3f77dac_port_adda[56];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff1[9] <= 1'h0;
    else a4_ff1[9] <= rtlopt_78ddd3f77dac_port_adda[57];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff1[10] <= 1'h0;
    else a4_ff1[10] <= rtlopt_78ddd3f77dac_port_adda[58];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff1[11] <= 1'h0;
    else a4_ff1[11] <= rtlopt_78ddd3f77dac_port_adda[59];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff1[12] <= 1'h0;
    else a4_ff1[12] <= rtlopt_78ddd3f77dac_port_adda[60];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff1[13] <= 1'h0;
    else a4_ff1[13] <= rtlopt_78ddd3f77dac_port_adda[61];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff1[14] <= 1'h0;
    else a4_ff1[14] <= rtlopt_78ddd3f77dac_port_adda[62];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff1[15] <= 1'h0;
    else a4_ff1[15] <= rtlopt_78ddd3f77dac_port_adda[63];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff1[0] <= 1'h0;
    else b4_ff1[0] <= rtlopt_78ddd3f77dac_port_addb[48];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff1[1] <= 1'h0;
    else b4_ff1[1] <= rtlopt_78ddd3f77dac_port_addb[49];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff1[2] <= 1'h0;
    else b4_ff1[2] <= rtlopt_78ddd3f77dac_port_addb[50];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff1[3] <= 1'h0;
    else b4_ff1[3] <= rtlopt_78ddd3f77dac_port_addb[51];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff1[4] <= 1'h0;
    else b4_ff1[4] <= rtlopt_78ddd3f77dac_port_addb[52];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff1[5] <= 1'h0;
    else b4_ff1[5] <= rtlopt_78ddd3f77dac_port_addb[53];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff1[6] <= 1'h0;
    else b4_ff1[6] <= rtlopt_78ddd3f77dac_port_addb[54];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff1[7] <= 1'h0;
    else b4_ff1[7] <= rtlopt_78ddd3f77dac_port_addb[55];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff1[8] <= 1'h0;
    else b4_ff1[8] <= rtlopt_78ddd3f77dac_port_addb[56];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff1[9] <= 1'h0;
    else b4_ff1[9] <= rtlopt_78ddd3f77dac_port_addb[57];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff1[10] <= 1'h0;
    else b4_ff1[10] <= rtlopt_78ddd3f77dac_port_addb[58];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff1[11] <= 1'h0;
    else b4_ff1[11] <= rtlopt_78ddd3f77dac_port_addb[59];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff1[12] <= 1'h0;
    else b4_ff1[12] <= rtlopt_78ddd3f77dac_port_addb[60];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff1[13] <= 1'h0;
    else b4_ff1[13] <= rtlopt_78ddd3f77dac_port_addb[61];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff1[14] <= 1'h0;
    else b4_ff1[14] <= rtlopt_78ddd3f77dac_port_addb[62];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff1[15] <= 1'h0;
    else b4_ff1[15] <= rtlopt_78ddd3f77dac_port_addb[63];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff2[0] <= 1'h0;
    else a4_ff2[0] <= a4_ff1[0];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff2[1] <= 1'h0;
    else a4_ff2[1] <= a4_ff1[1];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff2[2] <= 1'h0;
    else a4_ff2[2] <= a4_ff1[2];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff2[3] <= 1'h0;
    else a4_ff2[3] <= a4_ff1[3];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff2[4] <= 1'h0;
    else a4_ff2[4] <= a4_ff1[4];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff2[5] <= 1'h0;
    else a4_ff2[5] <= a4_ff1[5];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff2[6] <= 1'h0;
    else a4_ff2[6] <= a4_ff1[6];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff2[7] <= 1'h0;
    else a4_ff2[7] <= a4_ff1[7];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff2[8] <= 1'h0;
    else a4_ff2[8] <= a4_ff1[8];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff2[9] <= 1'h0;
    else a4_ff2[9] <= a4_ff1[9];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff2[10] <= 1'h0;
    else a4_ff2[10] <= a4_ff1[10];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff2[11] <= 1'h0;
    else a4_ff2[11] <= a4_ff1[11];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff2[12] <= 1'h0;
    else a4_ff2[12] <= a4_ff1[12];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff2[13] <= 1'h0;
    else a4_ff2[13] <= a4_ff1[13];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff2[14] <= 1'h0;
    else a4_ff2[14] <= a4_ff1[14];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff2[15] <= 1'h0;
    else a4_ff2[15] <= a4_ff1[15];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff2[0] <= 1'h0;
    else b4_ff2[0] <= b4_ff1[0];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff2[1] <= 1'h0;
    else b4_ff2[1] <= b4_ff1[1];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff2[2] <= 1'h0;
    else b4_ff2[2] <= b4_ff1[2];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff2[3] <= 1'h0;
    else b4_ff2[3] <= b4_ff1[3];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff2[4] <= 1'h0;
    else b4_ff2[4] <= b4_ff1[4];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff2[5] <= 1'h0;
    else b4_ff2[5] <= b4_ff1[5];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff2[6] <= 1'h0;
    else b4_ff2[6] <= b4_ff1[6];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff2[7] <= 1'h0;
    else b4_ff2[7] <= b4_ff1[7];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff2[8] <= 1'h0;
    else b4_ff2[8] <= b4_ff1[8];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff2[9] <= 1'h0;
    else b4_ff2[9] <= b4_ff1[9];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff2[10] <= 1'h0;
    else b4_ff2[10] <= b4_ff1[10];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff2[11] <= 1'h0;
    else b4_ff2[11] <= b4_ff1[11];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff2[12] <= 1'h0;
    else b4_ff2[12] <= b4_ff1[12];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff2[13] <= 1'h0;
    else b4_ff2[13] <= b4_ff1[13];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff2[14] <= 1'h0;
    else b4_ff2[14] <= b4_ff1[14];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff2[15] <= 1'h0;
    else b4_ff2[15] <= b4_ff1[15];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff3[0] <= 1'h0;
    else a4_ff3[0] <= a4_ff2[0];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff3[1] <= 1'h0;
    else a4_ff3[1] <= a4_ff2[1];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff3[2] <= 1'h0;
    else a4_ff3[2] <= a4_ff2[2];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff3[3] <= 1'h0;
    else a4_ff3[3] <= a4_ff2[3];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff3[4] <= 1'h0;
    else a4_ff3[4] <= a4_ff2[4];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff3[5] <= 1'h0;
    else a4_ff3[5] <= a4_ff2[5];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff3[6] <= 1'h0;
    else a4_ff3[6] <= a4_ff2[6];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff3[7] <= 1'h0;
    else a4_ff3[7] <= a4_ff2[7];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff3[8] <= 1'h0;
    else a4_ff3[8] <= a4_ff2[8];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff3[9] <= 1'h0;
    else a4_ff3[9] <= a4_ff2[9];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff3[10] <= 1'h0;
    else a4_ff3[10] <= a4_ff2[10];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff3[11] <= 1'h0;
    else a4_ff3[11] <= a4_ff2[11];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff3[12] <= 1'h0;
    else a4_ff3[12] <= a4_ff2[12];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff3[13] <= 1'h0;
    else a4_ff3[13] <= a4_ff2[13];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff3[14] <= 1'h0;
    else a4_ff3[14] <= a4_ff2[14];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) a4_ff3[15] <= 1'h0;
    else a4_ff3[15] <= a4_ff2[15];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff3[0] <= 1'h0;
    else b4_ff3[0] <= b4_ff2[0];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff3[1] <= 1'h0;
    else b4_ff3[1] <= b4_ff2[1];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff3[2] <= 1'h0;
    else b4_ff3[2] <= b4_ff2[2];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff3[3] <= 1'h0;
    else b4_ff3[3] <= b4_ff2[3];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff3[4] <= 1'h0;
    else b4_ff3[4] <= b4_ff2[4];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff3[5] <= 1'h0;
    else b4_ff3[5] <= b4_ff2[5];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff3[6] <= 1'h0;
    else b4_ff3[6] <= b4_ff2[6];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff3[7] <= 1'h0;
    else b4_ff3[7] <= b4_ff2[7];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff3[8] <= 1'h0;
    else b4_ff3[8] <= b4_ff2[8];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff3[9] <= 1'h0;
    else b4_ff3[9] <= b4_ff2[9];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff3[10] <= 1'h0;
    else b4_ff3[10] <= b4_ff2[10];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff3[11] <= 1'h0;
    else b4_ff3[11] <= b4_ff2[11];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff3[12] <= 1'h0;
    else b4_ff3[12] <= b4_ff2[12];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff3[13] <= 1'h0;
    else b4_ff3[13] <= b4_ff2[13];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff3[14] <= 1'h0;
    else b4_ff3[14] <= b4_ff2[14];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) b4_ff3[15] <= 1'h0;
    else b4_ff3[15] <= b4_ff2[15];
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) rtlopt_78ddd3f77dac_port_o_en <= 1'h0;
    else rtlopt_78ddd3f77dac_port_o_en <= stage3;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) stage1 <= 1'h0;
    else stage1 <= rtlopt_78ddd3f77dac_port_i_en;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) stage2 <= 1'h0;
    else stage2 <= stage1;
  always @(posedge rtlopt_78ddd3f77dac_port_clk, negedge rtlopt_78ddd3f77dac_port_rst_n)
    if (!rtlopt_78ddd3f77dac_port_rst_n) stage3 <= 1'h0;
    else stage3 <= stage2;
`ifndef SYNTHESIS
  reg rtlopt_t0_kick = 1'b0;
  initial #0 rtlopt_t0_kick = 1'b1;
`endif
  always @* begin
`ifndef SYNTHESIS
    if (rtlopt_t0_kick) begin end
`endif
    _0240_ = ~(rtlopt_78ddd3f77dac_port_addb[15] ^ rtlopt_78ddd3f77dac_port_adda[15]);
    _0241_ = ~(rtlopt_78ddd3f77dac_port_addb[14] | rtlopt_78ddd3f77dac_port_adda[14]);
    _0250_ = rtlopt_78ddd3f77dac_port_addb[2] & rtlopt_78ddd3f77dac_port_adda[2];
    _0231_ = ~(rtlopt_78ddd3f77dac_port_addb[8] | rtlopt_78ddd3f77dac_port_adda[8]);
    _0251_ = rtlopt_78ddd3f77dac_port_addb[3] & rtlopt_78ddd3f77dac_port_adda[3];
    _0237_ = ~(rtlopt_78ddd3f77dac_port_addb[12] | rtlopt_78ddd3f77dac_port_adda[12]);
    _0252_ = _0251_ | _0250_;
    _0255_ = ~(rtlopt_78ddd3f77dac_port_addb[4] ^ rtlopt_78ddd3f77dac_port_adda[4]);
    _0257_ = ~(rtlopt_78ddd3f77dac_port_addb[5] ^ rtlopt_78ddd3f77dac_port_adda[5]);
    _0259_ = ~(rtlopt_78ddd3f77dac_port_addb[7] ^ rtlopt_78ddd3f77dac_port_adda[7]);
    _0242_ = ~(rtlopt_78ddd3f77dac_port_addb[3] | rtlopt_78ddd3f77dac_port_adda[3]);
    _0260_ = ~(rtlopt_78ddd3f77dac_port_addb[6] ^ rtlopt_78ddd3f77dac_port_adda[6]);
    _0261_ = _0260_ | _0259_;
    _0263_ = rtlopt_78ddd3f77dac_port_addb[7] | rtlopt_78ddd3f77dac_port_adda[7];
    _0264_ = ~(rtlopt_78ddd3f77dac_port_addb[6] | rtlopt_78ddd3f77dac_port_adda[6]);
    _0265_ = ~(rtlopt_78ddd3f77dac_port_addb[5] & rtlopt_78ddd3f77dac_port_adda[5]);
    _0266_ = rtlopt_78ddd3f77dac_port_addb[4] & rtlopt_78ddd3f77dac_port_adda[4];
    _0267_ = ~(rtlopt_78ddd3f77dac_port_addb[5] | rtlopt_78ddd3f77dac_port_adda[5]);
    _0268_ = _0266_ & ~(_0267_);
    _0269_ = _0265_ & ~(_0268_);
    _0243_ = ~(rtlopt_78ddd3f77dac_port_addb[2] ^ rtlopt_78ddd3f77dac_port_adda[2]);
    _0270_ = _0269_ | _0264_;
    _0271_ = rtlopt_78ddd3f77dac_port_addb[7] & rtlopt_78ddd3f77dac_port_adda[7];
    _0272_ = rtlopt_78ddd3f77dac_port_addb[6] & rtlopt_78ddd3f77dac_port_adda[6];
    _0273_ = _0272_ | _0271_;
    _0274_ = _0270_ & ~(_0273_);
    _0275_ = _0263_ & ~(_0274_);
    _0277_ = ~(rtlopt_78ddd3f77dac_port_addb[8] ^ rtlopt_78ddd3f77dac_port_adda[8]);
    _0278_ = ~(rtlopt_78ddd3f77dac_port_addb[9] ^ rtlopt_78ddd3f77dac_port_adda[9]);
    _0279_ = _0278_ | _0277_;
    _0244_ = ~(rtlopt_78ddd3f77dac_port_addb[1] & rtlopt_78ddd3f77dac_port_adda[1]);
    _0281_ = ~(rtlopt_78ddd3f77dac_port_addb[10] ^ rtlopt_78ddd3f77dac_port_adda[10]);
    _0282_ = ~(rtlopt_78ddd3f77dac_port_addb[11] ^ rtlopt_78ddd3f77dac_port_adda[11]);
    _0283_ = _0282_ | _0281_;
    _0285_ = rtlopt_78ddd3f77dac_port_addb[11] & rtlopt_78ddd3f77dac_port_adda[11];
    _0189_ = rtlopt_78ddd3f77dac_port_addb[11] | rtlopt_78ddd3f77dac_port_adda[11];
    _0190_ = ~(rtlopt_78ddd3f77dac_port_addb[10] | rtlopt_78ddd3f77dac_port_adda[10]);
    _0191_ = ~(rtlopt_78ddd3f77dac_port_addb[10] & rtlopt_78ddd3f77dac_port_adda[10]);
    _0192_ = rtlopt_78ddd3f77dac_port_addb[9] & rtlopt_78ddd3f77dac_port_adda[9];
    _0245_ = rtlopt_78ddd3f77dac_port_addb[1] | rtlopt_78ddd3f77dac_port_adda[1];
    _0193_ = rtlopt_78ddd3f77dac_port_addb[8] & rtlopt_78ddd3f77dac_port_adda[8];
    _0194_ = ~(rtlopt_78ddd3f77dac_port_addb[9] | rtlopt_78ddd3f77dac_port_adda[9]);
    _0195_ = _0193_ & ~(_0194_);
    _0196_ = _0195_ | _0192_;
    _0197_ = _0191_ & ~(_0196_);
    _0198_ = _0197_ | _0190_;
    _0199_ = _0189_ & ~(_0198_);
    _0200_ = _0199_ | _0285_;
    _0202_ = ~(rtlopt_78ddd3f77dac_port_addb[12] ^ rtlopt_78ddd3f77dac_port_adda[12]);
    _0246_ = ~(rtlopt_78ddd3f77dac_port_addb[0] & rtlopt_78ddd3f77dac_port_adda[0]);
    _0203_ = ~(rtlopt_78ddd3f77dac_port_addb[13] ^ rtlopt_78ddd3f77dac_port_adda[13]);
    _0204_ = _0203_ | _0202_;
    _0206_ = rtlopt_78ddd3f77dac_port_addb[13] & rtlopt_78ddd3f77dac_port_adda[13];
    _0207_ = rtlopt_78ddd3f77dac_port_addb[12] & rtlopt_78ddd3f77dac_port_adda[12];
    _0208_ = ~(rtlopt_78ddd3f77dac_port_addb[13] | rtlopt_78ddd3f77dac_port_adda[13]);
    _0209_ = _0207_ & ~(_0208_);
    _0210_ = ~(_0209_ | _0206_);
    _0212_ = rtlopt_78ddd3f77dac_port_addb[14] & rtlopt_78ddd3f77dac_port_adda[14];
    _0247_ = _0245_ & ~(_0246_);
    _0215_ = rtlopt_78ddd3f77dac_port_addb[15] | rtlopt_78ddd3f77dac_port_adda[15];
    _0216_ = _0210_ | _0241_;
    _0217_ = rtlopt_78ddd3f77dac_port_addb[15] & rtlopt_78ddd3f77dac_port_adda[15];
    _0218_ = _0217_ | _0212_;
    _0219_ = _0216_ & ~(_0218_);
    _0220_ = _0215_ & ~(_0219_);
    _0221_ = ~(rtlopt_78ddd3f77dac_port_addb[14] ^ rtlopt_78ddd3f77dac_port_adda[14]);
    _0248_ = _0244_ & ~(_0247_);
    _0222_ = _0221_ | _0240_;
    _0287_[0] = rtlopt_78ddd3f77dac_port_addb[0] ^ rtlopt_78ddd3f77dac_port_adda[0];
    _0224_ = ~(rtlopt_78ddd3f77dac_port_addb[1] ^ rtlopt_78ddd3f77dac_port_adda[1]);
    _0288_[1] = _0224_ ^ _0246_;
    _0288_[2] = _0248_ ^ _0243_;
    _0225_ = ~(rtlopt_78ddd3f77dac_port_addb[3] ^ rtlopt_78ddd3f77dac_port_adda[3]);
    _0249_ = _0248_ | _0243_;
    _0253_ = _0249_ & ~(_0252_);
    _0254_ = _0253_ | _0242_;
    _0256_ = _0255_ | _0254_;
    _0258_ = _0257_ | _0256_;
    _0262_ = _0261_ | _0258_;
    _0276_ = _0262_ & ~(_0275_);
    _0288_[8] = _0277_ ^ _0276_;
    _0232_ = _0231_ | _0276_;
    _0233_ = _0232_ & ~(_0193_);
    _0288_[9] = _0233_ ^ _0278_;
    _0280_ = _0279_ | _0276_;
    _0234_ = _0280_ & ~(_0196_);
    _0288_[10] = _0234_ ^ _0281_;
    _0235_ = ~(_0190_ | _0280_);
    _0236_ = _0198_ & ~(_0235_);
    _0288_[11] = _0236_ ^ _0282_;
    _0284_ = _0283_ | _0280_;
    _0201_ = _0200_ | ~(_0284_);
    _0288_[12] = ~(_0202_ ^ _0201_);
    _0238_ = _0237_ | ~(_0201_);
    _0239_ = _0238_ & ~(_0207_);
    _0288_[13] = _0239_ ^ _0203_;
    _0205_ = _0201_ & ~(_0204_);
    _0211_ = _0210_ & ~(_0205_);
    _0288_[14] = _0221_ ^ _0211_;
    _0213_ = _0211_ & ~(_0212_);
    _0214_ = _0213_ | _0241_;
    _0288_[15] = _0214_ ^ _0240_;
    _0223_ = _0205_ & ~(_0222_);
    _0286_[15] = _0223_ | _0220_;
    _0226_ = _0249_ & ~(_0250_);
    _0288_[3] = _0226_ ^ _0225_;
    _0288_[4] = _0255_ ^ _0254_;
    _0227_ = _0256_ & ~(_0266_);
    _0288_[5] = _0227_ ^ _0257_;
    _0228_ = _0269_ & _0258_;
    _0288_[6] = _0228_ ^ _0260_;
    _0229_ = _0228_ | _0264_;
    _0230_ = _0229_ & ~(_0272_);
    _0288_[7] = _0230_ ^ _0259_;
    _0294_[16] = b3_ff2[15] ^ a3_ff2[15];
    _0296_[16] = b3_ff2[15] & a3_ff2[15];
    _0290_[3] = b2_ff1[2] ^ a2_ff1[2];
    _0041_ = ~_0290_[3];
    _0292_[3] = b2_ff1[2] & a2_ff1[2];
    _0290_[4] = b2_ff1[3] ^ a2_ff1[3];
    _0292_[4] = b2_ff1[3] & a2_ff1[3];
    _0049_ = ~_0292_[4];
    _0290_[5] = b2_ff1[4] ^ a2_ff1[4];
    _0033_ = ~_0290_[5];
    _0292_[5] = b2_ff1[4] & a2_ff1[4];
    _0292_[6] = b2_ff1[5] & a2_ff1[5];
    _0290_[6] = b2_ff1[5] ^ a2_ff1[5];
    _0292_[7] = b2_ff1[6] & a2_ff1[6];
    _0290_[7] = b2_ff1[6] ^ a2_ff1[6];
    _0034_ = ~(_0290_[7] & _0290_[6]);
    _0035_ = _0034_ | _0033_;
    _0036_ = _0292_[6] & _0290_[7];
    _0037_ = _0036_ | _0292_[7];
    _0038_ = _0292_[5] & ~(_0034_);
    _0039_ = _0038_ | _0037_;
    _0040_ = _0035_ & ~(_0039_);
    _0050_ = _0049_ & ~(_0039_);
    _0300_[16] = b4_ff3[15] & a4_ff3[15];
    _0290_[8] = b2_ff1[7] ^ a2_ff1[7];
    _0292_[8] = b2_ff1[7] & a2_ff1[7];
    _0292_[9] = b2_ff1[8] & a2_ff1[8];
    _0026_ = ~_0292_[9];
    _0290_[9] = b2_ff1[8] ^ a2_ff1[8];
    _0027_ = _0292_[8] & _0290_[9];
    _0028_ = _0026_ & ~(_0027_);
    _0054_ = ~_0290_[9];
    _0290_[10] = b2_ff1[9] ^ a2_ff1[9];
    _0292_[10] = b2_ff1[9] & a2_ff1[9];
    _0292_[11] = b2_ff1[10] & a2_ff1[10];
    _0290_[11] = b2_ff1[10] ^ a2_ff1[10];
    _0030_ = _0292_[10] & _0290_[11];
    _0031_ = _0030_ | _0292_[11];
    _0025_ = ~(_0290_[11] & _0290_[10]);
    _0029_ = _0028_ | _0025_;
    _0032_ = _0029_ & ~(_0031_);
    _0055_ = _0025_ | _0054_;
    _0292_[12] = b2_ff1[11] & a2_ff1[11];
    _0290_[12] = b2_ff1[11] ^ a2_ff1[11];
    _0298_[16] = b4_ff3[15] ^ a4_ff3[15];
    _0290_[13] = b2_ff1[12] ^ a2_ff1[12];
    _0018_ = _0292_[12] & _0290_[13];
    _0024_ = _0290_[13] & _0290_[12];
    _0011_ = _0292_[12] | _0290_[13];
    _0292_[13] = b2_ff1[12] & a2_ff1[12];
    _0019_ = ~(_0018_ | _0292_[13]);
    _0292_[14] = b2_ff1[13] & a2_ff1[13];
    _0290_[14] = b2_ff1[13] ^ a2_ff1[13];
    _0290_[15] = b2_ff1[14] ^ a2_ff1[14];
    _0017_ = _0290_[15] & _0290_[14];
    _0020_ = _0019_ | ~(_0017_);
    _0021_ = _0292_[14] & _0290_[15];
    _0292_[15] = b2_ff1[14] & a2_ff1[14];
    _0022_ = _0021_ | _0292_[15];
    _0023_ = _0020_ & ~(_0022_);
    _0294_[1] = b3_ff2[0] ^ a3_ff2[0];
    _0063_ = c2 & _0294_[1];
    _0295_[1] = c2 ^ _0294_[1];
    _0296_[1] = b3_ff2[0] & a3_ff2[0];
    _0107_ = ~(_0063_ | _0296_[1]);
    _0294_[2] = b3_ff2[1] ^ a3_ff2[1];
    _0106_ = ~_0294_[2];
    _0108_ = _0107_ | _0106_;
    _0295_[2] = _0107_ ^ _0106_;
    _0296_[2] = b3_ff2[1] & a3_ff2[1];
    _0109_ = _0108_ & ~(_0296_[2]);
    _0290_[16] = b2_ff1[15] ^ a2_ff1[15];
    _0296_[3] = b3_ff2[2] & a3_ff2[2];
    _0294_[3] = b3_ff2[2] ^ a3_ff2[2];
    _0105_ = ~_0294_[3];
    _0110_ = _0109_ | _0105_;
    _0111_ = _0110_ & ~(_0296_[3]);
    _0295_[3] = _0109_ ^ _0105_;
    _0294_[4] = b3_ff2[3] ^ a3_ff2[3];
    _0112_ = _0294_[4] & ~(_0111_);
    _0295_[4] = ~(_0111_ ^ _0294_[4]);
    _0296_[4] = b3_ff2[3] & a3_ff2[3];
    _0113_ = ~_0296_[4];
    _0064_ = _0113_ & ~(_0112_);
    _0296_[5] = b3_ff2[4] & a3_ff2[4];
    _0294_[5] = b3_ff2[4] ^ a3_ff2[4];
    _0097_ = ~_0294_[5];
    _0295_[5] = _0064_ ^ _0097_;
    _0065_ = _0064_ | _0097_;
    _0066_ = _0065_ & ~(_0296_[5]);
    _0294_[6] = b3_ff2[5] ^ a3_ff2[5];
    _0295_[6] = ~(_0066_ ^ _0294_[6]);
    _0067_ = _0294_[6] & ~(_0066_);
    _0296_[6] = b3_ff2[5] & a3_ff2[5];
    _0068_ = _0067_ | _0296_[6];
    _0294_[7] = b3_ff2[6] ^ a3_ff2[6];
    _0098_ = ~(_0294_[7] & _0294_[6]);
    _0099_ = _0098_ | _0097_;
    _0100_ = _0296_[6] & _0294_[7];
    _0102_ = _0296_[5] & ~(_0098_);
    _0295_[7] = _0068_ ^ _0294_[7];
    _0296_[7] = b3_ff2[6] & a3_ff2[6];
    _0101_ = _0100_ | _0296_[7];
    _0103_ = _0102_ | _0101_;
    _0104_ = _0099_ & ~(_0103_);
    _0114_ = _0113_ & ~(_0103_);
    _0115_ = _0114_ & ~(_0112_);
    _0116_ = _0115_ | _0104_;
    _0292_[16] = b2_ff1[15] & a2_ff1[15];
    _0294_[8] = b3_ff2[7] ^ a3_ff2[7];
    _0117_ = _0294_[8] & ~(_0116_);
    _0295_[8] = ~(_0116_ ^ _0294_[8]);
    _0296_[8] = b3_ff2[7] & a3_ff2[7];
    _0069_ = ~(_0117_ | _0296_[8]);
    _0296_[9] = b3_ff2[8] & a3_ff2[8];
    _0090_ = ~_0296_[9];
    _0294_[9] = b3_ff2[8] ^ a3_ff2[8];
    _0091_ = _0296_[8] & _0294_[9];
    _0092_ = _0090_ & ~(_0091_);
    _0118_ = ~_0294_[9];
    _0295_[9] = _0069_ ^ _0118_;
    _0070_ = _0294_[9] & ~(_0069_);
    _0071_ = _0090_ & ~(_0070_);
    _0294_[10] = b3_ff2[9] ^ a3_ff2[9];
    _0295_[10] = ~(_0071_ ^ _0294_[10]);
    _0072_ = _0294_[10] & ~(_0071_);
    _0296_[10] = b3_ff2[9] & a3_ff2[9];
    _0073_ = _0072_ | _0296_[10];
    _0296_[11] = b3_ff2[10] & a3_ff2[10];
    _0294_[11] = b3_ff2[10] ^ a3_ff2[10];
    _0094_ = _0296_[10] & _0294_[11];
    _0095_ = _0094_ | _0296_[11];
    _0295_[11] = _0073_ ^ _0294_[11];
    _0089_ = ~(_0294_[11] & _0294_[10]);
    _0093_ = _0092_ | _0089_;
    _0096_ = _0093_ & ~(_0095_);
    _0119_ = _0089_ | _0118_;
    _0120_ = _0117_ & ~(_0119_);
    _0121_ = _0096_ & ~(_0120_);
    _0294_[12] = b3_ff2[11] ^ a3_ff2[11];
    _0295_[12] = ~(_0121_ ^ _0294_[12]);
    _0074_ = _0294_[12] & ~(_0121_);
    _0296_[12] = b3_ff2[11] & a3_ff2[11];
    _0290_[1] = b2_ff1[0] ^ a2_ff1[0];
    _0062_ = c1 & _0290_[1];
    _0291_[1] = c1 ^ _0290_[1];
    _0294_[13] = b3_ff2[12] ^ a3_ff2[12];
    _0082_ = _0296_[12] & _0294_[13];
    _0088_ = _0294_[13] & _0294_[12];
    _0122_ = _0088_ & ~(_0121_);
    _0075_ = _0296_[12] | _0294_[13];
    _0076_ = _0075_ | _0074_;
    _0077_ = _0122_ | _0082_;
    _0295_[13] = _0076_ & ~(_0077_);
    _0296_[13] = b3_ff2[12] & a3_ff2[12];
    _0083_ = ~(_0082_ | _0296_[13]);
    _0078_ = _0083_ & ~(_0122_);
    _0294_[14] = b3_ff2[13] ^ a3_ff2[13];
    _0295_[14] = ~(_0078_ ^ _0294_[14]);
    _0079_ = _0294_[14] & ~(_0078_);
    _0296_[14] = b3_ff2[13] & a3_ff2[13];
    _0080_ = _0079_ | _0296_[14];
    _0296_[15] = b3_ff2[14] & a3_ff2[14];
    _0294_[15] = b3_ff2[14] ^ a3_ff2[14];
    _0081_ = _0294_[15] & _0294_[14];
    _0084_ = _0083_ | ~(_0081_);
    _0085_ = _0296_[14] & _0294_[15];
    _0123_ = _0122_ & _0081_;
    _0086_ = _0085_ | _0296_[15];
    _0087_ = _0084_ & ~(_0086_);
    _0124_ = _0087_ & ~(_0123_);
    _0125_ = _0294_[16] & ~(_0124_);
    _0293_[16] = _0125_ | _0296_[16];
    _0295_[16] = ~(_0124_ ^ _0294_[16]);
    _0295_[15] = _0080_ ^ _0294_[15];
    _0298_[1] = b4_ff3[0] ^ a4_ff3[0];
    _0126_ = c3 & _0298_[1];
    _0299_[1] = c3 ^ _0298_[1];
    _0300_[1] = b4_ff3[0] & a4_ff3[0];
    _0169_ = ~(_0126_ | _0300_[1]);
    _0300_[2] = b4_ff3[1] & a4_ff3[1];
    _0298_[2] = b4_ff3[1] ^ a4_ff3[1];
    _0168_ = ~_0298_[2];
    _0170_ = _0169_ | _0168_;
    _0171_ = _0170_ & ~(_0300_[2]);
    _0299_[2] = _0169_ ^ _0168_;
    _0292_[1] = b2_ff1[0] & a2_ff1[0];
    _0043_ = ~(_0062_ | _0292_[1]);
    _0300_[3] = b4_ff3[2] & a4_ff3[2];
    _0298_[3] = b4_ff3[2] ^ a4_ff3[2];
    _0167_ = ~_0298_[3];
    _0172_ = _0171_ | _0167_;
    _0173_ = _0172_ & ~(_0300_[3]);
    _0299_[3] = _0171_ ^ _0167_;
    _0300_[4] = b4_ff3[3] & a4_ff3[3];
    _0175_ = ~_0300_[4];
    _0298_[4] = b4_ff3[3] ^ a4_ff3[3];
    _0174_ = _0298_[4] & ~(_0173_);
    _0299_[4] = ~(_0173_ ^ _0298_[4]);
    _0188_ = _0175_ & ~(_0174_);
    _0300_[5] = b4_ff3[4] & a4_ff3[4];
    _0298_[5] = b4_ff3[4] ^ a4_ff3[4];
    _0159_ = ~_0298_[5];
    _0299_[5] = _0188_ ^ _0159_;
    _0127_ = _0188_ | _0159_;
    _0128_ = _0127_ & ~(_0300_[5]);
    _0298_[6] = b4_ff3[5] ^ a4_ff3[5];
    _0299_[6] = ~(_0128_ ^ _0298_[6]);
    _0129_ = _0298_[6] & ~(_0128_);
    _0300_[6] = b4_ff3[5] & a4_ff3[5];
    _0130_ = _0129_ | _0300_[6];
    _0300_[7] = b4_ff3[6] & a4_ff3[6];
    _0298_[7] = b4_ff3[6] ^ a4_ff3[6];
    _0160_ = ~(_0298_[7] & _0298_[6]);
    _0161_ = _0160_ | _0159_;
    _0162_ = _0300_[6] & _0298_[7];
    _0163_ = _0162_ | _0300_[7];
    _0164_ = _0300_[5] & ~(_0160_);
    _0165_ = _0164_ | _0163_;
    _0166_ = _0161_ & ~(_0165_);
    _0176_ = _0175_ & ~(_0165_);
    _0177_ = _0176_ & ~(_0174_);
    _0178_ = _0177_ | _0166_;
    _0299_[7] = _0130_ ^ _0298_[7];
    _0290_[2] = b2_ff1[1] ^ a2_ff1[1];
    _0042_ = ~_0290_[2];
    _0044_ = _0043_ | _0042_;
    _0291_[2] = _0043_ ^ _0042_;
    _0298_[8] = b4_ff3[7] ^ a4_ff3[7];
    _0179_ = _0298_[8] & ~(_0178_);
    _0299_[8] = ~(_0178_ ^ _0298_[8]);
    _0300_[8] = b4_ff3[7] & a4_ff3[7];
    _0131_ = ~(_0179_ | _0300_[8]);
    _0300_[9] = b4_ff3[8] & a4_ff3[8];
    _0152_ = ~_0300_[9];
    _0298_[9] = b4_ff3[8] ^ a4_ff3[8];
    _0153_ = _0300_[8] & _0298_[9];
    _0154_ = _0152_ & ~(_0153_);
    _0180_ = ~_0298_[9];
    _0299_[9] = _0131_ ^ _0180_;
    _0132_ = _0298_[9] & ~(_0131_);
    _0133_ = _0152_ & ~(_0132_);
    _0298_[10] = b4_ff3[9] ^ a4_ff3[9];
    _0299_[10] = ~(_0133_ ^ _0298_[10]);
    _0134_ = _0298_[10] & ~(_0133_);
    _0300_[10] = b4_ff3[9] & a4_ff3[9];
    _0135_ = _0134_ | _0300_[10];
    _0298_[11] = b4_ff3[10] ^ a4_ff3[10];
    _0156_ = _0300_[10] & _0298_[11];
    _0299_[11] = _0135_ ^ _0298_[11];
    _0151_ = ~(_0298_[11] & _0298_[10]);
    _0155_ = _0154_ | _0151_;
    _0181_ = _0151_ | _0180_;
    _0182_ = _0179_ & ~(_0181_);
    _0300_[11] = b4_ff3[10] & a4_ff3[10];
    _0157_ = _0156_ | _0300_[11];
    _0158_ = _0155_ & ~(_0157_);
    _0183_ = _0158_ & ~(_0182_);
    _0300_[12] = b4_ff3[11] & a4_ff3[11];
    _0298_[12] = b4_ff3[11] ^ a4_ff3[11];
    _0299_[12] = ~(_0183_ ^ _0298_[12]);
    _0136_ = _0298_[12] & ~(_0183_);
    _0292_[2] = b2_ff1[1] & a2_ff1[1];
    _0045_ = _0044_ & ~(_0292_[2]);
    _0046_ = _0045_ | _0041_;
    _0047_ = _0046_ & ~(_0292_[3]);
    _0048_ = _0290_[4] & ~(_0047_);
    _0051_ = _0050_ & ~(_0048_);
    _0052_ = _0051_ | _0040_;
    _0053_ = _0290_[8] & ~(_0052_);
    _0056_ = _0053_ & ~(_0055_);
    _0057_ = _0032_ & ~(_0056_);
    _0058_ = _0024_ & ~(_0057_);
    _0059_ = _0058_ & _0017_;
    _0060_ = _0023_ & ~(_0059_);
    _0291_[16] = ~(_0060_ ^ _0290_[16]);
    _0061_ = _0290_[16] & ~(_0060_);
    _0289_[16] = _0061_ | _0292_[16];
    _0291_[3] = _0045_ ^ _0041_;
    _0291_[4] = ~(_0047_ ^ _0290_[4]);
    _0000_ = _0049_ & ~(_0048_);
    _0291_[5] = _0000_ ^ _0033_;
    _0001_ = _0000_ | _0033_;
    _0002_ = _0001_ & ~(_0292_[5]);
    _0291_[6] = ~(_0002_ ^ _0290_[6]);
    _0003_ = _0290_[6] & ~(_0002_);
    _0004_ = _0003_ | _0292_[6];
    _0291_[7] = _0004_ ^ _0290_[7];
    _0291_[8] = ~(_0052_ ^ _0290_[8]);
    _0005_ = ~(_0053_ | _0292_[8]);
    _0291_[9] = _0005_ ^ _0054_;
    _0006_ = _0290_[9] & ~(_0005_);
    _0007_ = _0026_ & ~(_0006_);
    _0291_[10] = ~(_0007_ ^ _0290_[10]);
    _0008_ = _0290_[10] & ~(_0007_);
    _0009_ = _0008_ | _0292_[10];
    _0291_[11] = _0009_ ^ _0290_[11];
    _0291_[12] = ~(_0057_ ^ _0290_[12]);
    _0010_ = _0290_[12] & ~(_0057_);
    _0012_ = _0011_ | _0010_;
    _0013_ = _0058_ | _0018_;
    _0291_[13] = _0012_ & ~(_0013_);
    _0014_ = _0019_ & ~(_0058_);
    _0291_[14] = ~(_0014_ ^ _0290_[14]);
    _0015_ = _0290_[14] & ~(_0014_);
    _0016_ = _0015_ | _0292_[14];
    _0291_[15] = _0016_ ^ _0290_[15];
    _0300_[13] = b4_ff3[12] & a4_ff3[12];
    _0298_[13] = b4_ff3[12] ^ a4_ff3[12];
    _0144_ = _0300_[12] & _0298_[13];
    _0145_ = ~(_0144_ | _0300_[13]);
    _0137_ = _0300_[12] | _0298_[13];
    _0150_ = _0298_[13] & _0298_[12];
    _0184_ = _0150_ & ~(_0183_);
    _0138_ = _0137_ | _0136_;
    _0139_ = _0184_ | _0144_;
    _0299_[13] = _0138_ & ~(_0139_);
    _0140_ = _0145_ & ~(_0184_);
    _0298_[14] = b4_ff3[13] ^ a4_ff3[13];
    _0299_[14] = ~(_0140_ ^ _0298_[14]);
    _0141_ = _0298_[14] & ~(_0140_);
    _0300_[14] = b4_ff3[13] & a4_ff3[13];
    _0142_ = _0141_ | _0300_[14];
    _0298_[15] = b4_ff3[14] ^ a4_ff3[14];
    _0143_ = _0298_[15] & _0298_[14];
    _0146_ = _0145_ | ~(_0143_);
    _0147_ = _0300_[14] & _0298_[15];
    _0185_ = _0184_ & _0143_;
    _0299_[15] = _0142_ ^ _0298_[15];
    _0300_[15] = b4_ff3[14] & a4_ff3[14];
    _0148_ = _0147_ | _0300_[15];
    _0149_ = _0146_ & ~(_0148_);
    _0186_ = _0149_ & ~(_0185_);
    _0187_ = _0298_[16] & ~(_0186_);
    _0297_[16] = _0187_ | _0300_[16];
    _0299_[16] = ~(_0186_ ^ _0298_[16]);
    rtlopt_78ddd3f77dac_port_result[48] = \result_reg[48] ;
    rtlopt_78ddd3f77dac_port_result[49] = \result_reg[49] ;
    rtlopt_78ddd3f77dac_port_result[50] = \result_reg[50] ;
    rtlopt_78ddd3f77dac_port_result[51] = \result_reg[51] ;
    rtlopt_78ddd3f77dac_port_result[52] = \result_reg[52] ;
    rtlopt_78ddd3f77dac_port_result[53] = \result_reg[53] ;
    rtlopt_78ddd3f77dac_port_result[54] = \result_reg[54] ;
    rtlopt_78ddd3f77dac_port_result[55] = \result_reg[55] ;
    rtlopt_78ddd3f77dac_port_result[56] = \result_reg[56] ;
    rtlopt_78ddd3f77dac_port_result[57] = \result_reg[57] ;
    rtlopt_78ddd3f77dac_port_result[58] = \result_reg[58] ;
    rtlopt_78ddd3f77dac_port_result[59] = \result_reg[59] ;
    rtlopt_78ddd3f77dac_port_result[60] = \result_reg[60] ;
    rtlopt_78ddd3f77dac_port_result[61] = \result_reg[61] ;
    rtlopt_78ddd3f77dac_port_result[62] = \result_reg[62] ;
    rtlopt_78ddd3f77dac_port_result[63] = \result_reg[63] ;
    rtlopt_78ddd3f77dac_port_result[0] = \result_reg[0] ;
    rtlopt_78ddd3f77dac_port_result[1] = \result_reg[1] ;
    rtlopt_78ddd3f77dac_port_result[2] = \result_reg[2] ;
    rtlopt_78ddd3f77dac_port_result[3] = \result_reg[3] ;
    rtlopt_78ddd3f77dac_port_result[4] = \result_reg[4] ;
    rtlopt_78ddd3f77dac_port_result[5] = \result_reg[5] ;
    rtlopt_78ddd3f77dac_port_result[6] = \result_reg[6] ;
    rtlopt_78ddd3f77dac_port_result[7] = \result_reg[7] ;
    rtlopt_78ddd3f77dac_port_result[8] = \result_reg[8] ;
    rtlopt_78ddd3f77dac_port_result[9] = \result_reg[9] ;
    rtlopt_78ddd3f77dac_port_result[10] = \result_reg[10] ;
    rtlopt_78ddd3f77dac_port_result[11] = \result_reg[11] ;
    rtlopt_78ddd3f77dac_port_result[12] = \result_reg[12] ;
    rtlopt_78ddd3f77dac_port_result[13] = \result_reg[13] ;
    rtlopt_78ddd3f77dac_port_result[14] = \result_reg[14] ;
    rtlopt_78ddd3f77dac_port_result[15] = \result_reg[15] ;
    rtlopt_78ddd3f77dac_port_result[16] = \result_reg[16] ;
    rtlopt_78ddd3f77dac_port_result[17] = \result_reg[17] ;
    rtlopt_78ddd3f77dac_port_result[18] = \result_reg[18] ;
    rtlopt_78ddd3f77dac_port_result[19] = \result_reg[19] ;
    rtlopt_78ddd3f77dac_port_result[20] = \result_reg[20] ;
    rtlopt_78ddd3f77dac_port_result[21] = \result_reg[21] ;
    rtlopt_78ddd3f77dac_port_result[22] = \result_reg[22] ;
    rtlopt_78ddd3f77dac_port_result[23] = \result_reg[23] ;
    rtlopt_78ddd3f77dac_port_result[24] = \result_reg[24] ;
    rtlopt_78ddd3f77dac_port_result[25] = \result_reg[25] ;
    rtlopt_78ddd3f77dac_port_result[26] = \result_reg[26] ;
    rtlopt_78ddd3f77dac_port_result[27] = \result_reg[27] ;
    rtlopt_78ddd3f77dac_port_result[28] = \result_reg[28] ;
    rtlopt_78ddd3f77dac_port_result[29] = \result_reg[29] ;
    rtlopt_78ddd3f77dac_port_result[30] = \result_reg[30] ;
    rtlopt_78ddd3f77dac_port_result[31] = \result_reg[31] ;
    rtlopt_78ddd3f77dac_port_result[32] = \result_reg[32] ;
    rtlopt_78ddd3f77dac_port_result[33] = \result_reg[33] ;
    rtlopt_78ddd3f77dac_port_result[34] = \result_reg[34] ;
    rtlopt_78ddd3f77dac_port_result[35] = \result_reg[35] ;
    rtlopt_78ddd3f77dac_port_result[36] = \result_reg[36] ;
    rtlopt_78ddd3f77dac_port_result[37] = \result_reg[37] ;
    rtlopt_78ddd3f77dac_port_result[38] = \result_reg[38] ;
    rtlopt_78ddd3f77dac_port_result[39] = \result_reg[39] ;
    rtlopt_78ddd3f77dac_port_result[40] = \result_reg[40] ;
    rtlopt_78ddd3f77dac_port_result[41] = \result_reg[41] ;
    rtlopt_78ddd3f77dac_port_result[42] = \result_reg[42] ;
    rtlopt_78ddd3f77dac_port_result[43] = \result_reg[43] ;
    rtlopt_78ddd3f77dac_port_result[44] = \result_reg[44] ;
    rtlopt_78ddd3f77dac_port_result[45] = \result_reg[45] ;
    rtlopt_78ddd3f77dac_port_result[46] = \result_reg[46] ;
    rtlopt_78ddd3f77dac_port_result[47] = \result_reg[47] ;
    { _0292_[17], _0292_[0] } = { 1'h0, c1 };
    { _0296_[17], _0296_[0] } = { 1'h0, c2 };
    { _0299_[17], _0299_[0] } = { _0297_[16], _0298_[0] };
    { _0297_[17], _0297_[0] } = { 1'h0, c3 };
    _0298_[17] = 1'h0;
    { _0300_[17], _0300_[0] } = { 1'h0, c3 };
    { _0295_[17], _0295_[0] } = { _0293_[16], _0294_[0] };
    { _0293_[17], _0293_[0] } = { 1'h0, c2 };
    _0294_[17] = 1'h0;
    { _0291_[17], _0291_[0] } = { _0289_[16], _0290_[0] };
    { _0289_[17], _0289_[0] } = { 1'h0, c1 };
    _0290_[17] = 1'h0;
    { _0288_[16], _0288_[0] } = { _0286_[15], _0287_[0] };
    _0286_[16] = 1'h0;
    _0287_[16] = 1'h0;
    rtlopt_78ddd3f77dac_port_result[64] = c4;
  end

  end else begin : rtlopt_original_config
    rtlopt_78ddd3f77dac_original #(.DATA_WIDTH(DATA_WIDTH), .STG_WIDTH(STG_WIDTH)) impl (.clk(clk), .rst_n(rst_n), .i_en(i_en), .adda(adda), .addb(addb), .result(result), .o_en(o_en));
  end
endgenerate
endmodule
