#!/usr/bin/env python3
"""A `yosys` command line on top of the pyosys wheel (native Yosys + its bundled yosys-abc).

The course evaluates with the current Yosys release (0.70).  Ubuntu's apt package is far older and
building Yosys needs bison/flex; YosysHQ's `pyosys` wheel ships a native libyosys plus yosys-abc, so

    python3 -m pip install pyosys==0.70
    # rtl_agent/tools.env
    YOSYS_BIN=/abs/path/to/rtl_agent/tools/pyosys_yosys.py
    YOSYS_ABC_BIN=<output of: python3 tools/pyosys_yosys.py --abc-path>

gives the exact 0.70 synthesis/ABC behaviour with no compiler.  Only the options rtl_agent uses are
implemented: -V, -q, -p <commands>, -s <script.ys>; `--abc-path` prints the bundled ABC binary.
The interpreter running this file must be the one pyosys was installed into (venv: activate it, or
put the venv python in the shebang).
"""
import os
import sys


def main(argv):
    if argv[:1] == ["--abc-path"]:
        import pyosys  # noqa: F401  (sets sys._pyosys_abc)
        print(getattr(sys, "_pyosys_abc", ""))
        return 0
    quiet, commands = False, []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "-V":
            from pyosys import libyosys as ys
            print(ys.yosys_maybe_version())
            return 0
        if a == "-q":
            quiet = True
        elif a == "-p" and i + 1 < len(argv):
            commands.append(argv[i + 1])
            i += 1
        elif a == "-s" and i + 1 < len(argv):
            # like `yosys -s`: one command per line, '#' comments (the `script` pass would keep
            # quote characters of a quoted path, so read the file here)
            try:
                with open(argv[i + 1], encoding="utf-8") as fh:
                    lines = fh.read().splitlines()
            except OSError as exc:
                print(f"ERROR: Can't open script file `{argv[i + 1]}' for reading: {exc}", file=sys.stderr)
                return 1
            commands += [ln for ln in (x.split("#", 1)[0].strip() for x in lines) if ln]
            i += 1
        else:
            print(f"ERROR: pyosys_yosys.py: unsupported argument {a!r} (supported: -V -q -p -s)",
                  file=sys.stderr)
            return 1
        i += 1
    from pyosys import libyosys as ys
    if quiet:
        # like `yosys -q`: keep errors (stderr), drop the log on stdout
        sys.stdout.flush()
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, 1)
    design = ys.Design()
    for command in commands:
        ys.run_pass(command, design)   # a Yosys ERROR exits the process with status 1
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
