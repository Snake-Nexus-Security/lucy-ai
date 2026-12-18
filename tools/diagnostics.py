#!/usr/bin/env python3

import ast
import json
import sqlite3
import shutil
import subprocess
import sys
import os

from collections import Counter
from pathlib import Path
from datetime import datetime
from urllib.request import urlopen

BASE = Path(__file__).resolve().parents[1]

ISSUES = []
MODULES = {}
GRAPH = {}
CONNECTIVITY = {}
SKIPPED = []

ROOT_FILES = ["brain.py", "lucy.py", "scheduler.py"]
DIRECTORIES = ["core", "learning", "intelligence", "interfaces"]

EXPECTED = [
    "brain.py",
    "core/router.py",
    "core/orchestrator.py",
    "core/identity.py",
    "core/relevance.py",
    "core/voice.py",
    "core/source_inspector.py",
    "core/self_review.py",
    "config/identity.txt",
    "learning/engine.py",
    "learning/retrieval.py",
    "learning/corrections.py",
    "learning/verified.py",
    "learning/statistics.py",
    "learning/night_academy.py",
    "intelligence/compiler.py",
    "intelligence/sdk.py",
    "memory/lucy.db"
]


def report(level, component, message):
    ISSUES.append({
        "level": level,
        "component": component,
        "message": message
    })

    print(f"[{level}] {component}: {message}")


def section(name):
    print("\n" + "=" * 65)
    print(name)
    print("=" * 65)


def discover():
    files = [
        BASE / name for name in ROOT_FILES
        if (BASE / name).is_file()
    ]

    for directory in DIRECTORIES:
        files.extend(
            (BASE / directory).rglob("*.py")
        )

    for path in sorted(set(files)):
        if "__pycache__" in path.parts:
            continue

        relative = path.relative_to(BASE)

        name = ".".join(
            relative.with_suffix("").parts
        )

        if name.endswith(".__init__"):
            name = name[:-9]

        MODULES[name] = path

    print(f"[DISCOVERED] {len(MODULES)} Python modules")


def inspect_components():
    section("1. REQUIRED COMPONENTS")

    for name in EXPECTED:
        if (BASE / name).exists():
            print("[PASS]", name)
        else:
            report("ERROR", name, "Required component missing")


def inspect_source():
    section("2. SOURCE CODE ANALYSIS")

    for name, path in MODULES.items():
        GRAPH[name] = set()

        try:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(path))
            compile(source, str(path), "exec")

        except Exception as error:
            report("ERROR", name, str(error))
            continue

        functions = [
            node.name for node in tree.body
            if isinstance(node, (
                ast.FunctionDef,
                ast.AsyncFunctionDef
            ))
        ]

        print(f"[PASS] {name}: {len(source.splitlines())} lines")

        for function, count in Counter(functions).items():
            if count > 1:
                report(
                    "WARNING", name,
                    f"Duplicate top-level function: {function}"
                )

        imports = []

        for node in ast.walk(tree):

            if isinstance(node, ast.Import):
                imports.extend(
                    alias.name for alias in node.names
                )

            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    continue

                if node.module:
                    imports.append(node.module)

            elif isinstance(node, ast.ExceptHandler):
                if node.type is None:
                    report(
                        "WARNING", name,
                        f"Line {node.lineno}: bare exception handler"
                    )

                if all(
                    isinstance(item, ast.Pass)
                    for item in node.body
                ):
                    report(
                        "WARNING", name,
                        f"Line {node.lineno}: exception silently ignored"
                    )

            elif isinstance(node, ast.Call):

                if isinstance(node.func, ast.Name):
                    if node.func.id in ("eval", "exec"):
                        report(
                            "REVIEW", name,
                            f"Line {node.lineno}: {node.func.id}()"
                        )

                if isinstance(node.func, ast.Attribute):
                    if node.func.attr == "system":
                        report(
                            "REVIEW", name,
                            f"Line {node.lineno}: system command"
                        )

                for keyword in node.keywords:
                    if (
                        keyword.arg == "shell"
                        and isinstance(keyword.value, ast.Constant)
                        and keyword.value.value is True
                    ):
                        report(
                            "WARNING", name,
                            f"Line {node.lineno}: shell=True"
                        )

        for dependency in imports:
            if dependency in MODULES:
                GRAPH[name].add(dependency)

            elif dependency.startswith(
                ("core.", "learning.", "intelligence.", "interfaces.")
            ):
                report(
                    "ERROR", name,
                    f"Unresolved local import: {dependency}"
                )


