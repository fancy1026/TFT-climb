"""Which backend the climb's model parts run on: Codex on the ChatGPT login, Antigravity (agy:), or - once a
login's usage is gone - its fallback (the owner, 2026-11-03: "there is 11% usage left on the chatgpt, if it is gone,
could it be switched to the opus 5.5 medium?").

A Codex run that fails with a usage or rate limit writes agent/model/codex-limit.json. While it is there, every new
game, role session and Judge run takes agent/config.json "fallback_model" / "fallback_effort" instead of a "codex:"
model; a short Codex probe (at most every PROBE_EVERY seconds) removes the mark once Codex answers again, so the
climb goes back to the models the owner chose. An Antigravity quota message ("Individual/Third-party quota reached
... Resets in 2h57m1s") writes agent/model/agy-limit.json with its reset time; until then "agy_fallback_model" runs in
place of an "agy:" model (2026-12-11: Gemini's five-hour quota ran out mid-review and the Editor and Strategist got
no answer).
"""
import json
import re
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path

AGENT = Path(__file__).resolve().parent
ROOT = AGENT.parent
MARK = AGENT / 'model' / 'codex-limit.json'
AGY_MARK = AGENT / 'model' / 'agy-limit.json'
FALLBACK = ('agy:gemini-4-neon', 'high')
AGY_FALLBACK = ('codex:gpt-6.2-sol', 'high')
PROBE_EVERY = 600                      # s between probes while the mark is there
LIMIT_RX = re.compile(r'usage limit|rate limit|quota|limit (?:has been |was )?reached|too many requests|\b429\b|'
                      r'exceeded your|out of (?:credits|usage)|try again (?:in|at|later)', re.I)
AGY_LIMIT_RX = re.compile(r'\b(?:Individual|Third-party) quota reached\b', re.I)
RESET_RX = re.compile(r'\bResets in\s+(?=\d)(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?\b', re.I)
_AGY_MARK_LOCK = threading.Lock()


def limit_errors(text):
    """The usage/rate-limit messages among a CLI run's error events (never the model's own words)."""
    text = (text or '').strip()
    if text.startswith(('{\n', '{\r\n')):
        try:
            text = json.dumps(json.loads(text))
        except ValueError:
            pass
    out = []
    for line in text.splitlines():
        line = line.strip()
        agy_error = line.startswith('AGY_ERROR:')
        if agy_error:
            line = line.split(':', 1)[1].lstrip()
        if not line.startswith('{'):
            continue
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if not isinstance(ev, dict):
            continue
        if ev.get('type') in ('error', 'turn.failed'):
            msg = ev.get('message') or (ev.get('error') or {}).get('message') or json.dumps(ev)[:300]
            if LIMIT_RX.search(str(msg)):
                out.append(str(msg)[:300])
            continue
        result = ev.get('result') if ev.get('event') == 'result' else ev
        if agy_error:
            msg = ev.get('short_error')
        elif isinstance(result, dict) and result.get('status', 'ERROR') == 'ERROR' and not result.get('response'):
            msg = result.get('error')
        else:
            continue
        match = AGY_LIMIT_RX.search(str(msg))
        if match:
            quota = str(msg)[match.start():]
            if quota not in out:
                out.append(quota)
    return out


def mark(message, where, backend='codex'):
    now = time.time()
    data = {'when': datetime.now().isoformat(timespec='seconds'), 'message': message, 'where': where, 'checked': now}
    if backend == 'agy':
        reset = RESET_RX.search(message)
        seconds = PROBE_EVERY
        if reset:
            hours, minutes, secs = (int(part or 0) for part in reset.groups())
            seconds = hours * 3600 + minutes * 60 + secs
        data['reset_at'] = now + seconds
        with _AGY_MARK_LOCK:
            AGY_MARK.parent.mkdir(parents=True, exist_ok=True)
            AGY_MARK.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    else:
        MARK.parent.mkdir(parents=True, exist_ok=True)
        MARK.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')


def agy_limited():
    with _AGY_MARK_LOCK:
        try:
            data = json.loads(AGY_MARK.read_text(encoding='utf-8'))
            return time.time() < float(data['reset_at'])
        except (FileNotFoundError, KeyError, TypeError, ValueError):
            return False


