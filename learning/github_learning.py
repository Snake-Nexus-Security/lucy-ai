"""Operator-directed, read-only public GitHub reference ingestion."""
import base64
import json
import re
import shlex
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from contextlib import closing

BASE = Path(__file__).resolve().parents[1]
API = 'https://api.github.com'
MAX_FILE = 256 * 1024
MAX_RESPONSE = 2 * 1024 * 1024
HELP = '''GitHub public reference library (read-only, operator-directed)
/github find <search terms>
/github browse <owner/repo> [directory]
/github study <owner/repo> <file> [start end [focus words]]
/github sources
Example: /github study python/cpython Doc/tutorial/errors.rst 1 25 Python exceptions
Use quotes around paths with spaces. Imports are indexed reference material, not verified facts. No repository code is executed.'''

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def api(path, params=None):
    if not path.startswith('/') or path.startswith('//'):
        raise ValueError('Invalid API path')
    url = API + path + ('?' + urlencode(params) if params else '')
    req = Request(url, headers={'User-Agent': 'Snake-Nexus-Lucy-Public-Research', 'Accept': 'application/vnd.github+json'}, method='GET')
    try:
        with build_opener(NoRedirect()).open(req, timeout=20) as r:
            data = r.read(MAX_RESPONSE + 1)
    except HTTPError as e:
        if e.code in (403, 429):
            raise RuntimeError('GitHub denied or rate-limited this request. Retry later according to GitHub limits.') from None
        if e.code == 404:
            raise RuntimeError('Public repository or path not found. Private repositories are not supported.') from None
        raise RuntimeError(f'GitHub HTTP {e.code}; no redirect or retry followed.') from None
    if len(data) > MAX_RESPONSE:
        raise ValueError('GitHub response exceeds size limit')
    return json.loads(data)


def repo_id(value):
    value = value.removeprefix('https://github.com/').rstrip('/').removesuffix('.git')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,99}/[A-Za-z0-9_.-]{1,100}', value) or value.split('/')[1] in ('.', '..'):
        raise ValueError('Use a public owner/repository name or repository URL')
    return value


def safe_path(path):
    if not path:
        return ''
    if len(path) > 400 or any(p in ('', '.', '..') for p in path.split('/')) or any(ord(c) < 32 for c in path) or '\\' in path:
        raise ValueError('Invalid repository-relative path')
    return quote(path, safe='/')


def printable(text):
    return ''.join(c if c in '\n\t' or (ord(c) >= 32 and ord(c) != 127) else '?' for c in str(text))


def snapshot(repo):
    meta = api('/repos/' + repo)
    if meta.get('private') is not False:
        raise ValueError('Only public repositories are supported')
    commits = api('/repos/' + repo + '/commits', {'per_page': 1})
    sha = commits[0]['sha']
    if not re.fullmatch(r'[0-9a-f]{40}', sha):
        raise ValueError('Unexpected commit identifier')
    license_name = (meta.get('license') or {}).get('spdx_id') or 'UNKNOWN'
    return sha, license_name


def find(query):
    if not query or len(query) > 250:
        raise ValueError('Enter a short search query')
    result = api('/search/repositories', {'q': query + ' is:public', 'per_page': 8, 'sort': 'stars'})
    return '\n'.join(f"{printable(r['full_name'])} | {r.get('stargazers_count', 0)} stars | {printable(r.get('description') or '')[:180]}" for r in result.get('items', []) if not r.get('private')) or 'No public results.'


def browse(repo, path=''):
    data = api('/repos/' + repo + '/contents/' + safe_path(path))
    if not isinstance(data, list):
        return 'This is a file. Use /github study with its path and line range.'
    return '\n'.join(f"{r.get('type', '?'):8} {printable(r.get('path', ''))}" for r in data[:60]) + ('\n[Display limited to 60 entries]' if len(data) > 60 else '')


def read_source(repo, path):
    if not path:
        raise ValueError('Specify a text file')
    sha, license_name = snapshot(repo)
    data = api('/repos/' + repo + '/contents/' + safe_path(path), {'ref': sha})
    if not isinstance(data, dict) or data.get('type') != 'file' or data.get('encoding') != 'base64' or data.get('submodule_git_url') or data.get('target'):
        raise ValueError('Select a regular UTF-8 text file, not a directory, link, or binary')
    if not isinstance(data.get('size'), int) or not 0 <= data['size'] <= MAX_FILE:
        raise ValueError('File exceeds 256 KiB limit; choose a smaller file')
    raw = base64.b64decode(''.join(data['content'].split()), validate=True)
    if len(raw) != data['size'] or b'\x00' in raw:
        raise ValueError('Invalid or binary source')
    return raw.decode('utf-8'), sha, license_name