def inspect_connections():
    section("3. SYSTEM CONNECTIONS")

    incoming = Counter()

    for module, dependencies in GRAPH.items():
        for dependency in dependencies:
            incoming[dependency] += 1
            print(f"[LINK] {module} -> {dependency}")

    entrypoints = {"brain", "lucy", "scheduler"}
    reachable = set()

    def visit(name):
        if name in reachable:
            return

        reachable.add(name)

        for dependency in GRAPH.get(name, set()):
            visit(dependency)

    for entry in entrypoints:
        if entry in MODULES:
            visit(entry)

    intentional = {
        "interfaces.animations.mouth": "PAUSED GUI",
        "interfaces.gui.lucy_gui": "PAUSED GUI",
        "learning.autonomous": "LEGACY ENGINE",
        "learning.autonomous_academy": "ALTERNATIVE ACADEMY",
        "learning.continuous": "LEGACY CONTINUOUS LOOP",
        "learning.examination": "STANDALONE EXAM",
        "learning.examination_002": "STANDALONE EXAM",
        "learning.overnight": "LEGACY NIGHT ENGINE"
    }

    for module in MODULES:
        if module not in reachable:
            if module in intentional:
                print(
                    f"[{intentional[module]}] {module}"
                )
                continue

            report(
                "REVIEW", module,
                "Not reachable through detected entrypoint imports; "
                "may be standalone or dynamically loaded"
            )

    CONNECTIVITY.update(reachable=len(reachable), total=len(MODULES),
                        intentional={m: intentional[m] for m in intentional if m in MODULES and m not in reachable})
    print(
        f"\n[CONNECTED] {len(reachable)}/{len(MODULES)} "
        "modules reachable through static imports"
    )


def inspect_cycles():
    section("4. CIRCULAR DEPENDENCIES")

    visited = set()
    active = []
    cycles = set()

    def walk(module):
        if module in active:
            index = active.index(module)
            cycle = tuple(active[index:] + [module])

            if cycle not in cycles:
                cycles.add(cycle)
                report(
                    "REVIEW", module,
                    "Potential cycle: " + " -> ".join(cycle)
                )

            return

        if module in visited:
            return

        active.append(module)

        for dependency in GRAPH.get(module, set()):
            walk(dependency)

        active.pop()
        visited.add(module)

    for module in GRAPH:
        walk(module)

    if not cycles:
        print("[PASS] No static import cycles detected")


def inspect_databases():
    section("5. MEMORY AND EDUCATION DATABASES")

    databases = sorted((BASE / "memory").glob("*.db"))

    if not databases:
        report("ERROR", "memory", "No databases discovered")

    for path in databases:
        db = None

        try:
            db = sqlite3.connect(
                path.resolve().as_uri() + "?mode=ro",
                uri=True,
                timeout=5
            )

            db.execute("PRAGMA query_only = ON")

            integrity = db.execute(
                "PRAGMA quick_check"
            ).fetchall()

            if integrity != [("ok",)]:
                report("ERROR", path.name, str(integrity))
            else:
                print(f"[PASS] {path.name}: integrity OK")

            tables = db.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' "
                "AND name NOT LIKE 'sqlite_%'"
            ).fetchall()

            for (table,) in tables:
                safe_name = table.replace('"', '""')

                count = db.execute(
                    f'SELECT COUNT(*) FROM "{safe_name}"'
                ).fetchone()[0]

                print(f"  {table}: {count} records")

        except Exception as error:
            report("ERROR", path.name, str(error))

        finally:
            if db is not None:
                db.close()


def inspect_neural_engine():
    section("6. NEURAL ENGINE")

    try:
        with urlopen(
            "http://127.0.0.1:11434/api/tags",
            timeout=5
        ) as response:
            data = json.load(response)

        models = [
            model["name"]
            for model in data.get("models", [])
        ]

        print("[PASS] Ollama API responding")

        for model in models:
            print("[MODEL]", model)

        if "lucy:latest" not in models:
            report(
                "ERROR", "Ollama",
                "Primary Lucy model missing"
            )

    except Exception as error:
        report("ERROR", "Ollama", str(error))


