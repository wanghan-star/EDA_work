"""Post-freeze N, P, Q, R and S suites. Generate input designs only, without solution RTL."""
from pathlib import Path
import argparse
from generate_scaled import SIZES


def bubble_filter():
    yield """module bubble_filter(input clk, rst, valid,
    input [23:0] code, output reg [23:0] clean,
    output reg corrected, done);
  wire [23:0] filtered;
  wire [25:0] extended = {1'b0,code,1'b1};"""
    for i in range(24):
        yield f"""  assign filtered[{i}] =
    (extended[{i}] & extended[{i+1}]) |
    (extended[{i+1}] & extended[{i+2}]) |
    (extended[{i}] & extended[{i+2}]);"""
    yield """  always @(posedge clk) begin
    if (rst) begin
      clean <= 0;
      corrected <= 0;
      done <= 0;
    end else begin
      done <= valid;
      if (valid) begin
        clean <= filtered;
        corrected <= filtered != code;
      end
    end
  end
endmodule"""


def histogram():
    yield """module histogram(input clk, rst, clear, valid,
    input [3:0] bin, read_bin, input [7:0] amount,
    output reg [7:0] count, output reg overflow, done);
  reg [7:0] hist [0:15];
  always @(posedge clk) begin
    if (rst || clear) begin
      count <= 0;
      done <= 0;
      overflow <= 0;"""
    for i in range(16):
        yield f"      hist[{i}] <= 0;"
    yield """    end else begin
      count <= hist[read_bin];
      done <= valid;
      overflow <= 0;"""
    for i in range(16):
        yield f"""      if (valid && bin == {i}) begin
        if (hist[{i}] > 255 - amount) begin
          overflow <= 1;
          hist[{i}] <= 255;
        end else begin
          hist[{i}] <= hist[{i}] + amount;
        end
      end"""
    yield """    end
  end
endmodule"""


def deviation():
    yield "module deviation(input clk, rst, valid, input [7:0] center,"
    for i in range(16):
        yield f"    input [7:0] x{i},"
    yield """    output reg [11:0] score);
  reg [11:0] total;"""
    for i in range(16):
        yield f"  reg [7:0] dist_{i};"
    yield """  always @* begin
    total = 0;"""
    for i in range(16):
        yield f"""    if (x{i} > center) begin
      dist_{i} = x{i} - center;
    end else begin
      dist_{i} = center - x{i};
    end
    if (dist_{i} > 63)
      total = total + 63;
    else
      total = total + dist_{i};"""
    yield """  end
  always @(posedge clk) begin
    if (rst) score <= 0;
    else if (valid) score <= total;
  end
endmodule"""


def oldest():
    yield """module oldest(input clk, rst, advance, accept,
    input [15:0] request, output reg [3:0] grant,
    output reg valid, output reg [7:0] age);
  reg [7:0] wait_time [0:15];
  always @* begin
    valid = 0;
    grant = 0;
    age = 0;"""
    for i in range(16):
        yield f"""    if (request[{i}]) begin
      if (!valid || wait_time[{i}] > age) begin
        age = wait_time[{i}];
        grant = {i};
        valid = 1;
      end
    end"""
    yield """  end
  always @(posedge clk) begin"""
    for i in range(16):
        yield f"""    if (rst || !request[{i}] ||
        (accept && valid && grant == {i})) begin
      wait_time[{i}] <= 0;
    end else if (advance) begin
      if (wait_time[{i}] != 255)
        wait_time[{i}] <= wait_time[{i}] + 1;
    end"""
    yield """  end
endmodule"""


def blend():
    yield """module blend(input clk, rst, valid, input [63:0] a, b,
    input [7:0] weight, output reg [63:0] pixels);
  always @(posedge clk) begin
    if (rst) pixels <= 0;
    else if (valid) begin"""
    for i in range(8):
        yield f"""      begin : component{i}
        reg [15:0] first;
        reg [15:0] second;
        reg [16:0] sum;
        first = a[{8*i}+:8] * weight;
        second = b[{8*i}+:8] * (256-weight);
        sum = first
            + second;
        sum = sum + 128;
        pixels[{8*i}+:8] <= sum[15:8];
      end"""
    yield """    end
  end
endmodule"""


