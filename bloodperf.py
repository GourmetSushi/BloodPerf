"""BloodPerf: inspect Blood symbols in trusted x64 Windows builds or benchmark a command."""

import json
import os
import re
import statistics
import subprocess as sp
import sys
import tempfile
import time
from argparse import REMAINDER, ArgumentParser
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def binary(path):
    p = Path(path).resolve(strict=True)
    if p.suffix.lower() != ".exe" or not p.is_file():
        raise ValueError("Pass the path to a Windows .exe, not a script")
    return p


def inspect(path, args):
    exe = binary(path)
    tool = Path(args.llvm).resolve(strict=True)
    if exe.stat().st_size > 64 * 1024**2:
        raise ValueError("Maximum executable size is 64 MiB")
    with tempfile.TemporaryDirectory(dir=os.getenv("TMPDIR")) as tmp:
        asm = Path(tmp) / "input.asm"
        with asm.open("wb") as out:
            sp.run(
                [tool, "-d", "--no-show-raw-insn", exe],
                stdout=out,
                check=True,
                timeout=60,
            )
        if asm.stat().st_size > 96 * 1024**2:
            raise ValueError("Disassembly over 96 MiB")
        r = sp.run(
            [ROOT / "build/app.exe", asm, args.fn], capture_output=True, timeout=60
        )
        if r.returncode == 1:
            return []
        if r.returncode != 0:
            raise ValueError(
                "No readable Blood labels. Check that symbols are retained."
            )
        lines = asm.read_text(encoding="utf8").splitlines() if args.assembly else []
        out = []
        for row in r.stdout.decode("utf8").splitlines():
            label, count, calls, jumps = row.rsplit("\t", 3)
            name = label.split("<blood$", 1)[1][:-2]
            out.append(
                dict(
                    symbol=name,
                    instructions=int(count),
                    calls=int(calls),
                    jumps=int(jumps),
                )
            )
        if args.assembly:
            selected = {row["symbol"]: row for row in out}
            cur = None
            for line in lines:
                if line.endswith(">:") and " <" in line:
                    cur = (
                        selected.get(line.split("<blood$", 1)[1][:-2])
                        if "<blood$" in line
                        else None
                    )
                elif cur is not None and ":" in line and line.split(":")[1].strip():
                    cur.setdefault("assembly", []).append(line.strip())
        return sorted(out, key=lambda row: -row["instructions"])


def compare(a, b):
    def counts(rows):
        c = Counter()
        for row in rows:
            c[re.sub(r"\$[0-9a-f]{32}$", "", row["symbol"])] += row["instructions"]
        return c

    left, right = counts(a), counts(b)
    return sorted(
        [
            dict(symbol=k, before=left[k], after=right[k], delta=right[k] - left[k])
            for k in sorted(left.keys() | right.keys())
        ],
        key=lambda r: -abs(r["delta"]),
    )


def bench(args):
    cmd = args.command
    if cmd[:1] == ["--"]:
        cmd = cmd[1:]
    if not cmd or not 1 <= args.runs <= 100:
        raise ValueError("Use 1..100 runs and a trusted .exe after --")
    cmd[0] = binary(cmd[0])
    times = []
    for i in range(args.runs + 1):
        start = time.perf_counter_ns()
        sp.run(
            cmd,
            check=True,
            timeout=60,
            stdin=sp.DEVNULL,
            stdout=sp.DEVNULL,
            stderr=sp.DEVNULL,
        )
        if i:
            times.append((time.perf_counter_ns() - start) / 1e6)
    return dict(
        metric="process wall time including startup",
        runs=args.runs,
        warmups=1,
        median_ms=statistics.median(times),
        min_ms=min(times),
        max_ms=max(times),
        samples_ms=times,
    )


def main():
    p = ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    for op in ["inspect", "compare"]:
        sub = subs.add_parser(op)
        sub.add_argument("file")
        sub.add_argument("--fn", default="")
        sub.add_argument("--llvm", default="C:/Program Files/LLVM/bin/llvm-objdump.exe")
        if op == "compare":
            sub.add_argument("after")
            sub.set_defaults(assembly=False)
        else:
            sub.add_argument("--assembly", action="store_true")
    sub = subs.add_parser(
        "bench", help="Execute a trusted command repeatedly, including a warmup"
    )
    sub.add_argument("--runs", type=int, default=7)
    sub.add_argument("command", nargs=REMAINDER)
    args = p.parse_args()
    try:
        if args.action == "bench":
            result = bench(args)
        else:
            result = inspect(args.file, args)
            if args.action == "compare":
                result = compare(result, inspect(args.after, args))
        print(json.dumps(result, indent=2))
        return 0 if result else 1
    except (OSError, ValueError, sp.SubprocessError, IndexError) as err:
        print(
            json.dumps(
                {
                    "error": type(err).__name__,
                    "detail": str(err)
                    if isinstance(err, (OSError, ValueError))
                    else "Command failed or timed out",
                }
            )
        )
        return 2


if __name__ == "__main__":
    sys.exit(main())
