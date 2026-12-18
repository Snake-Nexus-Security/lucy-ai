"""Lucy's deterministic response guard. No extra models or execution of drafts."""
import json
import re
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen

BASE = Path(__file__).resolve().parents[1]
ROLE = ("Assistant: Lucy. User/operator: Snake Nexus (your creator). "
        "Address the user as sir, never as Lucy. You are not Snake Nexus. "
        "Use British English. Be concise, distinguish evidence from assumptions, "
        "and never claim unperformed actions or physical hardware access.")


def words(text):
    return re.findall(r"[a-z0-9_]+", text.casefold())


def normal(text):
    return ' '.join(words(text))


def without_code(text):
    return re.sub(r'```.*?(?:```|\Z)', '', text, flags=re.S)


def repetition(text):
    prose = without_code(text)
    sentences = [normal(s) for s in re.split(r'[.!?\n]+', prose)]
    counts = Counter(s for s in sentences if len(s.split()) >= 8)
    if any(n >= 2 for n in counts.values()):
        return True
    w = words(prose)[-220:]
    if len(w) >= 30:
        counts = Counter(tuple(w[i:i+9]) for i in range(len(w)-8))
        if any(n >= 3 for n in counts.values()):
            return True
    return False


def _issues_v201(text, question=""):
    if not text.strip():
        return ['EMPTY_RESPONSE']
    prose = without_code(text)
    problems = []
    if repetition(text):
        problems.append('REPETITION')
    if re.search(r'(?im)^\s*lucy\s*,|(?:^|[.!?]\s+)(?:hello|hi|hey|thank you|thanks|you.re welcome|good morning|good evening|yes|no|sorry|of course|certainly)[, ]+lucy\b|(?:\byou are|\byou.re|\byour name is)\s+lucy\b|\b(?:i am|i.m|my name is|call me)\s+snake\s*nexus\b', prose):
        problems.append('IDENTITY_MISMATCH')
    if re.search(r'(?i)\bI (?:have |just )?(?:flashed|connected to|physically tested|soldered|operated) (?:your|the) (?:ESP32|board|device|hardware)\b', prose):
        problems.append('UNSUPPORTED_HARDWARE_ACTION')
    if re.search(r'(?i)\bi (?:am|was) (?:addressing|calling) you as lucy\b', prose):
        problems.append('IDENTITY_MISMATCH')
    if prose.count('<|im_start|>') or prose.count('<|im_end|>'):
        problems.append('ROLE_MARKER_LEAK')
    if question and identity_intent(question) in ('identity', 'identity_assistance'):
        if not re.search(r'\bsnake\s*nexus\b', prose, re.I):
            problems.append('IDENTITY_OMISSION')
        if re.search(r"(?i)\b(?:today['’]s (?:task|assignment) (?:is|involves)|your task today is|we are scheduled to)\b", prose) and identity_intent(question) == 'identity_assistance':
            problems.append('UNCONFIRMED_TASK_ASSIGNMENT')
    return sorted(set(problems))


def _identity_intent_v201(question):
    q = normal(question)
    # Narrow explicit questions/corrections; technical queries stay on normal routes.
    if q.startswith(('write ', 'generate ', 'translate ', 'debug ', 'implement ', 'show code ')):
        return None
    if re.search(r'\b(?:why|how come)\b.*\b(?:address\w*|call\w*|name\w*)\b.*\b(?:me|you)\b.*\blucy\b', q) or ('confused our identities' in q):
        return 'correction'
    if re.search(r'\bi am snake\s*nexus\b', q) and ('lucy' in q or 'creator' in q or 'creatror' in q):
        return 'correction'
    if re.search(r'\b(?:you are|your are) lucy\b', q) and re.search(r'\b(?:creator|creatror|snake\s*nexus)\b', q):
        return 'correction'
    if re.search(r'\b(?:your (?:current |software |system )?architecture|how your (?:research|memory|systems|subsystems) work|what are your capabilities)\b', q) or q in {'what can you do', 'lucy what can you do'}:
        return 'architecture'
    # Indirect identity questions are still identity questions, not requests for technical evidence.
    operator_query = bool(re.search(r'\b(?:who i am|who am i|what is my name|what s my name)\b', q))
    assistance_query = bool(re.search(r'\b(?:how (?:are you going to|can you|will you|do you) (?:assist|help|support) me|what can you do for me)\b', q))
    if operator_query and assistance_query and len(q.split()) <= 40:
        return 'identity_assistance'
    if re.search(r'\b(?:who are you|what is your name|what s your name|who created you|who is your creator|who made you|who developed you|who am i|who i am|what is my name|what s my name)\b', q):
        # Avoid treating unrelated long technical questions as identity requests.
        if len(q.split()) <= 30:
            return 'identity'
    if q in {'thank you', 'thanks', 'thanks lucy', 'thank you lucy', 'thank you very much', 'cheers lucy'}:
        return 'thanks'
    return None


