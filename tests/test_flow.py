"""V3 tests use small standalone circuits and make no external requests."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from launch import load_config

from rtl_opt_agent.eda.yosys_runner import YosysRunner
from rtl_opt_agent.skills import distill, flow


def cell(op, a, b, y):
    return {
        "type": op,
        "port_directions": {"A": "input", "B": "input", "Y": "output"},
        "connections": {"A": a, "B": b, "Y": y},
    }


class RoutingTests(unittest.TestCase):
    def test_multiplier_fork(self):
        mul = cell("$mul", [2, 3], [4, 5], [6, 7, 8, 9])
        shift = cell("$shl", [10, 11], [6, 7, 8, 9], [12, 13])
        module = {
            "cells": {"prod": mul, "shift": shift},
            "ports": {"out": {"direction": "output", "bits": [12, 13]}},
        }
        self.assertEqual(flow.roles(module)["prod"], {"index"})
        self.assertEqual(flow.features(module)["variable_products"], 0)
        module["ports"]["out"]["bits"].append(6)
        self.assertEqual(flow.roles(module)["prod"], {"index", "data"})
        self.assertEqual(flow.features(module)["variable_products"], 1)
        mul["connections"]["B"] = ["0", "1"]
        self.assertEqual(flow.features(module)["variable_products"], 0)

    def test_equal_operands_needed(self):
        sub = cell("$sub", [2, 3], [4, 5], [6, 7])
        cmp = cell("$lt", [4, 5], [2, 3], [8])
        mod = {
            "cells": {"sub": sub, "cmp": cmp},
            "ports": {"out": {"direction": "output", "bits": [6, 7, 8]}},
        }
        self.assertEqual(flow.features(mod)["shared_difference"], 1)
        cmp["connections"]["A"] = [4, 9]
        self.assertEqual(flow.features(mod)["shared_difference"], 0)

    def test_no_supplement_and_original_text(self):
        for tag, name, flags, _ in distill.rules():
            self.assertEqual(distill.select(tag, flags, {tag: ""}), ("", ""))
            self.assertEqual(
                distill.select(tag, [], {tag: name}), distill.select(tag, flags)
            )
        self.assertEqual(
            flow.choose({}, ["PRODUCTS", "HAS_ARITH"]),
            {"D_structure": "", "E_review": ""},
        )

    def test_real_yosys_slice(self):
        with tempfile.TemporaryDirectory() as d:
            gold = Path(d) / "example.v"
            gold.write_text(
                "module demo(input [31:0] p,input [1:0] q,output [7:0] z); assign z=p[8*q+:8]; endmodule"
            )
            runner = YosysRunner(load_config())
            state = {
                "workdir": d,
                "top_module": "demo",
                "baseline_path": str(gold),
                "static_flags": ["PRODUCTS", "PRIORITY_SELECT"],
            }
            picked = flow.route(runner, state)
            self.assertEqual(picked, {"D_structure": "permute", "E_review": ""})
            with patch.object(
                runner, "_run_yosys", side_effect=subprocess.TimeoutExpired("yosys", 1)
            ):
                self.assertEqual(flow.route(runner, state)["D_structure"], "priority")
            self.assertEqual(list(Path(d).glob("*.v")), [gold])
