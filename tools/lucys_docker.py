#!/usr/bin/env python3

import json
import os
import shutil
import subprocess
import sys
import sqlite3

from pathlib import Path
from datetime import datetime
from urllib.request import urlopen

BASE = Path(__file__).resolve().parents[1]
PYTHON = sys.executable

GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
RESET = "\033[0m"

COMPONENTS = [
    "brain.py",
    "lucy.py",
    "scheduler.py",
    "core",
    "learning",
    "intelligence",
    "interfaces",
    "config",
    "tools"
]


def banner():
    print("\033[2J\033[H", end="") if sys.stdout.isatty() else None

    print(GREEN + "=" * 60)
    print("                  LUCY'S DOCKER")
    print("              SNAKE NEXUS SECURITY")
    print("         NEURAL DIAGNOSTICS & REPAIR v2.0.2")
    print("=" * 60 + RESET)


def pause():
    input("\nPress ENTER to continue...")


def latest_report():
    reports = sorted(
        (BASE / "reports").glob("diagnostics-*.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True
    )

    if not reports:
        return None

    return json.loads(reports[0].read_text())


def run_diagnostics():
    script = BASE / "tools/diagnostics.py"

    if not script.exists():
        print(RED + "Diagnostic engine missing." + RESET)
        return

    subprocess.run(
        [PYTHON, "-u", str(script)],
        cwd=BASE
    )


def show_findings(level=None, keyword=None):
    data = latest_report()

    if not data:
        print("Run complete diagnostics first.")
        return

    found = 0

    for issue in data.get("findings", []):
        if level and issue["level"] != level:
            continue

        if keyword and keyword.lower() not in (
            issue["message"].lower()
        ):
            continue

        print(
            f"\n[{issue['level']}] "
            f"{issue['component']}"
        )
        print(issue["message"])
        found += 1

    print(f"\nTotal matching findings: {found}")


def database_check():
    for path in sorted((BASE / "memory").glob("*.db")):
        try:
            with sqlite3.connect(
                path.resolve().as_uri() + "?mode=ro",
                uri=True,
                timeout=5
            ) as db:

                rows = db.execute(
                    "PRAGMA quick_check"
                ).fetchall()

                print(path.name, "->", rows)

        except Exception as error:
            print(RED + str(error) + RESET)


def neural_check():
    try:
        with urlopen(
            "http://127.0.0.1:11434/api/tags",
            timeout=5
        ) as response:

            data = json.load(response)

        print(GREEN + "Ollama API operational" + RESET)

        for model in data.get("models", []):
            print("[MODEL]", model["name"])

    except Exception as error:
        print(RED + str(error) + RESET)


def hardware_check():
    commands = [
        ["free", "-h"],
        ["uptime"],
        ["sensors"],
        ["df", "-h", str(BASE)],
        [
            "systemctl", "show", "ollama.service",
            "-p", "CPUQuotaPerSecUSec"
        ]
    ]

    for command in commands:
        if shutil.which(command[0]):
            subprocess.run(command)
            print()


def suggest_fix(issue):
    message = issue["message"].lower()

    if "unresolved local import" in message:
        return (
            "Check the imported module path, missing "
            "source file and import spelling."
        )

    if "not reachable" in message:
        return (
            "Determine whether this is a standalone tool. "
            "If required at runtime, connect its existing "
            "entry point through the orchestrator."
        )

    if "potential cycle" in message:
        return (
            "Inspect both modules. Move shared functionality "
            "into an existing common component or defer "
            "imports where appropriate."
        )

    if "duplicate" in message:
        return (
            "Compare the duplicate definitions and "
            "preserve the intended implementation."
        )

    if "f821" in message:
        return (
            "Undefined name. Check missing imports, "
            "variable names and scope."
        )

    if "f401" in message:
        return (
            "Unused import. Confirm whether its subsystem "
            "is disconnected before removing it."
        )

    if "exception" in message:
        return (
            "Catch specific exceptions and provide "
            "meaningful diagnostic logging."
        )

    if "shell=true" in message:
        return (
            "Prefer subprocess argument lists and "
            "validate all external input."
        )

    if "required component missing" in message:
        return (
            "Locate the component in an existing backup "
            "before attempting restoration."
        )

    if "integrity" in message:
        return (
            "Preserve the database and investigate "
            "a verified SQLite backup. Do not delete it."
        )

    return (
        "Inspect the affected source and reproduce "
        "the finding before applying a repair."
    )


def repair_suggestions():
    data = latest_report()

    if not data:
        print("Run diagnostics first.")
        return

    priorities = {"ERROR": 0, "WARNING": 1, "REVIEW": 2}

    findings = sorted(
        data.get("findings", []),
        key=lambda item: priorities.get(item["level"], 3)
    )

    for number, issue in enumerate(findings, 1):
        print("\n" + "-" * 55)

        print(
            f"[REPAIR {number}] "
            f"{issue['level']} - {issue['component']}"
        )

        print("Problem:", issue["message"])
        print("Suggested fix:", suggest_fix(issue))

    if not findings: print("No unresolved static findings. Runtime checks remain separate.")
    print("\nNo repairs applied automatically.")


def backup():
    timestamp = datetime.now().strftime(
        "%Y%m%d-%H%M%S-%f"
    )

    destination = BASE / "backups" / (
        "docker-" + timestamp
    )

    destination.mkdir(parents=True)

    for name in COMPONENTS:
        source = BASE / name
        target = destination / name

        if source.is_dir():
            shutil.copytree(
                source, target,
                ignore=shutil.ignore_patterns(
                    "__pycache__", "*.pyc"
                )
            )

        elif source.is_file():
            shutil.copy2(source, target)

    memory = destination / "memory"
    memory.mkdir()

    for path in (BASE / "memory").glob("*.db"):
        source_db = sqlite3.connect(
            path.resolve().as_uri() + "?mode=ro",
            uri=True
        )

        target_db = sqlite3.connect(memory / path.name)

        try:
            source_db.backup(target_db)

            result = target_db.execute(
                "PRAGMA quick_check"
            ).fetchall()

            if result != [("ok",)]:
                raise RuntimeError(str(result))

            print("[BACKUP VERIFIED]", path.name)

        finally:
            target_db.close()
            source_db.close()

    print(GREEN + f"\nBackup saved: {destination}" + RESET)

    return destination


def restore():
    snapshots = sorted(
        (BASE / "backups").glob("docker-*"),
        reverse=True
    )

    if not snapshots:
        print("No Docker checkpoints found.")
        return

    for index, path in enumerate(snapshots, 1):
        print(f"{index}. {path.name}")

    try:
        selection = int(input("Select checkpoint: "))

        if not 1 <= selection <= len(snapshots):
            raise ValueError

        selected = snapshots[selection - 1]

    except ValueError:
        print("Invalid selection.")
        return

    print("\nSource and configuration restore only.")
    print("Permanent memory will remain untouched.")
    print("Stop all Lucy processes before restoring.")

    if input("Type RESTORE to confirm: ") != "RESTORE":
        print("Cancelled.")
        return

    backup()

    for name in COMPONENTS:
        source = selected / name
        destination = BASE / name

        if source.is_dir():
            shutil.copytree(
                source, destination,
                dirs_exist_ok=True
            )

        elif source.is_file():
            shutil.copy2(source, destination)

    print("[COMPLETE] Checkpoint files restored.")
    print("Files added since the checkpoint were retained.")


def regression_tests():
    script = """
from core.router import route
from core.relevance import relevant
from core.source_inspector import project_map

assert route("Hello Lucy") == "conversation"
assert route("Write Python code") == "programming"
assert route("Explain SQL. Do not write code.") == "review"

print("[PASS] Intent router")

assert not relevant(
    "SQLite database rowcount",
    "Embedded computing",
    "Memory management"
)

print("[PASS] Relevance filter")

modules = project_map()
errors = [m for m in modules if "error" in m]

assert not errors, errors

print("[PASS] Source inspection")
print("[MODULES]", len(modules))
"""

    result = subprocess.run(
        [PYTHON, "-c", script],
        cwd=BASE
    )

    if result.returncode == 0:
        print(GREEN + "[PASS] Regression tests" + RESET)
    else:
        print(RED + "[FAIL] Regression tests" + RESET)


def reports():
    for path in sorted(
        (BASE / "reports").glob("diagnostics-*.json"),
        reverse=True
    ):
        print(path.name)


def start_lucy():
    subprocess.run(
        [PYTHON, "-u", str(BASE / "brain.py")],
        cwd=BASE
    )


MENU = {
    "1": ("Run complete system diagnostics", run_diagnostics),
    "2": ("Inspect system errors", lambda: show_findings("ERROR")),
    "3": ("Inspect warnings and weak spots", lambda: show_findings("WARNING")),
    "4": ("Check disconnected modules", lambda: show_findings(keyword="not reachable")),
    "5": ("Check memory and database integrity", database_check),
    "6": ("Check neural engine", neural_check),
    "7": ("Check hardware and resources", hardware_check),
    "8": ("View suggested repairs", repair_suggestions),
    "9": ("Create system backup", backup),
    "10": ("Run regression tests", regression_tests),
    "11": ("Restore source checkpoint", restore),
    "12": ("View diagnostic reports", reports),
    "13": ("Start Lucy AI", start_lucy)
}


# v2 maintenance extensions. Existing options 1-13 are preserved.
from collections import Counter
from contextlib import closing
from statistics import median
import time

sys.path.insert(0, str(BASE))


def child(code, *args, timeout=180):
    return subprocess.run([PYTHON, '-c', code, *args], cwd=BASE, timeout=timeout).returncode == 0


def save_result(name, results):
    folder = BASE / 'reports' / 'neural'
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (name + '-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f') + '.json')
    path.write_text(json.dumps({'timestamp': datetime.now().isoformat(), 'checks': results}, indent=2))
    print('[REPORT SAVED]', path)


