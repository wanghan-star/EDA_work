"""Post hoc width-only edits. Keep them outside model scores and prompts."""

from lab_eval import LAB, OUT, WORK, assess, write

PROBES = [
    ("stepclock", "plan0", "[11:12]", "[11:0]"),
    ("binconvert", "auto0", "[19:20]", "[19:0]"),
    ("prioritylog", "auto3", "[2:3]", "[3:2]"),
]
if __name__ == "__main__":
    data = []
    for n, t, a, b in PROBES:
        p = OUT / n / t / "candidate.v"
        if not p.exists():
            continue
        target = LAB / "width" / (n + "_" + t + ".v")
        target.parent.mkdir(exist_ok=True, parents=True)
        text = p.read_text(encoding="utf8")
        assert a in text
        target.write_text(text.replace(a, b), encoding="utf8")
        d = assess(n, WORK / "width" / n / t, target)
        print(n, d["status"], 100 * d["gain"])
        data.append({**d, "tag": t, "old": a, "new": b})
    write(LAB / "width.json", data)
