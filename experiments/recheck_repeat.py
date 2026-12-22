"""Additional proof for timed-out samples. Preserve the original fixed-budget results."""

from assess import HERE, YosysRunner, load, load_config, paths, write
from check_blend import prove_blend
from dual import compare
from repeat_v5 import STAGE, evaluate, folder, samples


def main():
    results = []
    runner = YosysRunner(load_config())
    for s in samples():
        r = evaluate(s)
        if r["status"] != "timeout":
            continue
        job, rep, version = s
        if job[1] != "blend":
            raise ValueError("Requires separate analysis")
        src = load(paths("v5", job)[0] / "assessment.json")
        gate = folder(s) / "candidate.v"
        work = paths(STAGE, job)[1] / folder(s).name
        proof = prove_blend(
            job[2],
            gate,
            work / "induction",
            single_register="reg signed [13:0] prod;"
            in gate.read_text(encoding="utf8"),
        )
        p = runner.evaluate(str(gate), job[1])
        c = runner.evaluate(str(gate), job[1], constrained=True)
        score = compare(src["baseline"], p, c)
        results.append({"version": version, "rep": rep, "proof": proof, "dual": score})
        print(version, rep, score["eligible"], score["strict"], score["score"])
    write(HERE / "v5/repeat_induction.json", results)


if __name__ == "__main__":
    main()
