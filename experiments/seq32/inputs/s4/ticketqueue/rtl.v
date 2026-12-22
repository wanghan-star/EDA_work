module ticketqueue(
    input clk,
    input rst,
    input [11:0] req,
    input accept,
    input hold,
    input clear,
    output reg [11:0] grant,
    output reg valid
);
reg [4:0] age0;
reg [4:0] age1;
reg [4:0] age2;
reg [4:0] age3;
reg [4:0] age4;
reg [4:0] age5;
reg [4:0] age6;
reg [4:0] age7;
reg [4:0] age8;
reg [4:0] age9;
reg [4:0] age10;
reg [4:0] age11;
reg [4:0] oldest;
reg found;
reg [11:0] chosen;
always @* begin
    oldest = 0;
    found = 0;
    chosen = 0;
    if (req[0] && (!found || age0 > oldest)) begin
        found = 1;
        oldest = age0;
        chosen = 12'd1;
    end
    if (req[1] && (!found || age1 > oldest)) begin
        found = 1;
        oldest = age1;
        chosen = 12'd2;
    end
    if (req[2] && (!found || age2 > oldest)) begin
        found = 1;
        oldest = age2;
        chosen = 12'd4;
    end
    if (req[3] && (!found || age3 > oldest))
    begin
        found = 1;
        oldest = age3;
        chosen = 12'd8;
    end
    if (req[4] && (!found || age4 > oldest))
    begin
        found = 1;
        oldest = age4;
        chosen = 12'd16;
    end
    if (req[5] && (!found || age5 > oldest))
    begin
        found = 1;
        oldest = age5;
        chosen = 12'd32;
    end
    if (req[6] && (!found || age6 > oldest))
    begin
        found = 1;
        oldest = age6;
        chosen = 12'd64;
    end
    if (req[7] && (!found || age7 > oldest))
    begin
        found = 1;
        oldest = age7;
        chosen = 12'd128;
    end
    if (req[8] && (!found || age8 > oldest))
    begin
        found = 1;
        oldest = age8;
        chosen = 12'd256;
    end
    if (req[9] && (!found || age9 > oldest))
    begin
        found = 1;
        oldest = age9;
        chosen = 12'd512;
    end
    if (req[10] && (!found || age10 > oldest))
    begin
        found = 1;
        oldest = age10;
        chosen = 12'd1024;
    end
    if (req[11] && (!found || age11 > oldest))
    begin
        found = 1;
        oldest = age11;
        chosen = 12'd2048;
    end
end
always @(posedge clk) begin
    if (rst) begin
        valid <= 0;
        grant <= 0;
        age0 <= 0;
        age1 <= 0;
        age2 <= 0;
        age3 <= 0;
        age4 <= 0;
        age5 <= 0;
        age6 <= 0;
        age7 <= 0;
        age8 <= 0;
        age9 <= 0;
        age10 <= 0;
        age11 <= 0;
    end else begin
        if (clear) begin
            valid <= 0;
            grant <= 0;
            age0 <= 0;
            age1 <= 0;
            age2 <= 0;
            age3 <= 0;
            age4 <= 0;
            age5 <= 0;
            age6 <= 0;
            age7 <= 0;
            age8 <= 0;
            age9 <= 0;
            age10 <= 0;
            age11 <= 0;
        end else if (!hold) begin
            valid <= found;
            grant <= chosen;
            if (!req[0]) begin
                age0 <= 0;
            end else if (accept && chosen[0])
            begin
                age0 <= 0;
            end else if (age0 < 31) begin
                age0 <= age0 + 1;
            end
            if (!req[1]) begin
                age1 <= 0;
            end else if (accept && chosen[1])
            begin
                age1 <= 0;
            end else if (age1 < 31) begin
                age1 <= age1 + 1;
            end
            if (!req[2]) begin
                age2 <= 0;
            end else if (accept && chosen[2])
            begin
                age2 <= 0;
            end else if (age2 < 31) begin
                age2 <= age2 + 1;
            end
            if (!req[3]) begin
                age3 <= 0;
            end else if (accept && chosen[3])
            begin
                age3 <= 0;
            end else if (age3 < 31) begin
                age3 <= age3 + 1;
            end
            if (!req[4]) begin
                age4 <= 0;
            end else if (accept && chosen[4])
            begin
                age4 <= 0;
            end else if (age4 < 31) begin
                age4 <= age4 + 1;
            end
            if (!req[5]) begin
                age5 <= 0;
            end else if (accept && chosen[5])
            begin
                age5 <= 0;
            end else if (age5 < 31) begin
                age5 <= age5 + 1;
            end
            if (!req[6]) begin
                age6 <= 0;
            end else if (accept && chosen[6])
            begin
                age6 <= 0;
            end else if (age6 < 31) begin
                age6 <= age6 + 1;
            end
            if (!req[7]) begin
                age7 <= 0;
            end else if (accept && chosen[7])
            begin
                age7 <= 0;
            end else if (age7 < 31) begin
                age7 <= age7 + 1;
            end
            if (!req[8]) begin
                age8 <= 0;
            end else if (accept && chosen[8])
            begin
                age8 <= 0;
            end else if (age8 < 31) begin
                age8 <= age8 + 1;
            end
            if (!req[9]) begin
                age9 <= 0;
            end else if (accept && chosen[9])
            begin
                age9 <= 0;
            end else if (age9 < 31) begin
                age9 <= age9 + 1;
            end
            if (!req[10]) begin
                age10 <= 0;
            end else if (accept && chosen[10])
            begin
                age10 <= 0;
            end else if (age10 < 31) begin
                age10 <= age10 + 1;
            end
            if (!req[11]) begin
                age11 <= 0;
            end else if (accept && chosen[11])
            begin
                age11 <= 0;
            end else if (age11 < 31) begin
                age11 <= age11 + 1;
            end
        end
    end
end
endmodule
