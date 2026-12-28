"""Windows x64 fallback when the Microsoft SDK is absent. No global changes."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else Path.cwd()
if not (ROOT / "package.blood").is_file():
    raise SystemExit("Run in a trusted Blood package or pass its folder")


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


if __name__ == "__main__":
    blood = (
        os.getenv("BLOOD")
        or shutil.which("blood")
        or str(Path.home() / ".blood/extract/bin/blood.exe")
    )
    clang = shutil.which("clang") or "C:/Program Files/LLVM/bin/clang.exe"
    dest = ROOT / "build"
    dest.mkdir(exist_ok=True, parents=True)
    run(blood, "check")
    with tempfile.TemporaryDirectory(dir=dest) as directory:
        tmp = Path(directory)
        run(blood, "build", "--emit", "ir", "-o", tmp / "ir")
        objects = []
        for src in sorted((tmp / "ir").glob("*.ll")):
            obj = tmp / (src.stem + ".o")
            run(
                clang,
                "-target",
                "x86_64-w64-windows-gnu",
                "-Wno-override-module",
                "-O2",
                "-c",
                src,
                "-o",
                obj,
            )
            objects.append(obj)
        # GNU ld ignores MSVC /alternatename. Resolve these two Blood runtime
        # hooks to the very defaults that the generated .drectve requests.
        aliases = [
            "-Wl,--defsym," + name + "=__blood_default_" + name
            for name in (
                "blood_restore_abnormal_exit",
                "blood_restore_abnormal_exit_async",
            )
        ]
        run(
            "gcc",
            *objects,
            "-o",
            tmp / "app.exe",
            "-lws2_32",
            "-lbcrypt",
            "-lsynchronization",
            *aliases,
        )
        (tmp / "app.exe").replace(dest / "app.exe")
        print("BUILT", dest / "app.exe")
