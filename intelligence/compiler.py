import subprocess
import tempfile
import resource
from pathlib import Path


def resource_limits():
    resource.setrlimit(resource.RLIMIT_CPU, (20, 20))
    resource.setrlimit(resource.RLIMIT_AS, (1024**3, 1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1024**2, 1024**2))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def verify_code(code, language="cpp"):
    if language not in ("cpp", "python"):
        raise ValueError("Unsupported language")

    if len(code.encode()) > 65536:
        raise ValueError("Source exceeds laboratory limit")

    with tempfile.TemporaryDirectory(prefix="lucy-lab-") as tmp:
        work = Path(tmp)

        if language == "cpp":
            filename = "test.cpp"
            command = [
                "/usr/bin/g++",
                "-std=c++17",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-fsyntax-only",
                "/work/test.cpp"
            ]
        else:
            filename = "test.py"
            command = [
                "/usr/bin/python3",
                "-I",
                "-m",
                "py_compile",
                "/work/test.py"
            ]

        (work / filename).write_text(code)

        sandbox = [
            "/usr/bin/bwrap",
            "--unshare-all",
            "--die-with-parent",
            "--new-session",
            "--clearenv",
            "--setenv", "PATH", "/usr/bin",
            "--setenv", "HOME", "/tmp",
            "--ro-bind", "/usr", "/usr",
            "--symlink", "usr/lib", "/lib",
            "--symlink", "usr/lib64", "/lib64",
            "--proc", "/proc",
            "--dev", "/dev",
            "--tmpfs", "/tmp",
            "--bind", tmp, "/work",
            "--chdir", "/work",
            "--"
        ]

        try:
            with tempfile.TemporaryFile() as output:
                result = subprocess.run(
                    sandbox + command,
                    stdout=output,
                    stderr=subprocess.STDOUT,
                    timeout=30,
                    preexec_fn=resource_limits
                )

                output.seek(0)
                diagnostics = output.read(16384).decode(
                    errors="replace"
                )

            return {
                "passed": result.returncode == 0,
                "language": language,
                "returncode": result.returncode,
                "diagnostics": diagnostics,
                "verification": "syntax-only"
            }

        except (subprocess.TimeoutExpired, OSError) as error:
            return {
                "passed": False,
                "language": language,
                "diagnostics": str(error),
                "verification": "syntax-only"
            }


if __name__ == "__main__":
    tests = [
        ("cpp", "int main() { return 0; }"),
        ("cpp", "int main() { return unknown; }"),
        ("python", "print('Lucy Academy')"),
        ("python", "def broken(")
    ]

    for language, code in tests:
        result = verify_code(code, language)
        print("\nLanguage:", language)
        print("Source:", code)
        print("Passed:", result["passed"])
        print("Diagnostics:", result["diagnostics"])
