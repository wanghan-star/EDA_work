"""Small structural alternatives on model output, and netlist diversity checks."""
import hashlib
import json
import re
def subtraction_profile(mod):
    """Distinguish comparing operands before subtraction from comparing results."""
    subs, compares = set(), set()
    for cell in mod.get("cells", {}).values():
        kind = cell["type"]
        if kind not in ("$sub", "$lt", "$gt", "$le", "$ge"):
            continue
        pins = cell["connections"]
        pair = tuple(tuple(pins[p]) for p in ("A", "B"))
        if kind == "$sub":
            subs.add(pair)
        else:
            compares.update((pair, pair[::-1]))
    shared = len(subs & compares)
    reversed_pairs = sum(a != b and (b, a) in subs for a, b in subs) // 2
    return shared, reversed_pairs


def fingerprint(mod):
    """Serialize observable fan-in in port order, numbering drivers on first use.

    Repeated references preserve sharing. Cycles through registers terminate at
    the assigned driver ID. Skip unhandled cells/initial states conservatively.
    This key only prunes search, never grants a verification pass.
    """
    if not mod.get("ports") or mod.get("memories") or any(
            "init" in n.get("attributes", {}) for n in mod.get("netnames", {}).values()):
        return ""
    ports = sorted(mod["ports"].items())
    drivers, ids, queue, records = {}, {}, [], []
    for name, port in ports:
        if port["direction"] == "inout":
            return ""
        if port["direction"] == "input":
            for i, bit in enumerate(port["bits"]):
                drivers[bit] = ("input", name, i)
    cells = mod.get("cells", {})
    for name, c in cells.items():
        if not c["type"].startswith("$") or c["type"].startswith("$mem"):
            return ""
        for pin, bits in c["connections"].items():
            direction = c.get("port_directions", {}).get(pin)
            if direction not in ("input", "output"):
                return ""
            if direction == "output":
                for i, bit in enumerate(bits):
                    if bit in drivers:
                        return ""
                    drivers[bit] = ("cell", name, pin, i)

    def ref(bit):
        if isinstance(bit, str):
            return bit
        driver = drivers[bit]
        if driver[0] == "input":
            return driver
        _, key, pin, i = driver
        if key not in ids:
            ids[key] = len(queue)
            queue.append(key)
        return ids[key], pin, i

    try:
        for name, port in ports:
            records.append((name, port["direction"], list(map(ref, port["bits"]))))
        for key in queue:
            c = cells[key]
            records.append((c["type"], c.get("parameters", {}),
                            [(p, list(map(ref, bits))) for p, bits in sorted(c["connections"].items())
                             if c["port_directions"][p] == "input"]))
    except KeyError:
        return ""
    return hashlib.sha256(json.dumps(records, sort_keys=True).encode()).hexdigest()


# Restrict rewrites to complete, side-effect-free RHSs. No clock, reset,
# declarations, statement order or pipeline changes. All variants must verify.
_TERM = r"[A-Za-z_]\w*(?:\[\d+(?::\d+)?\])?"
_ASSIGN = re.compile(rf"^([ \t]*(?:assign\s+)?{_TERM}[ \t]*(?:<=|=)[ \t]*)([^;\n]+);", re.M)
_CHAIN = re.compile(rf"{_TERM}(?:\s*([+^&|])\s*{_TERM}){{2,63}}")
_MUX = re.compile(rf"({_TERM})\s*\?\s*\(?\s*({_TERM})\s*([+\-&|^])\s*({_TERM})\s*\)?"
                  rf"\s*:\s*\(?\s*\2\s*\3\s*({_TERM})\s*\)?")
_SHARED = re.compile(rf"({_TERM})\s*([+\-&|^])\s*\(\s*({_TERM})\s*\?\s*({_TERM})\s*:\s*({_TERM})\s*\)")
_PRODUCTS = re.compile(rf"\(\s*({_TERM})\s*&\s*({_TERM})\s*\)\s*\|\s*"
                       rf"\(\s*({_TERM})\s*&\s*({_TERM})\s*\)")
_FACTORED = re.compile(rf"({_TERM})\s*&\s*\(\s*({_TERM})\s*\|\s*({_TERM})\s*\)")


def transform(rtl, mode):
    if mode == "native":
        return rtl
    if mode not in ("balanced", "group4", "share", "parallel"):
        raise ValueError("Unknown topology")
    if "/*" in rtl or "\x60define" in rtl:
        return rtl

    def replace(m):
        lhs, rhs = m[1], m[2].strip()
        if mode == "share" and (v := _PRODUCTS.fullmatch(rhs)):
            left, right = list(v.groups()[:2]), list(v.groups()[2:])
            common = next((x for x in left if x in right), None)
            if not common:
                return m[0]
            left.remove(common)
            right.remove(common)
            expr = f"{common} & ({left[0]} | {right[0]})"
        elif mode == "parallel" and (v := _FACTORED.fullmatch(rhs)):
            expr = f"({v[1]} & {v[2]}) | ({v[1]} & {v[3]})"
        elif mode == "share" and (v := _MUX.fullmatch(rhs)):
            expr = f"{v[2]} {v[3]} ({v[1]} ? {v[4]} : {v[5]})"
        elif mode == "parallel" and (v := _SHARED.fullmatch(rhs)):
            expr = f"{v[3]} ? ({v[1]} {v[2]} {v[4]}) : ({v[1]} {v[2]} {v[5]})"
        elif mode in ("balanced", "group4") and (v := _CHAIN.fullmatch(rhs)):
            op = v[1]
            if len(set(re.findall(r"[+^&|]", rhs))) != 1:
                return m[0]
            terms = [x.strip() for x in rhs.split(op)]
            width = 2 if mode == "balanced" else 4
            if len(terms) <= width:
                return m[0]
            while len(terms) > 1:
                terms = ["(" + f" {op} ".join(terms[i:i+width]) + ")"
                         for i in range(0, len(terms), width)]
            expr = terms[0]
        else:
            return m[0]
        return lhs + expr + ";"
    return _ASSIGN.sub(replace, rtl)


def alternatives(rtl):
    return ["native"] + [mode for mode in ("balanced", "share", "parallel", "group4")
                         if transform(rtl, mode) != rtl]