def read_events():
    p = BASE / 'reports/neural/events.jsonl'
    if not p.exists():
        return []
    events = []
    with p.open() as f:
        for line in f:
            try:
                events.append(json.loads(line))
            except ValueError:
                print('[WARNING] Malformed event skipped')
    return events


def guard_tests():
    from core.neural_guard import self_test, guarded_generate, comprehension_tests
    tests = self_test() + comprehension_tests()
    # Fake HTTP streams exercise the real retry mechanism without consuming model resources.
    class Stream(list):
        def __enter__(self): return self
        def __exit__(self, *args): return False
    def stream(text, done_reason=None):
        event = {'message': {'content': text}, 'done': True}
        if done_reason:
            event['done_reason'] = done_reason
        return Stream([json.dumps(event).encode()])
    payload = {'messages': [{'role':'system','content':'You are Lucy.'},{'role':'user','content':'Hello'}], 'options': {}}
    sequence = iter([stream("You're welcome, Lucy!"), stream('Hello, sir.')])
    answer, attempts, ok = guarded_generate('http://127.0.0.1:11434/api/chat', payload, lambda x:x, opener=lambda *a,**k:next(sequence))
    tests.append({'name':'Rejected first draft; successful bounded retry', 'passed': ok and answer=='Hello, sir.' and len(attempts)==2})
    answer, attempts, ok = guarded_generate('http://127.0.0.1:11434/api/chat', payload, lambda x:x, opener=lambda *a,**k:stream('I am Snake Nexus.'))
    tests.append({'name':'Repeated bad drafts withheld', 'passed': not ok and len(attempts)==2 and 'I am Snake Nexus' not in answer})
    captured = []
    sequence = iter([stream('unfinished', 'length'), stream('Hello, sir.')])
    def capture_request(request, **kwargs):
        captured.append(json.loads(request.data.decode()))
        return next(sequence)
    answer, attempts, ok = guarded_generate(
        'http://127.0.0.1:11434/api/chat', payload, lambda x:x,
        opener=capture_request, response_mode='conversation'
    )
    retry_options = captured[1]['options']
    retry_prompt = captured[1]['messages'][0]['content']
    tests.append({'name':'Truncated conversation retries briefly with a bounded token budget',
                  'passed':ok and retry_options['num_predict']==256 and 'at most 140 words' in retry_prompt})
    for test in tests:
        print('[PASS]' if test['passed'] else '[FAIL]', test['name'])
    save_result('guard-tests', tests)
    return all(t['passed'] for t in tests)