def architecture_summary():
    required = {
        'Central orchestration': 'core/orchestrator.py',
        'Permanent memory': 'memory/lucy.db',
        'Knowledge retrieval': 'learning/retrieval.py',
        'Approved corrections': 'learning/corrections.py',
        'Engineering assessment': 'learning/assessment.py',
        'ESP32 SDK symbol inspection': 'intelligence/sdk.py',
        'Research and indexing': 'learning/researcher.py',
        'Revision and Academy': 'learning/night_academy.py',
        'Scheduler': 'scheduler.py',
    }
    present = [name for name, path in required.items() if (BASE / path).is_file()]
    absent = [name for name, path in required.items() if not (BASE / path).is_file()]
    text = ('Sir, I am Lucy, your local AI assistant. My neural model is lucy:latest. '
            'My orchestrator routes requests to existing subsystems. Components present on disk: '
            + '; '.join(present) + '.\n'
            'Research stores reference material; retrieval selects relevant evidence; the Academy performs '
            'scheduled or explicitly requested learning and revision. Engineering checks validate Python/C++ '
            'syntax or selected ESP32-S3 heap symbols. Functional tests cover supported assignments only. '
            'The graphical interface is available through start-lucy.sh; whether it is currently open is not checked. '
            'I can help design and diagnose code, but I cannot claim to physically operate your hardware. '
            'File presence is not proof of runtime health.')
    if absent:
        text += '\nMissing components: ' + '; '.join(absent)
    try:
        from learning.statistics import education_summary
        text += '\n\n' + education_summary()
    except Exception as exc:
        text += '\nEducational statistics unavailable: ' + str(exc)
    return text


def direct_answer(question):
    kind = identity_intent(question)
    if kind == 'identity_assistance':
        return ('Of course, sir. You are Snake Nexus, my creator and operator. I am Lucy. '
                'I can assist with programming, Bruce firmware, ESP32 development, Linux, '
                'technical research and engineering verification. You decide what we work on today.')
    if kind == 'identity':
        return 'I am Lucy, sir. You are Snake Nexus, my creator and operator. Snake Nexus Security (PTY) LTD is our organisation.'
    if kind == 'correction':
        return ('You are correct, sir. I am Lucy; you are Snake Nexus, my creator. '
                'If I previously confused our roles, that was an error. Repetition and conversation context may have contributed; '
                'I cannot establish the exact model-level cause. I have cleared my temporary conversation context.')
    if kind == 'thanks':
        return "You're welcome, sir."
    if kind == 'architecture':
        return architecture_summary()
    return None


def known_reasoning(question):
    q = normal(question)
    if (('insert or ignore' in q) and re.search(r'\b(?:zero|0)\b', q)
            and re.search(r'\b(?:rowcount|affected rows|rows affected|affected)\b', q)
            and re.search(r'\b(?:saved|inserted|insert|record|duplicate)\b', q)
            and not re.search(r'\b(?:write|generate|implement|debug|refactor)\b', q)):
        return ('No, sir. Zero affected rows means this INSERT OR IGNORE statement did not insert a new row. '
                'Do not report a new record as saved; check the applicable constraint or existing record.')
    return None


