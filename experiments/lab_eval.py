"""Common score and independent release checks for cached graphs and new candidates."""

import shutil

from auto_proof import LAB, candidate
from infer_state import prove
from launch import ROOT
from long_seq32 import directed
from primary import (
    EquivChecker,
    YosysRunner,
    bmc,
    digest,
    load,
    load_config,
    reference,
    score,
    snapshot,
    usable,
    write,
)
from seq32 import DEST, POLICIES, SHAPES, batch, destination

JOBS = {j[1]: j for g in SHAPES for j in batch(g)}
INV = load(DEST / "inventory.json")
WORK = ROOT / "work/diagnosis"
OUT = ROOT / "out/diagnosis"


def assess(n, folder, src):
    cfg = load_config()
    r = YosysRunner(cfg)
    checker = EquivChecker(cfg, r)
    j = JOBS[n]
    gold = j[2]
    assert digest(gold) == INV[n]["sha256"]
    base = {"area": INV[n]["area"], "delay_ps": INV[n]["delay"]}
    f = folder / "eval.json"
    folder.mkdir(parents=True, exist_ok=True)
    data = {
        "case": n,
        "sha": digest(src),
        "base": base,
        "verified": False,
        "gain": 0,
        "input": digest(gold),
    }
    if (
        f.exists()
        and load(f)["status"] != "synth_failed"
        and all(load(f)[k] == data[k] for k in ["sha", "input", "base"])
    ):
        return load(f)

    def save(msg):
        data["status"] = msg
        write(f, data)
        return data

    if data["sha"] == digest(gold):
        return save("unchanged")
    eq = checker.verify(str(gold), str(src), n, str(folder / "check"), "sequential", "")
    if not eq.passed:
        data["err"] = (eq.first_mismatch or eq.error or eq.formal_status)[:350]
        return save("invalid")
    m = r.evaluate(str(src), n)
    if not usable(m):
        m = r.evaluate(str(src), n)
    if not usable(m):
        return save("synth_failed")
    data.update(score(base, snapshot(m)))
    if not data["eligible"]:
        return save("area" if data["area_gain"] < 0 else "no_gain")
    status = directed(cfg, n, gold, src, folder / "long")
    if status != "pass":
        data["err"] = status
        return save("long_mismatch")
    stress = destination("v0", j)[1] / "primary/stress.v"
    eq = checker.verify(
        str(gold), str(src), n, str(folder / "stress"), "sequential", str(stress)
    )
    if not eq.passed:
        data["err"] = (eq.first_mismatch or eq.error)[:350]
        return save("stress_mismatch")
    if prove(r, n, gold, src, folder / "induct"):
        status = "induction"
    else:
        status = bmc(r, n, gold, src, folder / "sat")
    if status in ("pass_12", "induction"):
        data.update(verified=True, gain=data["score"])
    return save(status)


def replay():
    certs = {
        (r["version"], r["name"], r["sha"]): r for r in load(LAB / "induction.json")
    }
    results = []
    for n, j in JOBS.items():
        for v in POLICIES:
            out, w = destination(v, j)
            a = load(out / "final/assessment.json")
            old = a["selected"] or {}
            best = old
            strict = a["strict"] or {}
            path = out / "final/optimized.v"
            strictpath = out / "final/strict.v"
            for r in a["rows"]:
                cert = certs.get((v, n, r["sha256"]))
                if not cert or not cert["induction"]:
                    continue
                assert r.get("bounded") == "timeout" and r["long"] == "pass"
                if cert["input"] != digest(j[2]):
                    raise ValueError("stale proof")
                if r["strict"] and r["score"] > strict.get("score", 0):
                    strict = r
                    strictpath = candidate(w, r["tag"])
                if r["score"] > best.get("score", 0):
                    best = r
                    path = candidate(w, r["tag"])
            dest = OUT / "replay" / v / n
            dest.mkdir(exist_ok=True, parents=True)
            assert (
                digest(path) == best.get("sha256", a["original"])
                and digest(j[2]) == a["original"]
            )
            shutil.copyfile(path, dest / "optimized.v")
            if digest(strictpath) != strict.get("sha256", a["original"]):
                raise ValueError(n)
            shutil.copyfile(strictpath, dest / "strict.v")
            alt = (
                load(out / "final/reference.json")
                if (out / "final/reference.json").exists()
                else {}
            )
            for p in (path, strictpath):
                if digest(p) not in alt:
                    alt[digest(p)] = reference(YosysRunner(load_config()), p, n)
            write(dest / "reference.json", alt)
            results.append(
                {
                    "case": n,
                    "v": v,
                    "before": old.get("score", 0),
                    "gain": best.get("score", 0),
                    "tag": best.get("tag", "original"),
                    "sha": digest(path),
                    "area": best.get("area_gain", 0),
                    "delay": best.get("delay_gain", 0),
                }
            )
    write(LAB / "rescored.json", results)
    for v in POLICIES:
        rows = [r for r in results if r["v"] == v]
        print(
            v,
            sum(r["gain"] for r in rows) / 32,
            sum(r["gain"] > 0 for r in rows),
            [
                (r["case"], round(100 * r["gain"], 2))
                for r in rows
                if r["gain"] > r["before"]
            ],
        )


if __name__ == "__main__":
    replay()