def history_check():
    from core.neural_guard import issues
    path=BASE/'memory/lucy.db'
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True, timeout=5)) as db:
        rows=db.execute('SELECT id,question,answer,created FROM conversations ORDER BY id DESC').fetchall()
    found=[]
    for ident, question, answer, created in rows:
        flags=issues(answer, question)
        if flags:
            found.append({'id':ident,'created':created,'issues':flags,'question':question[:300],'answer_excerpt':answer[:500]})
            print(f'[{ident}] {created}: {", ".join(flags)}\n  Q: {question[:150]}\n  A: {answer[:240]}')
    print(f'{len(found)} flagged / {len(rows)} stored conversations. Historical records not changed.')
    save_result('history-review',found)


def neural_events():
    events=read_events()
    if not events: print('No neural runtime events yet. Start Lucy first.'); return
    for event in events[-30:]:
        print(json.dumps(event,ensure_ascii=False))
    gen=[e for e in events if e.get('kind')=='generation']
    flags=Counter(flag for e in gen for a in e.get('attempts',[]) for flag in a.get('issues',[]))
    durations=[e['seconds'] for e in gen if isinstance(e.get('seconds'),(int,float))]
    print('Generated requests:',len(gen),'Accepted:',sum(e.get('accepted') is True for e in gen),'Rejected:',sum(e.get('accepted') is False for e in gen))
    print('Detected issues:',dict(flags))
    if durations: print(f'Latency median: {median(durations):.2f}s | max: {max(durations):.2f}s (excluding speech)')


