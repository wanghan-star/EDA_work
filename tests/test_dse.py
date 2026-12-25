from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rtl_opt_agent.graph import dse, reasoning, topology
from rtl_opt_agent.skills import SkillRegistry
from rtl_opt_agent.eda.equiv_checker import compare_vcd_waveforms


class FamilyTests(unittest.TestCase):
    def test_subtraction_profile(self):
        def cell(kind, a, b):
            return dict(type=kind, connections=dict(A=[a], B=[b]))
        cells = {"ab": cell("$sub", 1, 2), "ba": cell("$sub", 2, 1),
                 "compare_outputs": cell("$le", 3, 4)}
        self.assertEqual(topology.subtraction_profile(dict(cells=cells)), (0, 1))
        cells["compare_inputs"] = cell("$gt", 1, 2)
        self.assertEqual(topology.subtraction_profile(dict(cells=cells)), (2, 1))

    def test_expression_topologies(self):
        f = topology.transform
        self.assertEqual(f("assign y = a + b + c + d;", "balanced"),
                         "assign y = ((a + b) + (c + d));")
        self.assertEqual(f("y = (a & b) | (b & c);", "share"), "y = b & (a | c);")
        for rhs in ["s ? (a + b) : (a + c)", "(a & b) | (a & c)"]:
            text = f"y <= {rhs};"
            self.assertEqual(f(f(text, "share"), "parallel"), text)
        for rhs in ["a - b - c", "a & b | c", "fn(a) + b + c", "a + b * c"]:
            self.assertEqual(topology.alternatives(f"y = {rhs};"), ["native"])

    def test_connectivity(self):
        def graph(name, a, b, swap=False):
            return dict(ports=dict(x=dict(direction="input", bits=[a,b]),
                                   y=dict(direction="output", bits=[9])),
                        cells={name:dict(type="$sub", port_directions=dict(A="input", B="input", Y="output"),
                                         connections=dict(A=[b if swap else a], B=[a if swap else b], Y=[9]))})
        key = topology.fingerprint(graph("gate", 3, 4))
        self.assertTrue(key)
        self.assertEqual(key, topology.fingerprint(graph("new", 7, 6)))
        self.assertNotEqual(key, topology.fingerprint(graph("gate", 3, 4, True)))
        self.assertFalse(topology.fingerprint(dict(graph("a", 2, 3), memories={"m":{}})))

    def test_dedup_after_verification_and_retry_failed_synthesis(self):
        for fail_first in (True, False):
            calls = []
            def evaluate(tag, rtl):
                return dict(tag=tag, rtl=rtl, fingerprint="same",
                            equiv=SimpleNamespace(passed=True, first_mismatch="", error=""),
                            metrics=SimpleNamespace(ok=False, area=0, abc_delay_ps=0))
            def synth(t):
                calls.append(t["tag"])
                t["metrics"].ok = not fail_first or len(calls) > 1
            out = dse.explore(self.rtl, "test", 4, evaluate, lambda m: int(m.ok), synth)
            self.assertEqual(len(calls), 1 + int(fail_first))
            self.assertTrue(out["metrics"].ok)
            self.assertEqual(len(out["dse"]["trials"]), 4)
            self.assertEqual(out["dse"]["trials"][-1]["duplicate"], calls[-1])

    def test_replay_without_declared_axes(self):
        def evaluate(tag, rtl):
            return dict(tag=tag, rtl=rtl, equiv=SimpleNamespace(passed=True, first_mismatch="", error=""),
                        metrics=SimpleNamespace(ok=True, area=1, abc_delay_ps=1))
        out = dse.explore("assign y = a | b | c | d;", "x", 4, evaluate, lambda m: 1)
        self.assertEqual(out["dse"]["size"], 2)
        dse.check_record(dict(dse=out["dse"], sha256=dse.digest(out["rtl"])))

    def setUp(self):
        self.rtl = "\n".join(
            f"localparam integer DSE_{i} = 2; // choices: 1,2,3,4\n"
            f"wire [DSE_{i}-1:0] lane{i};" for i in range(4))

    def test_budget_and_replay(self):
        dims = dse.axes(self.rtl)
        size, points = dse.sample(dims, 8)
        self.assertEqual(size, 256)
        self.assertEqual(dse.render(self.rtl, dims, points[0]), self.rtl)
        self.assertEqual(len({dse.render(self.rtl, dims, p) for p in points}), 8)
        for key in dims:
            self.assertEqual({p[key] for p in points}, {1, 2, 3, 4})
        with self.assertRaises(ValueError):
            dse.render(self.rtl, dims, dict(points[0], DSE_0=5))

    def test_only_marked_active_constants(self):
        self.assertFalse(dse.axes("/*\n" + self.rtl + "\n*/"))
        self.assertFalse(dse.axes(self.rtl.replace("localparam", "parameter")))
        self.assertFalse(dse.axes(self.rtl.splitlines()[0] + "\n// DSE_0"))
        self.assertFalse(dse.axes(self.rtl.replace("1,2,3,4", "1,2,3,999")))

    def test_invalid_cannot_win_and_tampering_detected(self):
        def evaluate(tag, rtl):
            ok = tag.endswith("p1")
            return dict(tag=tag, rtl=rtl, equiv=SimpleNamespace(passed=ok, first_mismatch="", error=""),
                        metrics=SimpleNamespace(ok=ok, area=1 if ok else 0, abc_delay_ps=1))
        result = dse.explore(self.rtl, "family", 3, evaluate, lambda m: -m.area)
        self.assertEqual(result["tag"], "family_p1")
        result["sha256"] = dse.digest(result["rtl"])
        dse.check_record(result)
        result["dse"]["trials"][1]["sha256"] = "wrong"
        with self.assertRaises(ValueError):
            dse.check_record(result)
        self.assertNotIn("dse", dse.explore(self.rtl, "raw", 0, evaluate, None))

    def test_dependency_boundary_and_sharing(self):
        def cell(kind, inputs, out):
            return dict(type=kind, port_directions={"D":"input","Q":"output"},
                        connections={"D":inputs,"Q":[out]})
        m = dict(ports={n:dict(direction="output",bits=[i]) for n,i in [("a",8),("b",9)]},
                 cells=dict(before=cell("$dff",[1,2],3), shared=cell("$xor",[3,4],5),
                            end=cell("$not",[5],6), x=cell("$dff",[6],8), y=cell("$dff",[5],9)))
        self.assertEqual(reasoning.dependencies(m)["overlap"], [("a","b",2,1)])
        m["cells"]["shared"]["connections"]["D"] = [3,4,7]
        self.assertEqual(reasoning.dependencies(m)["overlap"], [("a","b",3,1)])

    def test_process_notes_preserve_public_whitespace(self):
        registry = SkillRegistry()
        before = registry.render_skills(registry.skills)
        for sk in registry.skills:
            sk.body = sk.body.split("<!-- process ", 1)[0].rstrip()
        self.assertEqual(before, registry.render_skills(registry.skills))

    def test_process_notes_are_isolated(self):
        registry = SkillRegistry()
        tags = ("A_safe","B_area","C_sta","D_structure","E_review","repair","refine")
        before = [registry.process_notes(t,"sequential") for t in tags]
        for sk in registry.skills:
            sk.body = "FORBIDDEN_EXAMPLE\n" + sk.body
        self.assertEqual(before, [registry.process_notes(t,"sequential") for t in tags])
        self.assertTrue(all(before))
        self.assertNotIn("<!-- process", registry.render_skills(registry.skills))

    def test_feedback(self):
        gold = {"data": [(0, "0"), (12, "100")], "state": [(0, "10"), (12, "0")]}
        opt = dict(gold, data=[(0, "0"), (12, "1")])
        args = (gold, opt, list(gold), [])
        self.assertNotIn("gold_before", compare_vcd_waveforms(*args)[2])
        msg = compare_vcd_waveforms(*args, trace_state=True)[2]
        self.assertIn("state=10", msg)
        self.assertIn("lowest differing bit=0", msg)
