# BloodPerf

[![BloodPkg](https://bloodpkg.org/badge/gourmetsushi/bloodperf.svg)](https://bloodpkg.org/pkg/gourmetsushi/bloodperf/)

Inspect and compare the assembly of unstripped Windows x64 Blood builds. Find which functions grew, then time your own command separately. Designed for the Windows assembly gap described in [Blood #2688](https://github.com/anomalyco/blood/issues/2688).

[Download the Windows x64 ZIP](https://github.com/GourmetSushi/BloodPerf/releases/latest/download/BloodPerf-windows-x64.zip). Extract it and open a terminal there. The native Blood parser is unsigned. Use only trusted programs and tools. You need Python 3.11+ and LLVM with `llvm-objdump.exe` in `C:/Program Files/LLVM/bin` (or specify `--llvm PATH` for inspect/compare). No pip installs.

```powershell
python bloodperf.py inspect build/app.exe --fn bloodperf.main
python bloodperf.py inspect build/app.exe --fn bloodperf.main --assembly
python bloodperf.py compare before.exe after.exe --fn .main
```

Replace `before.exe` and `after.exe` with your builds. Inspect and compare invoke LLVM and the bundled native parser, not the target. JSON goes to stdout. Exit 0 means results, 1 no matches, 2 error. `--fn` matches part of the symbol, case sensitive.

On a local build the parser found 1,224 instruction lines, 88 calls and 193 jumps in its own main symbol. These are static counts between labels, including alignment padding and possible data. Compare aggregates symbols after removing trailing 32-character lowercase hex hashes prefixed by `$`. Specializations may merge. Use the same compiler and flags. Counts are not execution frequency or CPU samples. No PDB lookup. Input limit 64 MiB; disassembly rejected above 96 MiB after generation.

### Measure wall time

**Bench executes the supplied .exe** once to warm up and then once per trial. Use a trusted, repeatable workload without destructive side effects. This example runs our parser on a tiny synthetic assembly fixture:

```powershell
python bloodperf.py bench --runs 7 -- build/app.exe sample.asm demo.main
```

Includes process startup, suppresses standard streams, 1 to 100 trials, 60 seconds per invocation. Reports all samples and median/min/max in milliseconds. Not a sandbox or a CPU profiler.

### From source

Windows x64, Blood 0.0.25 (`BLOOD` or PATH), Clang and MinGW-w64 GCC on PATH. `python build.py .` emits LLVM IR, compiles it and links `build/app.exe`. GNU ld can warn about MSVC `.drectve` aliases; the build script explicitly binds the two exit hooks. Run `python test.py` and `python integration.py` from this folder. Report reproducible problems with compiler versions and a minimal non-private example, not proprietary binaries.

Independent project. Original code Apache-2.0; third-party terms in `blood-notices/`.