def probe():
    """A one-line Codex question -> True (it answered), False (a usage/rate limit), None (anything else)."""
    from tft_player.coach import codex_cli, codex_sandbox, codex_service_tier
    cmd = [codex_cli(), 'exec', '--json', '--skip-git-repo-check', '-s', 'read-only', '-c', 'approval_policy="never"',
           '-m', 'gpt-6.1-sol', '-c', 'model_reasoning_effort="low"']
    if codex_sandbox():
        cmd += ['-c', f'windows.sandbox="{codex_sandbox()}"']
    if codex_service_tier():
        cmd += ['-c', f'service_tier="{codex_service_tier()}"']
    try:
        p = subprocess.run(cmd + ['-'], input='Reply with OK.', capture_output=True, text=True, encoding='utf-8',
                           errors='replace', timeout=120, cwd=ROOT)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if limit_errors(p.stdout + '\n' + p.stderr):
        return False
    return True if '"agent_message"' in p.stdout else None


def codex_limited():
    """True while the mark is there and Codex has not answered a probe since."""
    if not MARK.exists():
        return False
    try:
        m = json.loads(MARK.read_text(encoding='utf-8'))
    except ValueError:
        m = {}
    if time.time() - float(m.get('checked') or 0) < PROBE_EVERY:
        return True
    ok = probe()
    if ok:
        MARK.unlink(missing_ok=True)
        return False
    m['checked'] = time.time()
    MARK.write_text(json.dumps(m, ensure_ascii=False), encoding='utf-8')
    return True


def choose(model, effort, cfg=None):
    """(model, effort) for a model part: a limited login's fallback in its place, until the limit resets."""
    cfg = cfg or {}
    codex_fallback = cfg.get('fallback_model') or FALLBACK[0], cfg.get('fallback_effort') or FALLBACK[1]
    if str(model).startswith('codex:') and codex_limited():
        model, effort = codex_fallback
    if is_agy(model) and agy_limited():
        model = cfg.get('agy_fallback_model') or AGY_FALLBACK[0]
        effort = cfg.get('agy_fallback_effort') or AGY_FALLBACK[1]
        if str(model).startswith('codex:') and codex_limited():
            model, effort = codex_fallback
        if is_agy(model) or (str(model).startswith('codex:') and codex_limited()):
            # Break a fallback cycle when both quotas are exhausted.
            return 'claude:claude-opus-5-5', 'medium'
    return model, effort


def limit_in_run(run_dir):
    """A game's model calls that failed on a usage/rate limit (runs/<run>/log.jsonl error fields) -> [message]."""
    out = []
    log = Path(run_dir) / 'log.jsonl'
    if not log.exists():
        return out
    for line in log.read_text(encoding='utf-8', errors='replace').splitlines():
        if '"error"' not in line and 'error' not in line.lower():
            continue
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        texts = [ev.get('error')] + ([ev.get('msg')] if ev.get('ev') == 'coach' and 'error' in str(ev.get('msg')).lower()
                                     else [])
        out += [str(t)[:300] for t in texts if t and LIMIT_RX.search(str(t))]
    return out


def cli_model(model):
    """The Claude CLI's --model value for a 'claude:<id>' name."""
    return str(model).split(':', 1)[1] if str(model).startswith('claude:') else model


def is_agy(model):
    """True for an Antigravity CLI model spec ('agy:<id>' or 'gemini:<id>')."""
    return str(model).startswith(('agy:', 'gemini:'))


def agy_cli():
    """Path to agy.exe (via tft_player.coach.agy_cli); raises if not installed."""
    from tft_player.coach import agy_cli as _agy_cli
    exe = _agy_cli()
    if not exe:
        raise RuntimeError('Antigravity CLI (agy.exe) not found')
    return exe


def agy_model(model, effort='medium'):
    """The Antigravity CLI --model id: effort is part of the id (gemini-4-neon-high, claude-opus-5-5-medium)."""
    mid = str(model).split(':', 1)[1] if ':' in str(model) else str(model)
    if not effort or re.search(r'-(low|medium|high|xhigh)$', mid):
        return mid
    return f'{mid}-{effort}'
