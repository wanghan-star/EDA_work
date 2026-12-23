"""LangGraph State Schema and Data Models for RTL Optimization Agent."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Tuple, TypedDict


@dataclass
class SynthMetrics:
    ok: bool = False
    area: float = 0.0
    ltp: int = 0
    abc_delay_ps: float = 0.0
    total_cells: int = 0
    seq_cells: int = 0
    seq_area: float = 0.0
    comb_cells: int = 0
    comb_area: float = 0.0
    cell_counts: Dict[str, int] = field(default_factory=dict)
    rtl_cell_counts: Dict[str, int] = field(default_factory=dict)
    critical_path_summary: str = ""
    error: str = ""
    log_path: str = ""
    sta_start: str = ""
    sta_end: str = ""

    @property
    def seq_area_ratio(self) -> float:
        return (self.seq_area / self.area) if self.area > 0 else 0.0

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["seq_area_ratio"] = round(self.seq_area_ratio, 4)
        return d

    def compact_summary(self) -> str:
        if not self.ok:
            return f"SYNTH_FAILED: {self.error[:300]}"
        top_cells = sorted(self.cell_counts.items(), key=lambda x: -x[1])[:8]
        top_str = ", ".join(f"{k}:{v}" for k, v in top_cells)
        lines = [
            f"Area={self.area:.3f} um^2 | LTP={self.ltp} | ABC_Delay={self.abc_delay_ps:.1f} ps | Cells={self.total_cells}",
            f"Breakdown: Seq={self.seq_cells} cells ({self.seq_area:.2f} um^2, {self.seq_area_ratio*100:.1f}%) | "
            f"Comb={self.comb_cells} cells ({self.comb_area:.2f} um^2, {(1-self.seq_area_ratio)*100:.1f}%)",
            f"TopStdCells: {top_str}",
        ]
        if self.critical_path_summary:
            lines.append(f"CritPath(LTP): {self.critical_path_summary}")
        return "\n".join(lines)


@dataclass
class EquivResult:
    passed: bool = False
    method: str = ""
    formal_status: str = "not_run"  # proven | counterexample | inconclusive | skipped
    sim_status: str = "not_run"     # pass | fail | error | skipped
    tb_source: str = ""
    details: List[str] = field(default_factory=list)
    first_mismatch: str = ""
    error: str = ""
    log_path: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def feedback_text(self) -> str:
        if self.passed:
            return f"EQUIV_PASS ({self.method})"
        parts = [f"EQUIV_FAIL ({self.method})"]
        if self.error:
            parts.append(f"Error: {self.error[:700]}")
        if self.first_mismatch:
            parts.append(f"Mismatch: {self.first_mismatch[:700]}")
        if self.details:
            parts.append("Details:\n" + "\n".join(self.details[:6]))
        return "\n".join(parts)


@dataclass
class IterationRecord:
    iteration: int
    repair_step: int
    phase: str
    model: str
    thinking: bool
    skills_used: List[str]
    equiv_passed: bool
    equiv_method: str
    area: Optional[float]
    ltp: Optional[int]
    abc_delay_ps: Optional[float]
    accepted_as_best: bool
    prompt_tokens: int
    completion_tokens: int
    elapsed_s: float
    note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class AgentState(TypedDict, total=False):
    public_id: str
    parameters: List[str]
    rulebook: Dict[str, Any]
    elites: List[Dict[str, Any]]
    # Problem definition
    case_name: str
    baseline_path: str
    baseline_rtl: str
    top_module: str
    outdir: str
    workdir: str
    tb_file: str
    enable_formal: bool
    wide_search: bool
    offline: bool
    generations: List[Dict[str, Any]]
    local_trials: List[Dict[str, Any]]
    max_iterations: int
    max_repairs: int

    # Static & Baseline Profiling (zero-token)
    circuit_type: str
    ports: Dict[str, Tuple[str, int]]
    static_flags: List[str]
    static_hints: List[str]
    baseline_metrics: SynthMetrics
    diagnostic_brief: str

    # Dynamic Skill Routing
    active_skill_names: List[str]
    active_skills_text: str
    branch_strategies: Dict[str, str]
    path_guidance: str
    shape_profile: Dict[str, Any]
    search_plan: Dict[str, str]
    recovery: Optional[Dict[str, str]]
    design_focus: str

    # Loop control
    iteration: int
    repair_attempts: int
    phase: str                 # "initial" | "repair" | "refine"
    use_strong_model: bool
    use_thinking: bool
    no_improve_streak: int
    done: bool
    stop_reason: str

    # Current candidate
    candidate_rtl: str
    candidate_path: str
    candidate_rationale: str
    candidate_model: str
    candidate_thinking: bool
    candidate_prompt_tokens: int
    candidate_completion_tokens: int
    candidate_elapsed_s: float
    candidate_equiv: EquivResult
    candidate_metrics: SynthMetrics

    # Best valid candidate so far (starts as baseline)
    best_rtl: str
    best_metrics: SynthMetrics
    best_equiv: Optional[EquivResult]
    best_iteration: int
    best_score: float

    # Best area-reducing & best delay-reducing equivalent candidates for Pareto recovery
    last_valid_rtl: str
    last_valid_metrics: Optional[SynthMetrics]
    last_fast_rtl: str
    last_fast_metrics: Optional[SynthMetrics]

    # Compact rolling memory (strictly bounded for token efficiency)
    alternative_rtl: str
    alternative_feedback: str
    last_feedback: str
    tried_notes: List[str]

    # Telemetry & final outputs
    total_prompt_tokens: int
    total_completion_tokens: int
    total_llm_calls: int
    start_time: float
    total_elapsed_s: float
    history: List[IterationRecord]
    optimized_path: str
    report_path: str
    metrics_json_path: str
