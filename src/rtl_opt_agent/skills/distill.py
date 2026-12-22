"""Read-only supplements for the two existing wide-search prompts."""

import re
from functools import lru_cache
from pathlib import Path

RULES = Path(__file__).parent / "distilled" / "rules.md"


@lru_cache(maxsize=1)
def rules():
    entries = []
    for line in RULES.read_text(encoding="utf8").splitlines():
        if line.startswith("## "):
            _, branch, name, flags = line.split()
            if branch not in ("D_structure", "E_review") or not re.fullmatch(
                r"[A-Z0-9_|]+", flags
            ):
                raise ValueError("Bad distilled skill header")
            entries.append((branch, name, frozenset(flags.split("|")), ""))
        elif entries and line.strip() and not line.startswith("<!--"):
            branch, name, flags, text = entries[-1]
            entries[-1] = (branch, name, flags, text + line.strip())
    if not entries or any(not r[-1] for r in entries):
        raise ValueError("Empty distilled skill")
    return tuple(entries)


def select(branch, flags, routes=None):
    for tag, name, triggers, text in rules():
        if branch == tag and (
            routes.get(branch) == name
            if routes is not None
            else not triggers.isdisjoint(flags)
        ):
            return (
                name,
                "可选的结构经验。核对适用条件后再使用，若与原有要求冲突则跳过。\n"
                + text,
            )
    return "", ""
