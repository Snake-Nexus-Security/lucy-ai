from core.router import route, token_limit
from core.source_inspector import project_map, read_function
from learning.corrections import exact_correction, retrieve_corrections
from learning.retrieval import retrieve_chunks
from learning.verified import retrieve_verified
from learning.statistics import education_summary


class Orchestrator:

    def prepare(self, question):
        mode = route(question)

        plan = {
            "mode": mode,
            "answer": None,
            "context": [],
            "errors": [],
            "token_limit": token_limit(mode)
        }

        print(f"[PATH] {mode.upper()}")

        approved = exact_correction(question)

        if approved is not None:
            plan["answer"] = approved
            return plan

        if mode == "academy":
            plan["answer"] = education_summary()
            return plan

        if mode in ("technical", "programming", "review"):
            providers = [
                ("APPROVED CORRECTIONS", retrieve_corrections),
                ("VERIFIED KNOWLEDGE", retrieve_verified),
                ("TECHNICAL REFERENCES", retrieve_chunks)
            ]

            for name, provider in providers:
                try:
                    evidence = provider(question)

                    if evidence:
                        plan["context"].append(
                            f"{name}:\n{evidence[:1500]}"
                        )
                        print(f"[CONNECTED] {name}")

                except Exception as error:
                    plan["errors"].append(f"{name}: {error}")
                    print(f"[SUBSYSTEM ERROR] {name}: {error}")

        return plan


    def validate_answer(self, answer, mode, question=""):
        import re

        if mode != "programming":
            return answer

        from learning.assessment import assess

        blocks = re.findall(
            r"```(python|py|cpp|c\+\+)\s*\n(.*?)```",
            answer,
            flags=re.DOTALL | re.IGNORECASE
        )

        if not blocks:
            return answer + "\n\n[LAB] No supported code verified."

        results = []

        for index, (language, source) in enumerate(blocks[:3], 1):

            language = (
                "python" if language.lower() in ("python", "py")
                else "cpp"
            )

            target = "native"

            if language == "cpp" and re.search(
                r"heap_caps_|MALLOC_CAP_",
                source
            ):
                target = "esp32s3"

            try:
                result = assess(
                    source,
                    language=language,
                    target=target
                )

                status = "PASS" if result["passed"] else "FAIL"

                results.append(
                    f"[LAB {status}] Block {index}: "
                    f"{language} / {target}"
                )

                results.append(
                    "[VERIFICATION] "
                    + result["verification_level"]
                )

                if not result["passed"]:
                    for name, check in result["checks"].items():
                        if not check["passed"]:
                            results.append(
                                f"[CHECK FAILED] {name}: "
                                + str(check)[:1000]
                            )

            except Exception as error:
                results.append(
                    f"[LAB ERROR] Block {index}: {error}"
                )

        if len(blocks) > 3:
            results.append(
                "[LAB] Additional blocks not verified."
            )

        return answer + "\n\n" + "\n".join(results) + (
            "\nVerification is limited to the listed checks. "
            "Full functional correctness is not established."
        )



    def education_command(self, question):
        command = question.strip().lower()

        if command.startswith("/examine "):
            from learning.dynamic_exam import examine_topic
            from learning.engine import available_ram
            from pathlib import Path
            import fcntl

            topic = question.strip()[9:].strip()

            if not topic:
                return "Sir, specify an indexed subject."

            if available_ram() < 2500:
                return "Sir, insufficient available RAM."

            base = Path(__file__).resolve().parents[1]
            (base / "cache").mkdir(exist_ok=True)

            with (base / "cache/night-academy.lock").open("a") as lock:
                try:
                    fcntl.flock(
                        lock,
                        fcntl.LOCK_EX | fcntl.LOCK_NB
                    )
                except BlockingIOError:
                    return "Sir, another education operation is active."

                result = examine_topic(topic)

            if result is None:
                return "Sir, insufficient indexed examination material."

            status = "passed" if result["passed"] else "failed"

            return (
                f"Sir, the source extraction examination {status}. "
                "This does not establish verified mastery."
            )


        supported = {
            "/education",
            "/research",
            "/revision",
            "/practical",
            "/academy"
        }

        if command not in supported:
            return None

        from learning.statistics import education_summary

        if command == "/education":
            return education_summary()

        import fcntl
        from pathlib import Path
        from learning.engine import available_ram

        base = Path(__file__).resolve().parents[1]

        if available_ram() < 2500:
            return (
                "Sir, insufficient available RAM. "
                "Education operation cancelled."
            )

        if command == "/academy":
            from learning.night_academy import run
            run(max_cycles=1)
            return (
                "Sir, the Academy request has returned. "
                "Consult the session log for results.\n"
                + education_summary()
            )

        (base / "cache").mkdir(exist_ok=True)

        with (base / "cache/night-academy.lock").open("a") as lock:
            try:
                fcntl.flock(
                    lock,
                    fcntl.LOCK_EX | fcntl.LOCK_NB
                )
            except BlockingIOError:
                return "Sir, another Academy operation is active."

            print("[EDUCATION PATH]", command, flush=True)

            if command == "/research":
                from learning.researcher import run
                run(limit=1)

            elif command == "/revision":
                from learning.revision_runner import run
                run(limit=2)

            elif command == "/practical":
                from learning.academy import run
                run()

        return (
            "Sir, the requested education operation has returned. "
            "Review the terminal results for individual outcomes.\n"
            + education_summary()
        )

    def architecture(self):
        return project_map()

    def inspect(self, filename, function):
        return read_function(filename, function)

    def review(self, filename, function):
        from core.self_review import review_function
        return review_function(filename, function)


orchestrator = Orchestrator()
