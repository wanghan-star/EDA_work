"""The public and generalization paths must remain disjoint."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src"))
from rtl_opt_agent.skills.patterns import RULES, public_id, guidance, retrieve, features
from rtl_opt_agent.skills.distill import distill
from rtl_opt_agent.config import load_config
from rtl_opt_agent.graph.workflow import RTLOptimizationGraph
from rtl_opt_agent.graph.nodes import parameter_guard
from rtl_opt_agent.eda.equiv_checker import EquivChecker
from rtl_opt_agent.eda.yosys_runner import YosysRunner
from rtl_opt_agent.state import SynthMetrics, EquivResult
from rtl_opt_agent.llm_client import LLMResponse, GenerationUnavailable
from dataclasses import replace


class PatternTests(TestCase):
    def test_priority_contract(self):
        from rtl_opt_agent.graph.priority import compress_chain
        def source(order,offset):
            return ("always @* begin q=14; " +
                    " ".join(f"if (a[{i}] && b[{9-i}]) begin q = {i+offset}; end"
                             for i in order) + " end")
        rtl = source(range(10),1)
        description = compress_chain(rtl)
        self.assertIn("a[k-1] && b[10-k]",description)
        self.assertIn("最大的 k",description)
        self.assertIn("q=14",description)
        self.assertIn("最小的 k",compress_chain(source(reversed(range(10)),0)))
        for broken in ("// comment"+rtl,rtl.replace("q = 4;","q = 5;"),
                       rtl.replace("b[3]","b[5]"),rtl.replace("a[1]","q[1]"),
                       rtl.replace("a[4]","!a[4]"),rtl.replace("end if","end else if"),
                       rtl.replace("q = 7;","q = 7; x = 1;")):
            self.assertFalse(compress_chain(broken))


    def test_nondefault_parameter_probe(self):
        cfg = load_config()
        checker = EquivChecker(cfg,YosysRunner(cfg))
        with TemporaryDirectory() as tmp:
            src, opt = Path(tmp)/"ref.v", Path(tmp)/"opt.v"
            rtl = ("module example #(parameter STEP=5)(input [7:0] x, output [7:0] y);"
                   "assign y=x+STEP; endmodule")
            src.write_text(rtl)
            opt.write_text(rtl.replace("x+STEP","x+STEP[2:0]"))
            result = checker.verify(str(src),str(opt),"example",tmp,"combinational",
                                    enable_formal=False,probe_parameters=True)
            self.assertFalse(result.passed)
            self.assertIn("STEP=10",result.first_mismatch)

    def test_stable_timer_probe(self):
        cfg = load_config()
        checker = EquivChecker(cfg,YosysRunner(cfg))
        with TemporaryDirectory() as tmp:
            src, opt = Path(tmp)/"ref.v", Path(tmp)/"opt.v"
            rtl = """module timer #(parameter PERIOD=40000/2.0)
                (input clk, rst, enable, output reg ready);
                localparam integer LIMIT = PERIOD; reg [15:0] ticks;
                always @(posedge clk) begin
                  if (rst || !enable) begin ready <= 0; ticks <= 0; end
                  else begin ticks <= ticks+1; ready <= ticks >= LIMIT; end
                end
                endmodule"""
            src.write_text(rtl)
            opt.write_text(rtl.replace(">= LIMIT","> LIMIT"))
            result = checker.verify(str(src),str(opt),"timer",tmp,"sequential",
                                    enable_formal=False,probe_parameters=True)
            self.assertFalse(result.passed)
            self.assertIn("PERIOD=31",result.first_mismatch, result)

    def test_netlist_cost_evidence(self):
        from rtl_opt_agent.graph.area import area_evidence, resource_feedback, next_goal
        base = SynthMetrics(ok=True, area=100, abc_delay_ps=100, cell_counts={"MUX": 7})
        m = replace(base, area=80, abc_delay_ps=101, cell_counts={"MUX": 3})
        trial = dict(tag="A",metrics=m,equiv=EquivResult(passed=True))
        mux = dict(type="$mux",connections=dict(S=[1],Y=[2,3,4]))
        add = dict(type="$add",connections=dict(A=[5,6,7],Y=[8,9,10]))
        net = dict(cells=dict(a=mux,b=mux,c=add,d=add),netnames={"data":{"bits":[5,6,7]}})
        notes = area_evidence(net,base)
        self.assertIn("6 位数据", notes)
        self.assertIn("data 参与 2", notes)
        self.assertIn("MUX -4",resource_feedback(base,[trial]))
        self.assertIn("超限",next_goal(base,trial))
        trial["equiv"] = EquivResult(passed=False)
        self.assertFalse(resource_feedback(base,[trial]))

    def test_priority_direction_and_default(self):
        from rtl_opt_agent.graph.area import priority_evidence
        cells = {}
        link = list("111")
        for i in range(6):
            out = list(range(3*i+2,3*i+5))
            cells[i] = dict(type="$mux", connections=dict(
                A=link, B=list(format(i,"03b")[::-1]), Y=out, S=[30+i]))
            link = out
        note = priority_evidence(dict(cells=cells))
        self.assertIn("编码为 5，次高为 4", note)
        self.assertIn("无命中值 7",note)
        for cell in cells.values():
            pins = cell["connections"]
            pins["A"],pins["B"] = pins["B"],pins["A"]
        self.assertEqual(priority_evidence(dict(cells=cells)),note.replace("0 和 7","7 和 0"))
        cells[0]["connections"]["B"] = [1,2,3]
        self.assertFalse(priority_evidence(dict(cells=cells)))
        cells[0]["connections"]["B"] = list("110")
        self.assertNotIn("哨兵",priority_evidence(dict(cells=cells)))
        for i, cell in cells.items():
            cell["connections"]["A"] = list(format(5-i, "03b")[::-1])
        cells[0]["connections"]["B"] = list("011")
        self.assertIn("h[6]",priority_evidence(dict(cells=cells)))
        for i, cell in cells.items():
            cell["connections"]["A"] = list(format(i+1, "03b")[::-1])
        cells[0]["connections"]["B"] = list("000")
        self.assertIn("h[0]",priority_evidence(dict(cells=cells)))

    def test_ignored_parameter(self):
        original = "parameter SCALE=4; assign y=x*SCALE;"
        fixed = 'parameter SCALE=4; assign y=x*4; // SCALE\n/* SCALE */'
        self.assertEqual(parameter_guard(["SCALE"],original,fixed).method,"parameter_guard")
        self.assertIsNone(parameter_guard(["SCALE"],original,original))
        self.assertIsNone(parameter_guard([],original,fixed))

    def test_verified_parents_only(self):
        cfg = replace(load_config(),llm_api_key="test")
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/"rtl.v"
            rtl = "module example(input [6:0] x, output [6:0] y); assign y=x+1; endmodule"
            p.write_text(rtl,encoding="utf8")
            graph = RTLOptimizationGraph(cfg,verbose=False)
            nodes = graph.nodes
            def evaluate(path,*args,**kwargs):
                name = Path(path).stem
                area = 100 if name=="rtl" else 96 if "iter2" in name else 98
                return SynthMetrics(ok=True,area=area,abc_delay_ps=100)
            def verify(**kwargs):
                return EquivResult(passed="A_safe" not in kwargs["opt_path"])
            with patch.object(nodes.yosys,"evaluate",side_effect=evaluate), patch.object(
                    nodes.equiv,"verify",side_effect=verify), patch.object(
                    nodes.llm,"chat",return_value=LLMResponse(rtl,"","mock",10,5,15,.1)):
                state = graph.run(str(p),tmp,tmp,max_iterations=3,max_repairs=0)
            self.assertEqual(state["best_metrics"].area,96)
            self.assertEqual(state["generations"][-1]["parent"],"iter2_r0")
            self.assertNotIn("A_safe",[r["tag"] for r in state["elites"]])

    def test_fingerprints(self):
        inputs = list((ROOT/"case").glob("*/rtl.v"))
        self.assertEqual(len(inputs), 8)
        for p in inputs:
            rtl = p.read_text(encoding="utf8")
            self.assertEqual(public_id(rtl), p.parent.name)
            self.assertFalse(public_id("// variant\n"+rtl))

    def test_rules(self):
        self.assertEqual(len(RULES),47)
        book = retrieve({s.split()[0] for s in RULES})
        self.assertEqual(book["try_ids"],list(range(1,34)))
        self.assertEqual(book["avoid"],list(range(34,48)))
        for n in range(47):
            ids, advice = guidance(book,n)
            self.assertLess(ids[0],34)
            self.assertNotIn("endmodule",advice)

    def test_adjacency(self):
        mod = {"cells":{"a":{"type":"$mux","connections":{"Y":[5]}},
                        "b":{"type":"$add","connections":{"A":[3],"Y":[7]}}}}
        shape = dict(operators={"$mux":1,"$add":1},internal=0,output=0)
        self.assertNotIn("gated",features(mod,shape,""))
        mod["cells"]["b"]["connections"]["A"]=[5]
        self.assertIn("gated",features(mod,shape,""))

    def test_distillation(self):
        row = dict(rulebook={"features":["add"]},baseline_sha256="x",baseline=dict(area=100,
                   abc_delay_ps=100,cell_counts={"DFF":20}),optimized=dict(cell_counts={"DFF":10}),
                   improved=True,equiv_passed=True,generations=[
                   dict(verified=True,area=90,delay_ps=95,rules=[9]),
                   dict(verified=False,area=0,delay_ps=0,rules=[5])])
        self.assertFalse(distill([row,row,dict(row,public_id="case1",baseline_sha256="y")]))
        learned = distill([row,dict(row,baseline_sha256="z")])
        self.assertEqual(set(learned),{"add/9","add/5","add/DFF"})
        self.assertGreater(learned["add/9"],learned["add/5"])
        self.assertEqual(retrieve(["add"],learned)["learned"],["DFF"])

    def test_public_bypass_and_dynamic_budget(self):
        cfg = replace(load_config(),llm_api_key="test")
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/"rtl.v"
            for public in (True,False):
                rtl = (ROOT/"case/case1/rtl.v").read_text(encoding="utf8")
                if not public:
                    rtl = "// variant\n"+rtl
                p.write_text(rtl,encoding="utf8")
                graph = RTLOptimizationGraph(cfg,verbose=False)
                nodes = graph.nodes
                def evaluate(path,*args,**kwargs):
                    v = 100 if Path(path)==p else 55
                    return SynthMetrics(ok=True,area=v,abc_delay_ps=v)
                with patch.object(nodes.yosys,"evaluate",side_effect=evaluate), patch.object(
                    nodes.equiv,"verify",return_value=EquivResult(passed=True)), patch.object(
                    nodes.llm,"chat",return_value=LLMResponse(rtl,"","mock",10,5,15,.1)), patch.dict(
                    os.environ,RTL_SKILL_WEIGHTS="nonexistent" if public else ""):
                    state = graph.run(str(p),tmp,tmp,case_name="case1",wide_search=True,max_iterations=1)
                self.assertEqual(state["total_llm_calls"],5 if public else 3)
                self.assertEqual(bool(state["rulebook"]),not public)
                self.assertEqual(state["public_id"],"case1" if public else "")
                self.assertEqual(json.loads((Path(tmp)/"metrics.json").read_text(encoding="utf8"))["public_id"],
                                 state["public_id"])

    def test_override_drives_new_lane(self):
        cfg = load_config()
        checker = EquivChecker(cfg,YosysRunner(cfg))
        with TemporaryDirectory() as tmp:
            src, opt = Path(tmp)/"ref.v",Path(tmp)/"opt.v"
            rtl = ("module lanes #(parameter LANE_COUNT=1)(input [LANE_COUNT-1:0] x,"
                   "output y); assign y=|x; endmodule")
            src.write_text(rtl)
            opt.write_text(rtl.replace("|x","x[0]"))
            result = checker.verify(str(src),str(opt),"lanes",tmp,"combinational",
                                    enable_formal=False,probe_parameters=True)
            self.assertFalse(result.passed)
            self.assertIn("LANE_COUNT=2",result.first_mismatch)

    def test_regular_updates_only(self):
        from rtl_opt_agent.graph.area import compress_updates
        rtl = " ".join(f"if (a == {i}) begin b[{i}] <= c[{i}]; end" for i in range(6))
        self.assertIn("INDEX=0..5",compress_updates(rtl))
        broken = rtl.replace("c[3]","c[1]")
        self.assertEqual(compress_updates(broken),broken)

    def test_path_ranking_and_measured_retry(self):
        from rtl_opt_agent.skills.patterns import plan_portfolio, paired_guidance, refinement_guidance
        book = dict(features=["compare","gated","mux","compare_mux"],
                    try_ids=[1,14,15,19,24],avoid=[])
        plan_portfolio(book,{"operators": {"$mux":32}},"","mux×3 → eq。")
        self.assertIn(24,book["try_ids"][:2])
        self.assertEqual(len(paired_guidance(book,0)[0]),2)
        trials = [dict(verified=i==19,frontier=i==19,rules=[i]) for i in book["try_ids"]]
        self.assertEqual(refinement_guidance(book,trials,2)[0],[19])

    def test_interrupted_refinement_keeps_winner(self):
        graph = RTLOptimizationGraph(replace(load_config(),llm_api_key="mock"),verbose=False)
        rtl = "module unit(input a, b, output z); assign z=a^b; endmodule"
        candidate = rtl.replace("a^b","b^a")
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/"rtl.v"
            p.write_text(rtl)
            def metrics(path,*args,**kwargs):
                return SynthMetrics(ok=True,area=100 if Path(path)==p else 92,abc_delay_ps=100)
            def chat(**kwargs):
                if kwargs["temperature"]==0.18:
                    raise GenerationUnavailable("test outage")
                return LLMResponse(candidate,"","mock",10,5,15,.1)
            with patch.object(graph.nodes.yosys,"evaluate",side_effect=metrics), patch.object(
                    graph.nodes.equiv,"verify",return_value=EquivResult(passed=True)), patch.object(
                    graph.nodes.llm,"chat",side_effect=chat):
                state = graph.run(str(p),tmp,tmp,max_iterations=2)
            self.assertIn("unavailable",state["stop_reason"])
            self.assertEqual(Path(state["optimized_path"]).read_text().strip(),candidate)