def inspect_tools():
    section("7. ENGINEERING TOOLS")

    for name in ["g++", "bwrap", "aplay", "ollama"]:
        location = shutil.which(name)

        if location:
            print(f"[PASS] {name}: {location}")
        else:
            report(
                "WARNING", name,
                "Executable unavailable"
            )

    ruff = shutil.which("ruff")

    if ruff:
        print("\n[STATIC LINTER] Running Ruff")

        files = [str(path) for path in MODULES.values()]

        try:
            result = subprocess.run(
                [
                    ruff, "check",
                    "--isolated",
                    "--no-cache",
                    "--select", "F401,F811,F821,F823",
                    "--output-format", "json",
                    *files
                ],
                capture_output=True,
                text=True,
                timeout=60,
                cwd=BASE
            )

            findings = json.loads(result.stdout)

            for finding in findings:
                report(
                    "REVIEW",
                    finding["filename"],
                    f"Line {finding['location']['row']}: "
                    f"{finding['code']} {finding['message']}"
                )

            if not findings:
                print("[PASS] Selected Ruff checks passed")

        except Exception as error:
            report("WARNING", "Ruff", str(error))

    else:
        SKIPPED.append("Ruff unavailable: undefined-name and unused-import checks not run")
        print(
            "[SKIPPED] Ruff unavailable. "
            "No additional packages installed."
        )


def inspect_hardware():
    section("8. HARDWARE AND RESOURCE HEALTH")

    print("CPU threads:", os.cpu_count())
    print("Load averages:", os.getloadavg())

    memory = Path("/proc/meminfo").read_text()

    for line in memory.splitlines():
        if line.startswith((
            "MemTotal:", "MemAvailable:",
            "SwapTotal:", "SwapFree:"
        )):
            print(line)

    disk = shutil.disk_usage(BASE)

    print(f"Free storage: {disk.free / 1024**3:.2f} GiB")

    temperatures = []

    for device in Path("/sys/class/hwmon").glob("hwmon*"):
        try:
            if (device / "name").read_text().strip() == "coretemp":
                for sensor in device.glob("temp*_input"):
                    temp = int(sensor.read_text()) / 1000
                    temperatures.append(temp)

        except (OSError, ValueError):
            continue

    if temperatures:
        highest = max(temperatures)
        print(f"CPU temperature: {highest:.1f} C")

        if highest >= 80:
            report(
                "WARNING", "CPU",
                "Temperature at or above test safety threshold"
            )
    else:
        print("[SKIPPED] CPU temperature unavailable")


def save_report():
    section("9. FINAL DIAGNOSTIC SUMMARY")

    totals = Counter(
        issue["level"] for issue in ISSUES
    )

    for level in ["ERROR", "WARNING", "REVIEW"]:
        print(f"{level}: {totals[level]}")

    print("Modules inspected:", len(MODULES))
    print("Total findings:", len(ISSUES))

    destination = BASE / "reports"
    destination.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    path = destination / f"diagnostics-{timestamp}.json"

    path.write_text(
        json.dumps({
            "timestamp": timestamp,
            "modules": len(MODULES),
            "summary": {level: totals[level] for level in ("ERROR", "WARNING", "REVIEW")},
            "connectivity": CONNECTIVITY,
            "skipped": SKIPPED,
            "dependencies": {
                name: sorted(values)
                for name, values in GRAPH.items()
            },
            "findings": ISSUES
        }, indent=2)
    )

    print("\n[REPORT SAVED]", path)
    print("[COMPLETE] No application source files modified")

    return 1 if totals["ERROR"] else 0


def main():
    print("=" * 65)
    print(" SNAKE NEXUS SECURITY")
    print(" LUCY AUTOMATED DIAGNOSTICS v2.0")
    print(" READ-ONLY SYSTEM AUDIT")
    print("=" * 65)

    discover()

    checks = [
        inspect_components,
        inspect_source,
        inspect_connections,
        inspect_cycles,
        inspect_databases,
        inspect_neural_engine,
        inspect_tools,
        inspect_hardware
    ]

    for check in checks:
        try:
            check()
        except Exception as error:
            report("ERROR", check.__name__, str(error))

    return save_report()


if __name__ == "__main__":
    sys.exit(main())
