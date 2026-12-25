"""Dynamic Skill Loader & Trigger-Based Skill Router.

Loads markdown skills with lightweight YAML-like frontmatter and selects only
the highest-relevance skills for the current circuit profile and optimization
phase, maximizing optimization capability while minimizing prompt tokens.
"""
from __future__ import annotations

import os
from pathlib import Path
import re
from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Set


@dataclass
class Skill:
    name: str
    path: str
    priority: int
    always_on: bool
    applies_to: List[str]
    triggers: List[str]
    summary: str
    body: str


def _parse_list(raw: str) -> List[str]:
    raw = raw.strip()
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        if not inner:
            return []
        return [item.strip().strip("'\"") for item in inner.split(",") if item.strip()]
    return [raw] if raw else []


def _parse_skill_file(path: str) -> Skill:
    text = Path(path).read_text(encoding="utf-8")
    meta: Dict[str, str] = {}
    body = text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.S)
    if m:
        frontmatter, body = m.group(1), m.group(2).strip()
        for line in frontmatter.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()

    return Skill(
        name=meta.get("name", os.path.splitext(os.path.basename(path))[0]),
        path=path,
        priority=int(meta.get("priority", "50")),
        always_on=meta.get("always_on", "false").lower() == "true",
        applies_to=_parse_list(meta.get("applies_to", "[combinational, sequential]")),
        triggers=_parse_list(meta.get("triggers", "[]")),
        summary=meta.get("summary", ""),
        body=body,
    )


class SkillRegistry:
    """Loads and routes RTL optimization skills based on circuit diagnostics."""

    def __init__(self, skills_dir: str | None = None) -> None:
        self.skills_dir = skills_dir or os.path.dirname(os.path.abspath(__file__))
        self.skills: List[Skill] = []
        self._load_all()

    def _load_all(self) -> None:
        self.skills.clear()
        for fname in sorted(os.listdir(self.skills_dir)):
            if fname.endswith(".md"):
                self.skills.append(_parse_skill_file(os.path.join(self.skills_dir, fname)))
        self.skills.sort(key=lambda s: -s.priority)

    def select(
        self,
        circuit_type: str,
        flags: Sequence[str],
        phase: str = "initial",
        max_skills: int = 4,
    ) -> List[Skill]:
        """Select the most relevant skills for the given circuit & phase.

        Args:
            circuit_type: "combinational" or "sequential".
            flags: Diagnostic opportunity flags detected by static/Yosys analyzer.
            phase: "initial", "refine", or "repair".
            max_skills: Upper bound on total skills injected into prompt.
        """
        active_flags: Set[str] = set(flags)
        if circuit_type == "sequential":
            active_flags.add("IS_SEQUENTIAL")
        else:
            active_flags.add("IS_COMBINATIONAL")
        if phase == "repair":
            active_flags.add("REPAIR_MODE")
        elif phase == "refine":
            active_flags.add("REFINE_MODE")

        selected: List[Skill] = []
        scored: List[tuple[int, int, Skill]] = []

        for skill in self.skills:
            if circuit_type not in skill.applies_to:
                continue
            if skill.always_on:
                selected.append(skill)
                continue
            hits = len(active_flags.intersection(skill.triggers))
            if hits > 0:
                # Prioritize repair/refine and delay-regression skills when triggered
                bonus = 0
                if phase == "repair" and "REPAIR_MODE" in skill.triggers:
                    bonus += 1000
                elif phase == "refine" and "REFINE_MODE" in skill.triggers:
                    bonus += 50
                if "DELAY_REGRESSION" in active_flags and "DELAY_REGRESSION" in skill.triggers:
                    bonus += 90
                # Keep a relevant datapath/state skill during refinement.
                if "IS_SEQUENTIAL" in skill.triggers or "HAS_ARITH" in active_flags.intersection(skill.triggers):
                    bonus += 35
                scored.append((hits * 20 + bonus, skill.priority, skill))

        scored.sort(key=lambda x: (-x[0], -x[1]))
        remaining = max(0, max_skills - len(selected))
        for _, _, sk in scored[:remaining]:
            selected.append(sk)

        return selected

    @staticmethod
    def examples(skills: Sequence[Skill], flags: Sequence[str]) -> str:
        """Expose only small, matching implementation idioms to targeted branches."""
        matches = []
        for skill in skills:
            for guard, block in re.findall(r"<!-- snippet ([A-Z0-9_|]+) -->\n(.*?)<!-- end -->", skill.body, re.S):
                if set(guard.split("|")).intersection(flags):
                    matches.append(block.strip())
        return "\n\n".join(matches)

    @staticmethod
    def strategies(skills: Sequence[Skill], flags: Sequence[str]) -> Dict[str, str]:
        """Keep mutually exclusive architecture suggestions in separate prompts."""
        routes = {}
        for skill in skills:
            for guard, tag, text in re.findall(
                r"^<!-- strategy ([A-Z0-9_|]+) (\w+) --> (.+)$", skill.body, re.M
            ):
                if set(guard.split("|")).intersection(flags):
                    routes.setdefault(tag, text)
        return routes

    @staticmethod
    def design_focus(skills: Sequence[Skill], flags: Sequence[str]) -> str:
        """Extract applicable design exercises using structure alone."""
        focus = []
        for sk in skills:
            for guard, text in re.findall(r"^<!-- focus ([A-Z0-9_|]+) --> (.+)$", sk.body, re.M):
                if set(guard.split("|")).intersection(flags):
                    focus.append(text)
        return "\n".join(focus)

    def process_notes(self, tag, circuit_type):
        active = {"all", tag, circuit_type}
        return "\n".join(note for sk in self.skills for tags, note in
                         re.findall(r"^<!-- process ([a-zA-Z_|]+) --> (.+)$", sk.body, re.M)
                         if active.intersection(tags.split("|")))

    @staticmethod
    def render_skills(skills: Sequence[Skill], flags: Sequence[str] = ()) -> str:
        if not skills:
            return ""
        parts = []
        for sk in skills:
            lines = []
            public_body = re.sub(r"^<!-- process [^\n]*$", "", sk.body, flags=re.M).strip()
            body = re.sub(r"<!-- snippet .*?<!-- end -->", "", public_body, flags=re.S)
            for line in body.strip().splitlines():
                if line.startswith(("<!-- focus ", "<!-- strategy ", "<!-- process ")):
                    continue
                # Optional Markdown paragraph guard, with alternative feature flags.
                guard = re.match(r"^<!-- when ([A-Z0-9_|]+) -->\s*(.*)$", line)
                if guard:
                    if not set(guard[1].split("|")).intersection(flags):
                        continue
                    line = guard[2]
                lines.append(line)
            parts.append(f"### [Skill: {sk.name}]\n" + "\n".join(lines))
        return "\n\n".join(parts)