def prompt_check():
    print((BASE/'config/identity.txt').read_text())
    subprocess.run(['ollama','show','lucy:latest','--modelfile'],cwd=BASE,timeout=30)


def architecture_check():
    from core.neural_guard import architecture_summary
    print(architecture_summary())
    report=latest_report() or {}
    print('Static connectivity:',json.dumps(report.get('connectivity',{}),indent=2))


def compare_checkpoints():
    paths=sorted((BASE/'reports').glob('diagnostics-*.json'))
    for p in paths[-20:]:
        d=json.loads(p.read_text()); s=d.get('summary',{}); c=d.get('connectivity',{})
        print(f'{p.stem:38} E:{s.get("ERROR",0)} W:{s.get("WARNING",0)} R:{s.get("REVIEW",0)} modules:{d.get("modules","?")} reachable:{c.get("reachable","not recorded")}')
    print('Historical reports without recorded connectivity are not estimated.')


def browse_reports():
    paths=sorted((p for p in (BASE/'reports').rglob('*') if p.is_file() and p.suffix in ('.json','.jsonl','.txt','.log')),key=lambda p:p.stat().st_mtime,reverse=True)[:50]
    for i,p in enumerate(paths,1): print(f'{i:2}. {p.relative_to(BASE)}')
    choice=input('Report number (Enter to return): ').strip()
    if choice.isdigit() and 1<=int(choice)<=len(paths):
        p=paths[int(choice)-1]
        with p.open('rb') as f: data=f.read(65536)
        print(data.decode(errors='replace'))
        if p.stat().st_size>len(data): print('[DISPLAY LIMIT] First 64 KiB; full file remains on disk.')


