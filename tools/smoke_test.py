#!/usr/bin/env python3
"""Build the addons jar, install it into the smoke-test server, and boot it.

Steps:
  1. gradlew build (relocated jar in build/libs)
  2. copy the jar into G:/projects/enigmatic-ports-smoke/mods
  3. run the smoke server (run-smoke.py) and wait for "Done ("
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parent
GRADLE = PROJECT / ("gradlew.bat" if sys.platform == "win32" else "gradlew")
SMOKE = pathlib.Path("G:/projects/enigmatic-ports-smoke")
MODS_DIR = "G:/projects/prominence-ii-local/mods"
JAR_GLOB = "enigmatic-addons-fabric-*.jar"


def main() -> int:
    print("== building jar ==", flush=True)
    build = subprocess.run(
        [str(GRADLE), "build", f"-PprominenceModsDir={MODS_DIR}", "--console=plain"],
        cwd=PROJECT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace",
    )
    print(build.stdout[-3000:])
    if build.returncode != 0:
        print("BUILD FAILED")
        return 1

    jars = sorted((PROJECT / "build/libs").glob(JAR_GLOB))
    if not jars:
        print("no built jar found")
        return 1
    jar = jars[-1]
    target = SMOKE / "mods" / jar.name
    shutil.copy2(jar, target)
    print(f"copied {jar.name} -> {target}", flush=True)

    print("== running smoke server ==", flush=True)
    smoke = subprocess.run(
        [sys.executable, str(SMOKE / "run-smoke.py")],
        cwd=SMOKE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace", timeout=300,
    )
    print(smoke.stdout[-4000:])
    if smoke.returncode != 0:
        print("SMOKE TEST FAILED")
        return 1

    log = (SMOKE / "smoke.log").read_text(encoding="utf-8", errors="replace")
    errors = [line for line in log.splitlines() if "/ERROR]" in line or "Exception" in line]
    print(f"server reached Done. Error lines in log: {len(errors)}")
    for line in errors[:20]:
        print("  " + line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
