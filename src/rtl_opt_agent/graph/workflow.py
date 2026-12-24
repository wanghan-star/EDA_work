"""LangGraph StateGraph Assembly for the RTL Optimization Agent (Skill-guided exploration)."""
from __future__ import annotations

import os

from langgraph.graph import END, StateGraph

from ..config import AppConfig
from ..eda.yosys_runner import detect_top_module
from ..state import AgentState
from .nodes import RTLOptNodes
from .search import plan_search


def _route_after_skills(state: AgentState) -> str:
    # Only the first pass fans out. Repairs work on a single candidate.
    if state.get("phase") == "initial" and state.get("iteration", 1) == 1:
        return "explore_branches"
    return "generate_candidate"


def _route_after_exploration(state: AgentState) -> str:
    eq = state["candidate_equiv"]
    if eq.passed and not state.get("recovery"):
        return "decide_next"
    if state["repair_attempts"] < state["max_repairs"]:
        return "prepare_repair"
    return "decide_next"


def _route_after_verify(state: AgentState) -> str:
    eq = state["candidate_equiv"]
    if eq.passed:
        return "evaluate_synthesis"
    if state["repair_attempts"] < state["max_repairs"]:
        return "prepare_repair"
    return "decide_next"


def _route_after_decide(state: AgentState) -> str:
    if state.get("done", False):
        return "finalize_report"
    return "select_skills"


class RTLOptimizationGraph:
    """Dedicated LangGraph multi-stage RTL optimization agent with parallel exploration."""

    def __init__(self, cfg: AppConfig, verbose: bool = True) -> None:
        self.cfg = cfg
        self.nodes = RTLOptNodes(cfg, verbose=verbose)
        self.graph = self._build_graph()

    def _build_graph(self):
        sg = StateGraph(AgentState)

        sg.add_node("profile_baseline", self.nodes.profile_baseline)
        sg.add_node("plan_search", plan_search)
        sg.add_node("select_skills", self.nodes.select_skills)
        sg.add_node("explore_branches", self.nodes.explore_branches)
        sg.add_node("generate_candidate", self.nodes.generate_candidate)
        sg.add_node("verify_equivalence", self.nodes.verify_equivalence)
        sg.add_node("prepare_repair", self.nodes.prepare_repair)
        sg.add_node("evaluate_synthesis", self.nodes.evaluate_synthesis)
        sg.add_node("decide_next", self.nodes.decide_next)
        sg.add_node("finalize_report", self.nodes.finalize_report)

        sg.set_entry_point("profile_baseline")
        sg.add_node("local_search", self.nodes.local_search)
        sg.add_conditional_edges(
            "profile_baseline", lambda s: "local_search" if s["offline"] else "plan_search",
            ["local_search", "plan_search"],
        )
        sg.add_edge("plan_search", "select_skills")
        sg.add_edge("local_search", "finalize_report")

        sg.add_conditional_edges(
            "select_skills",
            _route_after_skills,
            {
                "explore_branches": "explore_branches",
                "generate_candidate": "generate_candidate",
            },
        )
        sg.add_conditional_edges(
            "explore_branches",
            _route_after_exploration,
            {
                "decide_next": "decide_next",
                "prepare_repair": "prepare_repair",
            },
        )

        sg.add_conditional_edges(
            "generate_candidate",
            lambda state: "finalize_report" if state.get("done") else "verify_equivalence",
            ["finalize_report", "verify_equivalence"],
        )
        sg.add_conditional_edges(
            "verify_equivalence",
            _route_after_verify,
            {
                "evaluate_synthesis": "evaluate_synthesis",
                "prepare_repair": "prepare_repair",
                "decide_next": "decide_next",
            },
        )
        sg.add_edge("prepare_repair", "select_skills")
        sg.add_edge("evaluate_synthesis", "decide_next")
        sg.add_conditional_edges(
            "decide_next",
            _route_after_decide,
            {
                "select_skills": "select_skills",
                "finalize_report": "finalize_report",
            },
        )
        sg.add_edge("finalize_report", END)

        return sg.compile()

    def run(
        self,
        baseline_path: str,
        outdir: str,
        workdir: str,
        top_module: str = "",
        case_name: str = "",
        tb_file: str = "",
        max_iterations: int = 3,
        max_repairs: int = 2,
        enable_formal: bool = True,
        offline: bool = False,
        wide_search: bool = False,
    ) -> AgentState:
        if not offline and not self.cfg.llm_api_key:
            raise ValueError("Online optimization requires LLM_API_KEY. Use --offline for Yosys only.")
        abs_base = os.path.abspath(baseline_path)
        top = top_module or detect_top_module(abs_base)
        cname = case_name or os.path.basename(os.path.dirname(abs_base)) or top

        init_state: AgentState = {
            "case_name": cname,
            "baseline_path": abs_base,
            "top_module": top,
            "outdir": os.path.abspath(outdir),
            "workdir": os.path.abspath(workdir),
            "tb_file": os.path.abspath(tb_file) if tb_file and os.path.isfile(tb_file) else "",
            "enable_formal": enable_formal,
            "wide_search": wide_search,
            "offline": offline,
            "max_iterations": max_iterations,
            "max_repairs": max_repairs,
        }
        return self.graph.invoke(init_state, config={"recursion_limit": max(50, 10 + 6 * max_iterations * (max_repairs + 1))})