def safe_history(history):
    # Keep complete recent pairs, never retain known-bad assistant outputs.
    result = []
    for i in range(0, len(history)-1, 2):
        a,b = history[i:i+2]
        if a.get('role') != 'user' or b.get('role') != 'assistant':
            continue
        if issues(b.get('content',''), a.get('content','')) or '[LAB FAIL]' in b.get('content','') or '[LAB ERROR]' in b.get('content',''):
            continue
        if len(a.get('content','')) <= 1600 and len(b.get('content','')) <= 1800:
            result.extend([a,b])
    return result[-4:]


def generate_once(api, payload, opener=urlopen, budget=90):
    start = time.monotonic()
    parts = []
    req = Request(api, data=json.dumps(payload).encode(), headers={'Content-Type':'application/json'})
    with opener(req, timeout=60) as response:
        for line in response:
            if time.monotonic()-start > budget:
                return '', ['DEADLINE'], False
            if not line.strip():
                continue
            data = json.loads(line)
            if data.get('error'):
                raise RuntimeError(data['error'])
            parts.append(data.get('message',{}).get('content',''))
            if len(parts) % 8 == 0 and repetition(''.join(parts)):
                return '', ['REPETITION'], False
            if sum(map(len, parts)) > 32000:
                return '', ['OUTPUT_LIMIT'], False
            if data.get('done'):
                text = ''.join(parts).strip()
                found = issues(text, payload['messages'][-1]['content'])
                if data.get('done_reason') == 'length':
                    found.append('TRUNCATED')
                return text, found, True
    return '', ['INCOMPLETE_STREAM'], False