def retrieval_check():
    query=input('Knowledge question: ').strip()
    if not query: return
    child('import sys; from learning.retrieval import retrieve_chunks; print(retrieve_chunks(sys.argv[1]) or "No matching evidence.")',query,timeout=210)


def live_probe():
    print('Calls the local 1.5B model once through Lucy; does not start speech or Academy. A successful answer is logged normally.')
    if input('Type TEST to proceed: ')!='TEST': return
    query=input('Question [Explain why SQLite transactions are useful]: ').strip() or 'Explain why SQLite transactions are useful.'
    child('import sys,time; from brain import think,db; start=time.monotonic(); print(think(sys.argv[1])); print("[SECONDS]",round(time.monotonic()-start,2)); db.close()',query,timeout=300)


def education(command='/education'):
    if command!='/education' and input('This runs learning and may use the network or update learning databases. Type RUN: ')!='RUN': return
    child('import sys; from core.orchestrator import orchestrator; print(orchestrator.education_command(sys.argv[1]))',command,timeout=1800)


def lab_check():
    child('from learning.assessment import assess; cases=[("Python valid","def add(a,b): return a+b","python","native",True),("Python invalid","def broken(:","python","native",False),("SDK valid","heap_caps_malloc(4096,MALLOC_CAP_SPIRAM);","cpp","esp32s3",True),("SDK invalid","heap_caps_fake_function();","cpp","esp32s3",False)]; import json; results=[{"name":n,"expected":e,"actual":assess(c,l,t)["passed"]} for n,c,l,t,e in cases]; print(json.dumps(results,indent=2)); assert all(x["expected"]==x["actual"] for x in results)',timeout=180)


def functional_check():
    child('from learning.assessment import assess; import json; result=assess("def add(a,b):\\n    return a+b\\n",language="python",target="native",assignment="arithmetic"); print(json.dumps(result,indent=2)); assert result["passed"]',timeout=120)


def process_check():
    subprocess.run(['ps','-eo','pid,etime,pcpu,pmem,args'],stdout=subprocess.PIPE,text=True,check=True).stdout
    lines=subprocess.check_output(['ps','-eo','pid,etime,pcpu,pmem,args'],text=True).splitlines()
    print(lines[0]); print('\n'.join(line for line in lines[1:] if any(x in line for x in ('brain.py','scheduler.py','learning.night_academy','lucy_gui','ollama serve','ollama runner'))))
    print('Inspect only. No processes killed or started.')


def full_neural_check():
    run_diagnostics(); regression_tests(); guard_tests(); history_check(); architecture_check(); neural_events()
    print('Static and deterministic checks complete. Live model and actual Academy runs are separate options.')


def rollback_help():
    print('For v2.0.2, exit all Lucy processes and run lucy-docker-v2.0.2.py --rollback first.')
    print('Exit all Lucy processes and Docker. Roll back v2.0.2 with lucy-docker-v2.0.2.py --rollback first, then use the v2.0 installer if needed.')
    print('This restores only files changed by the upgrade, with hash checks. No database restore.')
    for p in sorted((BASE/'backups').glob('brain-surgery-*'),reverse=True)[:10]: print(p)


def review_answer():
    from core.neural_guard import issues, numbered_questions
    def collect(label):
        print(label + " (finish with /end on a separate line)")
        lines=[]
        while True:
            line=input()
            if line.strip()=="/end": return "\n".join(lines)
            lines.append(line)
    question=collect("Paste original question")
    answer=collect("Paste Lucy's answer")
    flags=issues(answer,question)
    print("Numbered questions:",len(numbered_questions(question)))
    print("Flags:",", ".join(flags) if flags else "None detected; not proof of correctness.")
    save_result("manual-review",[{"issues":flags,"question_count":len(numbered_questions(question))}])