def passages(text, start, end):
    lines = text.splitlines()
    if not (1 <= start <= end and end - start < 60 and start <= len(lines)):
        raise ValueError('Select 1-60 existing lines, starting at line 1 or later')
    end = min(end, len(lines))
    chunks = []
    buf = []
    first = start
    for n in range(start, end + 1):
        line = lines[n-1]
        if len(line) > 740:
            raise ValueError(f'Line {n} exceeds 740 characters; choose a shorter range')
        if buf and len('\n'.join(buf + [line])) > 740:
            chunks.append((first, n-1, '\n'.join(buf)))
            buf, first = [], n
        buf.append(line)
    if buf:
        chunks.append((first, end, '\n'.join(buf)))
    chunks = [(a,b,c) for a,b,c in chunks if c.strip()]
    if not chunks or len(chunks) > 8:
        raise ValueError('Choose a smaller nonempty range (max eight passages)')
    return chunks


def study(repo, path, start=1, end=25, focus=''):
    from learning.engine import connect, embed, available_ram
    if available_ram() < 2500:
        raise RuntimeError('Not enough available RAM for safe embedding; close other applications first')
    text, sha, license_name = read_source(repo, path)
    chunks = passages(text, start, end)
    focus = printable(focus.strip())[:100]
    now = datetime.now(timezone.utc).isoformat()
    added, skipped, rows = 0, 0, []
    with closing(connect()) as db:
        for a,b,body in chunks:
            source = f'https://github.com/{repo}/blob/{sha}/{safe_path(path)}#L{a}-L{b}'
            if db.execute('SELECT 1 FROM lessons WHERE source=? LIMIT 1', (source,)).fetchone():
                skipped += 1
                continue
            topic = f'GitHub {focus or Path(path).stem} | {repo}/{path} | {sha[:12]} L{a}-{b}'
            content = f'Repository license: {license_name}\n' + body
            vector = embed(topic + '\n' + content)
            if not isinstance(vector, list) or not vector:
                raise RuntimeError('Embedding failed; no new passages committed')
            rows.append((topic,content,source,json.dumps(vector),now))
        with db:
            for row in rows:
                if db.execute('SELECT 1 FROM lessons WHERE source=? LIMIT 1', (row[2],)).fetchone():
                    skipped += 1
                    continue
                added += db.execute('INSERT OR IGNORE INTO lessons (topic,content,source,embedding,studied) VALUES (?,?,?,?,?)', row).rowcount
    return f'Sir, indexed {added} new GitHub reference passages; {skipped} already present.\nCommit: {sha}\nRepository license: {license_name}\n' + '\n'.join(f'https://github.com/{repo}/blob/{sha}/{safe_path(path)}#L{a}-L{b}' for a,b,_ in chunks) + '\nThese are references, not verified knowledge. No code was executed.'


def sources():
    from learning.engine import connect
    with closing(connect()) as db:
        count = db.execute("SELECT count(*) FROM lessons WHERE topic LIKE 'GitHub %' AND source LIKE 'https://github.com/%'").fetchone()[0]
        rows = db.execute("SELECT topic,source FROM lessons WHERE topic LIKE 'GitHub %' AND source LIKE 'https://github.com/%' ORDER BY id DESC LIMIT 15").fetchall()
    return f'{count} indexed GitHub reference passages. Latest 15:\n' + '\n'.join(f'{printable(t)}\n{s}' for t,s in rows)


def command(question):
    try:
        args = shlex.split(question)
        if not args or args[0].lower() != '/github':
            return None
        if len(args) == 1 or args[1] == 'help':
            return HELP
        op = args[1]
        if op == 'sources' and len(args) == 2:
            return sources()
        if op == 'find' and len(args) >= 3:
            return find(' '.join(args[2:]))
        if op == 'browse' and 3 <= len(args) <= 4:
            return browse(repo_id(args[2]), args[3] if len(args) == 4 else '')
        if op == 'study' and (len(args) == 4 or len(args) >= 6):
            start,end = (int(args[4]),int(args[5])) if len(args) >= 6 else (1,25)
            return study(repo_id(args[2]),args[3],start,end,' '.join(args[6:]))
        return HELP
    except Exception as exc:
        return 'GitHub research failed, sir: ' + printable(str(exc))[:300]

if __name__ == '__main__':
    import sys
    print(command('/github ' + shlex.join(sys.argv[1:])) or HELP)
