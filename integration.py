import json
from bloodperf import compare
import subprocess as sp
import sys

if not __debug__:
    raise SystemExit("Do not run with -O")


def run(*args, code=0):
    r = sp.run(
        [sys.executable, "-B", "bloodperf.py", *args], capture_output=True, timeout=60
    )
    assert r.returncode == code, r.stderr
    return json.loads(r.stdout)


app = "build/app.exe"
rows = run("inspect", app, "--fn", "bloodperf.main")
assert rows and rows[0]["instructions"] > 0
assert not run("inspect", app, "--fn", "nonexistent_name", code=1)
assert all(r["delta"] == 0 for r in run("compare", app, app))
assert run("bench", "--runs", "3", "--", app, "sample.asm", "demo.main")["runs"] == 3
run("inspect", "test.py", code=2)
run("bench", "--runs", "1", "--", "test.py", code=2)
print("Integration tests passed")

rows = run("inspect", app, "--fn", "bloodperf.main", "--assembly")
assert len(rows[0]["assembly"]) == rows[0]["instructions"]
assert compare(
    [dict(symbol="main$" + "a" * 32, instructions=4)],
    [dict(symbol="main$" + "b" * 32, instructions=6)],
) == [dict(symbol="main", before=4, after=6, delta=2)]