def stride():
    yield """module stride(
    input clk, rst, valid, flush,
    input [2:0] channel,
    input [15:0] address,
    output reg [15:0] predicted,
    output reg [2:0] stream,
    output reg confident, done);
  reg [15:0] last [0:7];
  reg [15:0] delta [0:7];
  reg [7:0] seen, trained;
  always @(posedge clk) begin
    if (rst || flush) begin
      seen <= 0;
      trained <= 0;
      predicted <= 0;
      stream <= 0;
      confident <= 0;
      done <= 0;
    end else begin
      done <= valid;
      if (valid) begin
        stream <= channel;"""
    for i in range(8):
        yield f"""        if (channel == {i}) begin
          if (seen[{i}]) begin
            delta[{i}] <= address - last[{i}];
            trained[{i}] <= 1;
            predicted <= address + (address - last[{i}]);
            if (trained[{i}])
              confident <= (address - last[{i}]) == delta[{i}];
            else confident <= 0;
          end else begin
            seen[{i}] <= 1;
            predicted <= address;
            confident <= 0;
          end
          last[{i}] <= address;
        end"""
    yield """      end
    end
  end
endmodule"""


def longest_run():
    yield "module longest_run(input clk, rst, valid,"
    for i in range(16):
        yield f"    input [7:0] sample{i},"
    yield """    output reg [4:0] length, output reg [7:0] symbol);
  reg [4:0] active, best;
  reg [7:0] current, hot;
  always @* begin
    active = 1;
    best = 1;
    current = sample0;
    hot = sample0;"""
    for i in range(1,16):
        yield f"""    if (sample{i} == current)
      active = active + 1;
    else begin
      current = sample{i};
      active = 1;
    end
    if (active > best) begin
      best = active;
      hot = current;
    end"""
    yield """  end
  always @(posedge clk) begin
    if (rst) begin
      length <= 0;
      symbol <= 0;
    end else if (valid) begin
      length <= best;
      symbol <= hot;
    end
  end
endmodule"""


def predictor():
    yield """module predictor(input clk, rst, update, taken,
    input [4:0] fetch_id, retire_id,
    output reg prediction, strong_vote);
  reg [1:0] history [0:31];
  always @(posedge clk) begin
    if (rst) begin
      prediction <= 0;
      strong_vote <= 0;"""
    for i in range(32):
        yield f"      history[{i}] <= 1;"
    yield """    end else begin
      prediction <= history[fetch_id][1];
      strong_vote <= (history[fetch_id]==0 || history[fetch_id]==3);"""
    for i in range(32):
        yield f"""      if (update && retire_id == {i}) begin
        if (taken && history[{i}] < 3)
          history[{i}] <= history[{i}] + 1;
        else if (!taken && history[{i}] > 0)
          history[{i}] <= history[{i}] - 1;
      end"""
    yield """    end
  end
endmodule"""


def sign_span():
    yield """module sign_span(input clk, rst, valid, input [31:0] data,
    output reg [4:0] shift, output reg constant, done);
  reg [4:0] redundant;
  always @* begin
    redundant = 31;"""
    for i in range(31):
        yield f"""    if (data[{i}] != data[31]) begin
      redundant = {30-i};
    end"""
    yield """  end
  always @(posedge clk) begin
    if (rst) begin shift <= 0; constant <= 0; done <= 0; end
    else begin
      done <= valid;
      if (valid) begin
        shift <= redundant;
        constant <= redundant == 31;
      end
    end
  end
endmodule"""


def victim_pick():
    yield """module victim_pick(input clk, rst, valid, input [15:0] busy, present,
    input [95:0] cost, output reg [3:0] index, output reg found, replace_line, done);
  reg [6:0] best;
  reg [3:0] slot;
  reg hit;
  always @* begin
    best = 127;
    hit = 0;
    slot = 0;"""
    for i in range(16):
        yield f"""    if (!busy[{i}]) begin
      if (!hit || (present[{i}] ? 7'd1 + cost[{6*i}+:6] : 7'd0)
          < best) begin
        slot = {i};
        best = present[{i}] ?
          7'd1 + cost[{6*i}+:6] : 7'd0;
        hit = 1;
      end
    end"""
    yield """  end
  always @(posedge clk) begin
    if (rst) begin index<=0; found<=0; replace_line<=0; done<=0; end
    else begin
      done<=valid;
      if (valid) begin
        found<=hit;
        index<=slot;
        replace_line<=hit && present[slot];
      end
    end
  end
endmodule"""


def band_count():
    yield "module band_count(input clk, rst, input [7:0] low, high,"
    for i in range(16):
        yield f"    input [7:0] d{i},"
    yield """    output reg [4:0] count);
  reg [4:0] hits;
  always @* begin
    hits = 0;"""
    for i in range(16):
        yield f"""    if (low <= high) begin
      if (d{i} >= low &&
          d{i} <= high)
        hits = hits + 1;
    end else begin
      if (d{i} >= low ||
          d{i} <= high)
        hits = hits + 1;
    end"""
    yield """  end
  always @(posedge clk) begin
    if (rst) count <= 0;
    else count <= hits;
  end
endmodule"""


