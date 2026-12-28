import pathlib
import subprocess as sp
import tempfile

if not __debug__:
    raise SystemExit("Do not run with -O")
exe = pathlib.Path("build/app.exe").resolve()
fixture = "000000001 <blood$toy.main$123>:\n    1: movq %rax, %rdx\n    4: callq 0x10 <foo>\n    6: jne 0x1\n    8: retq\n000000009 <foo>:\n    9: retq\n"

scratch = tempfile.TemporaryDirectory(dir=pathlib.Path.cwd())
f = pathlib.Path(scratch.name) / "fixture.asm"
f.write_text(fixture)
for name, status in [("toy.main", 0), ("none", 1)]:
    r = sp.run([exe, f, name], capture_output=True)
    assert r.returncode == status, r
    if status == 0:
        assert r.stdout.strip().split(b"\t")[-3:] == [b"4", b"1", b"1"], r
f.write_text("garbage")
assert sp.run([exe, f, "toy"], capture_output=True).returncode == 2
print("Native cases passed")
f.write_text(
    fixture
    + "000000010 <blood$toy.other>:\n  10: nop\n  11: retq\nDisassembly of section .data:\n"
)
lines = sp.check_output([exe, f, "toy."]).splitlines()
assert len(lines) == 2 and lines[-1].split(b"\t")[-3:] == [b"2", b"0", b"0"]
