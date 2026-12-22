import csv
import sys
from concurrent.futures import ThreadPoolExecutor

from launch import HERE, digest, jobs, load_config, write
from primary import YosysRunner, load, usable
from seq32 import DEST, SHAPES, batch


def validate(j):
    group, name, p = j
    runner = YosysRunner(load_config())
    src = p.read_text(encoding="utf8")
    lines = src.splitlines()
    ports = runner.extract_ports(str(p), name)
    if not all(l.strip() for l in lines) or (len(lines), len(ports)) != SHAPES[group]:
        raise ValueError(name)
    if "always @(posedge clk)" not in " ".join(
        src.split()
    ) or "if (rst)" not in " ".join(src.split()):
        raise ValueError(name)
    m = runner.evaluate(str(p), name)
    if not usable(m):
        raise ValueError(name + " " + m.error[:250])
    script = f'read_verilog -sv "{p.as_posix()}"; hierarchy -check -top {name}; proc; flatten; opt; memory; opt; check -assert; select -assert-none t:$*latch*; select -assert-any t:$*dff*'
    result = runner._run_yosys(script, timeout=45)
    if result.returncode:
        raise ValueError(name + result.stderr[-400:])
    return {
        "group": group,
        "lines": len(lines),
        "ports": len(ports),
        "sha256": digest(p),
        "area": m.area,
        "delay": m.abc_delay_ps,
        "description": (p.parent / "description.txt").read_text(encoding="utf8"),
    }


if __name__ == "__main__":
    file = DEST / "inventory.json"
    inventory = load(file) if file.exists() else {}
    tasks = [j for g in sys.argv[1:] for j in batch(g)]
    with ThreadPoolExecutor(4) as pool:
        for j, result in zip(tasks, pool.map(validate, tasks)):
            inventory[j[1]] = result
            print(j[1], result["area"], result["delay"])
    known = {digest(p) for _, _, p in jobs()}
    known.update(digest(p) for p in (HERE / "v6/inputs").glob("*/*/rtl.v"))
    with (HERE / "v2/sources.csv").open(encoding="utf-8-sig") as f:
        known.update(r["input_sha256"] for r in csv.DictReader(f))
    current = {r["sha256"] for r in inventory.values()}
    if len(current) != len(inventory) or known & current:
        raise ValueError("Duplicate RTL")
    write(file, inventory)