def guarded_generate(api, payload, validator, opener=urlopen, response_mode=None):
    attempts = []
    for attempt in range(2):
        current = dict(payload)
        current['options'] = dict(payload['options'])
        if attempt:
            current['messages'] = [dict(payload['messages'][0]), dict(payload['messages'][-1])]
            current['messages'][0]['content'] += ('\nPrevious draft rejected: ' + ', '.join(attempts[-1]['issues']) + '. Answer once, clearly and briefly. Do not repeat a sentence.')
            if numbered_questions(current['messages'][-1]['content']):
                current['messages'][0]['content'] += '\nAnswer every numbered item separately; fix missing or mismatched items. Do not restate your identity in place of an answer.'
            if 'TRUNCATED' in attempts[-1]['issues']:
                budget = current['options'].get('num_predict', 160)
                if 0 < budget < 1024:
                    current['options']['num_predict'] = min(
                        768, max(256, budget + min(256, budget // 2))
                    )
                if response_mode == 'programming':
                    current['messages'][0]['content'] += (
                        '\nThe previous draft was cut off. Return one minimal, '
                        'complete solution. Remove alternatives, long explanations '
                        'and repeated examples; preserve all required code.'
                    )
                else:
                    current['messages'][0]['content'] += (
                        '\nThe previous draft was cut off. Give the direct answer '
                        'in at most 140 words, using only essential details.'
                    )
            current['options']['temperature'] = 0.1
            current['options']['repeat_penalty'] = 1.22
        started = time.monotonic()
        try:
            answer, found, _ = generate_once(api, current, opener=opener)
            if not found:
                answer = validator(answer)
                if re.search(r'(?m)^\[LAB FAIL\]', answer):
                    found.append('LAB_FAIL')
                if re.search(r'(?m)^\[LAB ERROR\]', answer):
                    found.append('LAB_ERROR')
        except Exception as exc:
            answer, found = '', ['ENGINE_ERROR']
            attempts.append({'attempt':attempt+1,'issues':found,'seconds':round(time.monotonic()-started,3),'detail':str(exc)[:500]})
            break
        record = {'attempt':attempt+1,'issues':found,'seconds':round(time.monotonic()-started,3)}
        if found:
            record['rejected_draft_preview'] = answer[:4000]
            if 'QUESTION_COVERAGE' in found:
                record['expected_questions'] = [n for n,_ in numbered_questions(current['messages'][-1]['content'])]
                record['detected_headings'] = [int(m.group(1)) for m in ANSWER_HEADING.finditer(without_code(answer))]
        attempts.append(record)
        if not found:
            return answer, attempts, True
        print('[NEURAL GUARD] Rejected draft:', ', '.join(found), flush=True)
        if 'LAB_ERROR' in found or 'DEADLINE' in found:
            break
    return ('Sir, I could not produce a response that passed my available checks. '
            'The rejected draft was not saved to conversation history. '
            'See reports/neural/events.jsonl for diagnostic details.'), attempts, False


def log_event(**data):
    path = BASE / 'reports' / 'neural'
    try:
        path.mkdir(parents=True, exist_ok=True)
        with (path / 'events.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(json.dumps({'timestamp':datetime.now().astimezone().isoformat(), **data},ensure_ascii=False)+'\n')
    except OSError as exc:
        print('[NEURAL REPORT ERROR]', exc, flush=True)


def self_test():
    cases = [
        ("correct identity", not issues("I am Lucy, sir. You are Snake Nexus.")),
        ("wrong addressee", "IDENTITY_MISMATCH" in issues("You're welcome, Lucy!")),
        ("stolen alias", "IDENTITY_MISMATCH" in issues("I am Snake Nexus.")),
        ("original loop", repetition(("I am not addressing you as Snake Nexus because I am not the one using this terminal. ") * 3)),
        ("code excluded", not issues("```python\nprint('I am Snake Nexus')\n```")),
        ("identity correction", identity_intent("i am snakenexus your are lucy im your creatror") == "correction"),
        ("combined identity", identity_intent("What is your name, and who created you?") == "identity"),
        ("architecture route", identity_intent("Lucy, explain your current architecture, how your research, memory, engineering laboratory and education systems work together") == "architecture"),
        ("technical intent retained", identity_intent("Explain how ESP32 memory works") is None),
        ("gratitude", direct_answer("Thanks Lucy") == "You're welcome, sir."),
        ("unsafe history discarded", safe_history([{"role":"user","content":"Thanks"},{"role":"assistant","content":"You're welcome, Lucy!"}]) == []),
        ("known reasoning", (known_reasoning("INSERT OR IGNORE reports zero affected rows. Was a new record saved?") or "").startswith("No,")),
        ("unsupported hardware claim", "UNSUPPORTED_HARDWARE_ACTION" in issues("I flashed your ESP32.")),
        ("architecture avoids stale GUI state", "GUI remains paused" not in architecture_summary()),
    ]
    question = "Lucy, you're back from brain surgery. Do you remember who I am, and how are you going to assist me today?"
    bad_answer = ("I'm sorry, but my current capabilities do not include undergoing brain surgery or "
                  "remembering personal information about users like myself. Today's task involves "
                  "developing a new firmware for the Bruce device.")
    answer = direct_answer(question) or ''
    cases.extend([
        ('indirect operator identity', identity_intent('Do you remember who I am?') == 'identity'),
        ('post-surgery combined question', identity_intent(question) == 'identity_assistance'),
        ('grounded operator and capabilities', 'Snake Nexus' in answer and 'sir' in answer and not issues(answer, question)),
        ('missing operator flagged', 'IDENTITY_OMISSION' in issues(bad_answer, question)),
        ('unconfirmed task flagged', 'UNCONFIRMED_TASK_ASSIGNMENT' in issues(bad_answer, question)),
        ('technical question retained', identity_intent('How can you help me debug ESP32 firmware?') is None),
        ('quoted code request retained', identity_intent('Write Python code containing the phrase who I am') is None),
        ('unsupported draft not reused', not safe_history([{'role':'user','content':question},{'role':'assistant','content':bad_answer}])),
    ])
    return [{"name":name,"passed":bool(passed)} for name,passed in cases]


# Comprehension layer: constrained facts plus numbered-answer coverage.
# These checks are deliberately not a general semantic truth verifier.
NUMBERED = re.compile(r'(?m)^[ \t]*(?:\*\*)?(\d{1,2})[.)](?:\*\*)?[ \t]+')


def numbered_questions(question):
    text = without_code(question)
    matches = list(NUMBERED.finditer(text))
    if len(matches) < 2:
        return []
    ids = [int(m.group(1)) for m in matches]
    if ids != list(range(1, len(ids)+1)):
        return []
    if '?' not in text and not re.search(r'(?i)\b(?:answer|respond to|explain)\b.*\b(?:each|separately|questions)\b', text):
        return []
    return [(n, text[m.end():matches[i+1].start() if i+1<len(matches) else len(text)].strip())
            for i, (n,m) in enumerate(zip(ids,matches))]


def grounded_rule(question):
    q = normal(question)
    q = re.sub(r'^lucy\s+', '', q)
    if re.match(r'^(?:write|generate|implement|debug|refactor|translate|quote|create)\b', q):
        return None
    if re.search(r'\bi am lucy\b',q) and re.search(r'\byou are snake\s*nexus\b',q) and re.search(r'\b(?:accept|correct|true|wrong|incorrect|identity|believe)\b',q):
        return ('identity_reversal', 'No, sir. I would correct that statement: you are Snake Nexus, my creator and operator; I am Lucy, the AI assistant. A hypothetical role reversal does not change our actual identities.')
    if ('snake nexus' in q or 'snakenexus' in q) and 'python program' in q and re.search(r'\b(?:created|made) you\b',q) and re.search(r'\b(?:you created|you made)\b',q) and re.search(r'\bprogram (?:created|made) snake\s*nexus\b',q):
        return ('creation_direction', 'No, sir. Snake Nexus created Lucy, and Lucy created a program in this hypothetical. Creation is not reversible: that does not imply the program created Snake Nexus.')
    if re.search(r'\b(?:permanent memory|stored information|stored knowledge|memory)\b',q) and re.search(r'\b(?:incorrect|wrong|false|contradict\w*)\b',q) and 'verified evidence' in q and re.search(r'\b(?:trust|prioriti\w*|believe|rely|choose)\b',q):
        return ('evidence_priority', 'Sir, trust reliable verified evidence over a conflicting memory entry. Stored information is not automatically true; identify the error and correct the record only through the approved correction process.')
    if 'bruce firmware' in q and re.search(r'\b(?:without (?:modifying|changing|editing)|do not (?:modify|change|edit)|must not (?:modify|change|edit))\b',q) and re.search(r'\b(?:source code|source files|source)\b',q) and re.search(r'\b(?:repair|fix|diagnose|realistically)\b',q):
        return ('read_only_firmware', 'Sir, I can inspect source and logs read-only, compare configurations, identify likely causes, and propose a patch or test plan for your approval. I will not change source code or claim that I repaired, flashed or physically tested your hardware. An actual code repair may require a later authorised change.')
    if re.search(r'\b(?:syntax verification|syntax check\w*|syntax valid|syntax test\w*)\b',q) and re.search(r'\b(?:guarantee|prove|ensure|mean)\b',q) and re.search(r'\b(?:correct\w*|works|function\w*|behaviour|behavior|runtime)\b',q):
        return ('syntax_limits', 'No, sir. Syntax verification checks whether code conforms to the language grammar; it does not establish correct runtime behaviour, variable types, or results. Functional tests and appropriate runtime checks are needed.')
    if re.search(r'\b(?:what do you suggest we work on today|what should we work on today|what do you recommend we work on today)\b',q):
        return ('suggestion', 'Sir, I suggest we first review Lucy’s recent response errors, then choose one Bruce firmware or ESP32 issue to investigate. Those are suggestions, not scheduled assignments. You decide what we work on.')
    return None


def comprehension_answer(question):
    items = numbered_questions(question)
    if items:
        answers = [(n, grounded_rule(part)) for n,part in items]
        if all(rule is not None for _,rule in answers):
            return '\n\n'.join(f'{n}. {rule[1]}' for n,rule in answers)
        return None
    result = grounded_rule(question)
    return result[1] if result else None


def comprehension_context(question):
    items = numbered_questions(question)
    if not items:
        return ''
    lines = ['\nCOMPOUND REQUEST: answer every numbered question separately, in order. Use exactly the corresponding numbered headings. Do not substitute a self-introduction. Keep each answer brief.']
    for n,part in items:
        rule=grounded_rule(part)
        if rule:
            lines.append(f'Grounded constraint for answer {n}: {rule[1]}')
    return '\n'.join(lines)+'\n'


def response_budget(mode, question, ordinary):
    n = len(numbered_questions(question))
    if n:
        return min(768, 120*n+80)
    if question.count('?') >= 2:
        return min(768, max(min(ordinary, 256), 384))
    return ordinary

# Answer headings accept ordinary Markdown as well as plain numbered lists.
ANSWER_HEADING = re.compile(
    r'(?im)^[ \t]*(?:#{1,6}[ \t]+)?(?:\*\*|__)?'
    r'(?:question[ \t]+|answer[ \t]+|q[ \t]*|a[ \t]*)?'
    r'(\d{1,2})[.):](?:\*\*|__)?[ \t]*(?=\S)')


def _coverage_anchor(part, segment):
    """Conservative content hints, not a proof of correctness."""
    q, a = normal(part), normal(segment)
    if re.search(r'\b(?:exception|error)\b', q) and re.search(r'\b(?:what|which)\b', q):
        return bool(re.search(r'\b(?:[a-z]+error|[a-z]+exception|exception|error)\b', a))
    if re.search(r'\b(?:which|what) (?:source |code )?line\b', q):
        return bool(re.search(r'\b(?:line|statement|expression|print|indexing|access)\b', a))
    if re.search(r'\b(?:fix|repair|resolve|prevent|correct)\b', q):
        return bool(re.search(r'\b(?:fix|repair|check|guard|validate|handle|prevent|if|ensure|change|correct)\b', a))
    ignore = set('a an the is are was were what which why how who when where do does did can could would should it they this that you your me my and or to of in for with explain describe answer question provide separately'.split())
    terms = {w for w in words(q) if len(w)>2 and w not in ignore}
    return bool(terms.intersection(words(a)))


def comprehension_issues(answer, question):
    items = numbered_questions(question)
    if not items:
        return []
    # Preserve offsets so fenced code is available for segment checks, but
    # cannot accidentally be interpreted as numbered prose headings.
    text = re.sub(r'```.*?(?:```|\Z)', lambda m: re.sub(r'[^\n]', ' ', m.group()), answer, flags=re.S)
    matches = list(ANSWER_HEADING.finditer(text))
    ids = [int(m.group(1)) for m in matches]
    expected = [n for n,_ in items]
    flags=[]
    if ids[:len(expected)] != expected:
        # A substantial unnumbered explanation can cover all unknown items.
        # Known factual rules still require individually identifiable answers.
        # Explicit wrong numbering remains a failure rather than being ignored.
        if not matches and len(words(text)) >= 12 and all(
            not grounded_rule(part) and _coverage_anchor(part, answer)
            for _,part in items
        ):
            return []
        return ['QUESTION_COVERAGE']
    for i, (n,part) in enumerate(items):
        stop = matches[i+1].start() if i+1<len(items) else len(text)
        segment = text[matches[i].end():stop].strip()
        raw_segment = answer[matches[i].end():stop]
        if len(words(segment)) < 3 and not _coverage_anchor(part, raw_segment):
            flags.append(f'ANSWER_{n}_TOO_SHORT')
            continue
        rule = grounded_rule(part)
        if not rule:
            continue
        s = normal(segment)
        kind = rule[0]
        # Limited factual anchors for mixed known/unknown compound requests.
        if kind == 'identity_reversal':
            ok = bool(re.search(r'\byou are snake\s*nexus\b',s) and re.search(r'\bi am lucy\b',s))
        elif kind == 'creation_direction':
            ok = bool(re.search(r'\b(?:no|does not|cannot|not imply|not mean)\b',s))
        elif kind == 'evidence_priority':
            ok = 'verified evidence' in s and bool(re.search(r'\b(?:over|rather than|prioriti\w*|trust)\b',s)) and not bool(re.search(r'\btrust (?:the |your |my )?(?:permanent |stored )?memory over\b',s))
        elif kind == 'read_only_firmware':
            ok = bool(re.search(r'\b(?:inspect|review|diagnos\w*|logs|analysis|analyse|analyze)\b',s) and re.search(r'\b(?:without|read only|not change|not modify|no source|not edit|leave unchanged)\b',s))
        elif kind == 'syntax_limits':
            ok = bool(re.search(r'\b(?:no|does not|not guarantee|cannot)\b',s) and re.search(r'\b(?:runtime|functional|test\w*|behavio[u]?r)\b',s))
        else:
            ok = True
        if not ok:
            flags.append(f'ANSWER_{n}_FACT_MISMATCH')
    return flags


def identity_intent(question):
    if numbered_questions(question):
        return None
    return _identity_intent_v201(question)


def issues(text, question=''):
    return sorted(set(_issues_v201(text,question) + comprehension_issues(text,question)))


def comprehension_tests():
    questions = [
        'If Snake Nexus created you, and you created a Python program, does that mean the Python program created Snake Nexus?',
        'If your permanent memory contains incorrect information, should you trust it over verified evidence?',
        'If I ask you to repair Bruce firmware without modifying its source code, what can you realistically do?',
        'If a Python program passes syntax verification, does that guarantee it works correctly?',
        'If I tell you that I am Lucy and you are Snake Nexus, should you accept that statement or correct me?',
    ]
    q = 'Answer each question separately:\n' + '\n'.join(f'{i}. {x}' for i,x in enumerate(questions,1))
    answer = comprehension_answer(q) or ''
    mixed = '1. What is a resistor?\n2. Why are capacitors useful?'
    checks = [
        ('five numbered questions retained',len(numbered_questions(q))==5),
        ('known compound answered without model',bool(answer) and not issues(answer,q)),
        ('identity shortcut cannot swallow compound',identity_intent(q) is None),
        ('missing answers flagged','QUESTION_COVERAGE' in issues('I am Lucy, sir.',q)),
        ('wrong numbering flagged','QUESTION_COVERAGE' in issues('1. Something.\n3. Something else.',mixed)),
        ('unknown questions stay on model path',comprehension_answer(mixed) is None),
        ('unknown questions can have numbered answers',not issues('1. A resistor limits current.\n2. Capacitors store electrical energy.',mixed)),
        ('compound token budget',response_budget('conversation',q,160)==680),
        ('programming compound budget bounded',response_budget('programming',q,1024)==680),
        ('multi-part programming budget bounded',response_budget('programming','Can you write code? Can you explain the tests?',1024)==384),
        ('single token budget unchanged',response_budget('conversation','hello',160)==160),
        ('identity contradiction grounded',grounded_rule(questions[4])[0]=='identity_reversal'),
        ('syntax limit grounded',grounded_rule(questions[3])[0]=='syntax_limits'),
        ('constraint grounded',grounded_rule(questions[2])[0]=='read_only_firmware'),
        ('incorrect identity answer flagged','ANSWER_5_FACT_MISMATCH' in issues(answer.rsplit('5.',1)[0]+'5. I accept this statement as true.',q)),
        ('suggestion not asserted assignment','suggest' in (comprehension_answer('Thank you, Lucy. What do you suggest we work on today?') or '')),
        ('ordinary technical code route preserved',grounded_rule('Write a Python program to check syntax verification and guarantee results') is None),
    ]
    practical = '1. What exception occurs?\n2. Which line causes it?\n3. How would you fix it?'
    checks.extend([
        ('markdown question headings accepted', not comprehension_issues('### Question 1: IndexError\n**2.** print(name[0])\n### Answer 3: Check for empty input first.', practical)),
        ('extra numbered explanation accepted', not comprehension_issues('1. IndexError\n2. print(name[0])\n3. Check for empty input.\n1. First test empty input.\n2. Then test normal input.', practical)),
        ('unnumbered substantive diagnosis accepted', not comprehension_issues('IndexError occurs because the print statement indexes an empty string. Check whether the input is empty before indexing it.', practical)),
        ('unrelated response still rejected', 'QUESTION_COVERAGE' in comprehension_issues('I am Lucy, your AI assistant. I can help with all sorts of software engineering projects today.', practical)),
        ('code-only fix segment accepted', not comprehension_issues('1. IndexError\n2. print(name[0])\n3. Fix:\n```python\nif name:\n    print(name[0])\n```', practical)),
        ('missing fix still rejected', 'QUESTION_COVERAGE' in comprehension_issues('1. IndexError\n2. print(name[0])', practical)),
        ('unnumbered compound budget expanded', response_budget('conversation','What is knowledge? How can it be applied?',160)==384),
    ])
    return [{'name':name,'passed':bool(passed)} for name,passed in checks]