MENU.update({
    '14': ('Compare diagnostic checkpoints', compare_checkpoints),
    '15': ('Complete brain diagnostics (offline rules + system audit)', full_neural_check),
    '16': ('Identity, comprehension, repetition and retry tests', guard_tests),
    '17': ('Scan stored conversations for mismatches', history_check),
    '18': ('Inspect neural failures and response latency', neural_events),
    '19': ('Inspect identity prompt and model configuration', prompt_check),
    '20': ('Live architecture and subsystem inventory', architecture_check),
    '21': ('Review a pasted answer for mismatch', review_answer),
    '22': ('Live conversation probe (local model)', live_probe),
    '23': ('Test knowledge retrieval across both databases', retrieval_check),
    '24': ('Python and ESP32 engineering lab tests', lab_check),
    '25': ('Functional arithmetic verification', functional_check),
    '26': ('Educational progress and mastery', education),
    '27': ('Research next subject', lambda: education('/research')),
    '28': ('Run due revisions', lambda: education('/revision')),
    '29': ('Run practical Academy', lambda: education('/practical')),
    '30': ('Run one coordinated Academy cycle', lambda: education('/academy')),
    '31': ('Inspect running processes', process_check),
    '32': ('Browse saved diagnostic and learning reports', browse_reports),
    '33': ('Brain surgery rollback instructions', rollback_help),
})


def github_library():
    print("Public GitHub library: find, browse, study, sources. Enter help for usage.")
    query = input("GitHub > ").strip() or "help"
    child("import sys; from learning.github_learning import command; print(command('/github '+sys.argv[1]))", query, timeout=1800)


MENU["34"] = ("GitHub public research and source library", github_library)


def web_library_action(status=False):
    cmd=[PYTHON, '-u', '-m', 'learning.web_library']
    if status: cmd.append('--status')
    subprocess.run(cmd,cwd=BASE)

MENU["35"] = ("Public web research (one source)", web_library_action)
MENU["36"] = ("Public reference library and search status", lambda: web_library_action(True))


def academy_visual_session():
    subprocess.run([PYTHON, '-u', '-m', 'interfaces.gui.academy_view', '--cycles', '1000'], cwd=BASE)

MENU["37"] = ("Launch Lucy Academy GUI (live study)", academy_visual_session)


def main():
    groups={1:'SYSTEM HEALTH',9:'BACKUP & RECOVERY',14:'NEURAL DIAGNOSTICS',23:'KNOWLEDGE & ENGINEERING',26:'EDUCATION CONTROL',31:'OPERATIONS & REPORTS'}
    while True:
        try:
            banner()
            d=latest_report() or {}; s=d.get('summary',{})
            if d:
                print(f"Static audit: ERROR {s.get('ERROR',0)} | WARNING {s.get('WARNING',0)} | REVIEW {s.get('REVIEW',0)}")
                c=d.get('connectivity',{}); print('Reachable modules:',c.get('reachable','not recorded'),'/',d.get('modules','?'))
            print('Neural guard:', 'installed' if (BASE/'core/neural_guard.py').exists() else 'missing')
            for key,(name,_) in MENU.items():
                if int(key) in groups: print('\n'+GREEN+'-- '+groups[int(key)]+' --'+RESET)
                print(f'{GREEN}{key:>2}.{RESET} {name}')
            choice=input('\n 0. Exit\n\nLucy-Docker > ').strip()
            if choice=='0': return
            if choice in MENU: MENU[choice][1]()
            else: print('Invalid option.')
            pause()
        except (EOFError,KeyboardInterrupt):
            print('\nOperation interrupted. Returning to shell.'); return
        except Exception as e:
            print(RED+f'[ERROR] {type(e).__name__}: {e}'+RESET)
            try: pause()
            except (EOFError,KeyboardInterrupt): return

if __name__ == '__main__':
    main()