def fir_bank():
    yield """module fir_bank(input clk, rst, valid, mode, input [191:0] samples,
    output reg signed [19:0] result, output reg done, negative);
  reg signed [19:0] acc;"""
    for i in range(24):
        yield f"""  wire signed [7:0] s{i} =
    samples[{8*i}+:8];"""
    yield """  always @* begin
    acc = 0;"""
    for i in range(24):
        k = min(i,23-i)
        yield f"""    if (mode) begin
      acc = acc +
        s{i} * {k+1};
    end else begin
      acc = acc +
        s{i} * ({2*i-23});
    end"""
    yield """  end
  always @(posedge clk) begin
    if (rst) begin
      result <= 0;
      done <= 0;
      negative <= 0;
    end else begin
      done <= valid;
      if (valid) begin
        result <= acc;
        negative <= acc[19];
      end
    end
  end
endmodule"""


def free_page():
    yield """module free_page(input clk, rst, take, input [31:0] allocated, reserved,
    output reg [5:0] page, output reg grant);
  reg [5:0] chosen;
  always @* begin
    chosen = 32;"""
    for i in reversed(range(32)):
        yield f"""    if (!(allocated[{i}] || reserved[{i}])) begin
      chosen = {i};
    end"""
    yield """  end
  always @(posedge clk) begin
    if (rst) begin page<=32; grant<=0; end
    else begin
      grant <= take && chosen != 32;
      if (take) page <= chosen;
    end
  end
endmodule"""


def irq_dispatch():
    yield """module irq_dispatch(input clk, rst, issue, inhibit,
    input [31:0] pending, mask, privileged, input supervisor,
    output reg [5:0] vector, output reg fired);
  reg [5:0] route;
  always @* begin
    route = 0;"""
    for i in range(32):
        yield f"""    if (pending[{i}] && !mask[{i}] &&
        (supervisor || !privileged[{i}])) begin
      route = {i+1};
    end"""
    yield """  end
  always @(posedge clk) begin
    if (rst) begin
      vector <= 0;
      fired <= 0;
    end else begin
      fired <= issue && !inhibit && route != 0;
      if (issue && !inhibit)
        vector <= route;
    end
  end
endmodule"""


def edge_locator():
    yield """module edge_locator(input clk, rst, valid, input [24:0] samples,
    output reg [4:0] position, output reg found, done);
  reg [4:0] edge_id;
  always @* begin
    edge_id = 31;"""
    for i in range(24):
        yield f"""    if (samples[{i}] != samples[{i+1}]) begin
      edge_id = {i};
    end"""
    yield """  end
  always @(posedge clk) begin
    if (rst) begin
      position <= 31;
      found <= 0;
      done <= 0;
    end else begin
      done <= valid;
      if (valid) begin
        position <= edge_id;
        found <= edge_id != 31;
      end
    end
  end
endmodule"""


def channel_pick():
    yield """module channel_pick(input clk, rst, launch, clear,
    input [31:0] ready, poisoned, enabled, input bypass,
    output reg [5:0] id, output reg accepted);
  reg [5:0] candidate;
  always @* begin
    candidate = 0;"""
    for i in reversed(range(32)):
        yield f"""    if (enabled[{i}] && ready[{i}] &&
        (bypass || !poisoned[{i}])) begin
      candidate = {i+1};
    end"""
    yield """  end
  always @(posedge clk) begin
    if (rst) begin
      id <= 0;
      accepted <= 0;
    end else if (clear) begin
      accepted <= 0;
    end else begin
      accepted <= launch && candidate != 0;
      if (launch)
        id <= candidate;
    end
  end
endmodule"""


GROUPS = {"N": (bubble_filter, histogram, deviation, oldest),
          "P": (blend, stride, longest_run, predictor),
          "Q": (sign_span, victim_pick, band_count, fir_bank),
          "R": (free_page, irq_dispatch),
          "S": (edge_locator, channel_pick)}


def designs(group):
    for fn, (lines, ports) in zip(GROUPS[group], SIZES):
        rows = "\n".join(fn()).splitlines()
        # Only reflow adjacent source lines. No blank lines or dummy logic.
        while len(rows) > lines:
            i = min(range(1,len(rows)-1),key=lambda i:len(rows[i])+len(rows[i+1]))
            rows[i:i+2] = [rows[i]+" "+rows[i+1].strip()]
        if len(rows) != lines:
            raise ValueError((fn.__name__,len(rows),lines))
        yield fn.__name__, "\n".join(rows)+"\n", ports


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    args = parser.parse_args()
    for group in GROUPS:
        for name, rtl, _ in designs(group):
            path = args.directory/group/name/"rtl.v"
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(rtl,encoding="utf8")
