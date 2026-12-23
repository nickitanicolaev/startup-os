#!/usr/bin/env python3
"""PreToolUse + PostToolUse hook (matcher `Agent`): TypeSafe Jev picks the model and effort for every subagent launch.

Off by default. `router.enabled` in .claude/os.config.json turns it on; while it is false the hook
reads that one file and returns: no other file is opened, nothing is logged, nothing is sent.

Specialists default to Opus; Jev (a hosted "System One" decision model that answers typed
questions and never writes text) judges each launch, and plain code maps its judgments to a model
(sonnet / opus / fable) and an effort level. Jev makes judgments, code makes the decision.

Privacy: Jev sees ONLY
  - agent_type
  - the launch `description`, scrubbed, <= 80 chars
  - the prompt's FIRST line if it starts with `ROUTING:`, scrubbed, <= 300 chars
The prompt body is never read past its first line, never sent, never logged. The scrub masks URLs,
emails, money, digits, and names: wiki/entities/, plus the company, founder, protected people and
dev repo from .claude/os.config.json. Log rows carry ids, scores and
timings only, never task text.

Rules (truth table in decide()):
  - An explicit `model` in the call always wins (router does nothing).
  - Sonnet only for easy, low-stakes, unprotected work. Stakes are the ones the main agent declared
    in the ROUTING line's last field (low | medium | high): it sees the full
    context, Jev sees 300 scrubbed chars. Missing or unclear stakes = not Sonnet. "Protected" =
    binding legal wording, financial figures, or investor claims (Jev Nouls): never Sonnet.
  - Agents with policy "pin" in config (Explore -> sonnet) get their pinned model
    when the call sets none; no Jev call.
  - Fable only at top difficulty + high confidence + a ROUTING line, max N per session, and only
    when config fable.enabled is true (set after the subscription probe passes).
  - Never upgrade a built-in above its own default (except via the Fable rule, or protected work
    on a sub-Opus default, which goes to Opus).

Fail-open: every error (no key, proxy refusal, 401/403, Cloudflare, 429/5xx, timeout, bad JSON,
config error, hook bug) prints nothing and exits 0, so the launch runs on its default model. The
first hard failure per session shows one toast. Never emits deny/ask. Never exits 2.

Kill switches: `router.enabled` false · env JEV_ROUTER_DISABLE=1 · file .claude/state/jev_router_off · config
"enabled": false or "mode": "off" · "mode": "shadow" (call + log, never change the launch).

Usage: registered in .claude/settings.json; `python3 .claude/hooks/jev_router.py --selftest`
sends one synthetic launch to Jev and prints the decision without logging.
Tests: python3 -m unittest discover -s .claude/state/scripts/tests -v
"""
import hashlib
import json
import os
import re
import socket
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

try:
    import fcntl
except ImportError:  # non-POSIX: no locking, cap stays best-effort
    fcntl = None

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "state/scripts"))
import os_config  # noqa: E402

REPO = Path(os.environ.get("JEV_ROUTER_REPO") or Path(__file__).resolve().parents[2])
CONFIG_PATH = Path(os.environ.get("JEV_ROUTER_CONFIG") or REPO / ".claude/state/jev-router/config.json")
KILL_SENTINEL = REPO / ".claude/state/jev_router_off"

MODEL_RANK = {"haiku": 0, "sonnet": 1, "opus": 2, "fable": 3}
EFFORTS = ["low", "medium", "high", "xhigh", "max"]
HARD_ERRORS = {"proxy_denied", "auth_rejected", "cloudflare_block", "tls", "redirect", "http_other", "config_error"}

# All Jev question wording lives here (one place to audit and tune).
QUESTIONS = {
    "enough_info": {"type": "noul",
        "instructions": "Read agent_type, task_description and routing_note. Is there enough information to tell what kind of work the task is and roughly how hard it is?",
        "criteria": {"true": "The kind of work and its rough difficulty are clear.",
                     "false": "The text is too short or vague to tell what the work is or how hard it is."}},
    "difficulty": {"type": "score",
        "instructions": "How hard is this task for a skilled professional in this field? Judge the thinking it needs, not the length of the output.",
        "criteria": ["Mechanical: copy, move, format, look up, or follow exact steps. No judgment needed.",
                     "Routine: a familiar task with a clear method, such as a short summary or a standard update.",
                     "Moderate: combine several inputs and make some judgment calls.",
                     "Hard: many steps, real trade-offs, or unclear requirements.",
                     "Expert: new strategy or deep reasoning across several fields, with high ambiguity."]},
    "care": {"type": "score",
        "instructions": "How much checking and step-by-step thinking must the agent do before it answers to get this right?",
        "criteria": ["Almost none: the first direct answer is fine.",
                     "A little: one quick check of the result.",
                     "Some: compare a few options and verify the key points.",
                     "A lot: reason through several steps and double-check details and consistency.",
                     "Exhaustive: check every detail and edge case; a mistake is not acceptable."]},
    "binding_legal": {"type": "noul",
        "instructions": "Will the agent write legal wording that could become binding, such as contract or agreement clauses, terms of service, or signed commitments?",
        "criteria": {"true": "The output contains, or drafts, legal wording meant to bind someone.",
                     "false": "No binding legal wording. General discussion of legal topics does not count."}},
    "financial_figures": {"type": "noul",
        "instructions": "Will the agent state or calculate money figures that someone may rely on, such as prices, costs, revenue, runway, valuation or ownership percentages?",
        "criteria": {"true": "The output states or calculates financial figures meant to be relied on.",
                     "false": "No financial figures meant to be relied on."}},
    "investor_claims": {"type": "noul",
        "instructions": "Will the agent write statements meant for investors, such as an investor update, pitch material, a fundraising email or data-room content?",
        "criteria": {"true": "Investors will read statements from this output.",
                     "false": "Nothing in the output is meant for investors."}},
}
# Stakes are declared in the ROUTING line and read by code, so Jev is not asked about them. Every log row carries this hash, so threshold reviews compare like with like.
PROTECTION_QUESTIONS = ("binding_legal", "financial_figures", "investor_claims")
QUESTIONS_VERSION = hashlib.sha256(json.dumps(QUESTIONS, sort_keys=True).encode("utf-8")).hexdigest()[:8]


class JevError(Exception):
    def __init__(self, cls, status=None):
        super().__init__(cls)
        self.cls = cls
        self.status = status


# ---------------------------------------------------------------- helpers

def alias_of(model):
    """Map a model alias or full id to haiku/sonnet/opus/fable, else None."""
    if not model or not isinstance(model, str):
        return None
    m = model.lower()
    for name in ("haiku", "sonnet", "opus"):
        if name in m:
            return name
    if "fable" in m or "mythos" in m:
        return "fable"
    return None


def eff_max(a, b):
    if a is None:
        return b
    if b is None:
        return a
    return a if EFFORTS.index(a) >= EFFORTS.index(b) else b


def eff_min(a, b):
    if a is None:
        return b
    if b is None:
        return a
    return a if EFFORTS.index(a) <= EFFORTS.index(b) else b


def load_config():
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return json.load(f)


def frontmatter(path):
    """Return a dict of simple `key: value` frontmatter lines."""
    out = {}
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return out
    if not text.startswith("---"):
        return out
    end = text.find("\n---", 3)
    for line in text[3:end if end > 0 else 0].splitlines():
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*?)\s*$", line)
        if m:
            out[m.group(1)] = m.group(2).strip("\"'")
    return out


def name_terms(cfg):
    """Names from the OS config and wiki/entities (+ extra terms) to scrub before anything leaves."""
    pv = cfg.get("privacy", {})
    generic = {w.lower() for w in pv.get("generic_words", [])}
    terms = set(t for t in pv.get("extra_scrub_terms", []) if t)
    os_cfg = os_config.load(REPO)[0]
    names = [os_cfg["company"]["name"], os_cfg["founder"]["name"]]
    for person in os_cfg["protected_people"]:
        names += [person["name"], *person["tokens"]]
    dev = os_config.dev_repo(os_cfg)
    names += [dev["slug"], dev["name"], *dev["authors"]] if dev else []
    for name in filter(None, names):
        terms.add(name)
        terms.update(w for w in re.split(r"[\s_/.-]+", name) if len(w) >= 3 and w.lower() not in generic)
    for d in pv.get("entity_dirs", []):
        p = REPO / d
        if not p.is_dir():
            continue
        for f in p.glob("*.md"):
            title = frontmatter(f).get("title", "")
            title = re.sub(r"[\"'()\[\]]", " ", title)
            for phrase in (title, f.stem.replace("-", " ")):
                words = [w for w in phrase.split() if w]
                if len(words) >= 2:
                    terms.add(" ".join(words))
                for w in words:
                    if len(w) >= 3 and w.lower() not in generic:
                        terms.add(w)
    return sorted(terms, key=len, reverse=True)


_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_URL = re.compile(r"\b[a-z][a-z0-9+.-]*://\S+|\bwww\.\S+|\b[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}(?:/\S*)?", re.I)
_MONEY = re.compile(
    r"(?:[€$£]\s?\d[\d.,]{0,20}(?:\s?[kKmM])?"
    r"|\b(?:EUR|USD|GBP|CHF|PLN|CZK|SEK|NOK|DKK|HUF|RON|MDL|INR|JPY|CAD|AUD)\s?\d[\d.,]{0,20}"
    r"|\d[\d.,]{0,20}\s?(?:[kKmM]\s?)?(?:€|\$|£|\b(?:EUR|USD|GBP|CHF|PLN|CZK|SEK|NOK|DKK|HUF|RON|MDL|INR|JPY|CAD|AUD|euros?|dollars?|pounds?)\b))", re.I)
_DIGITS = re.compile(r"\d+")
# Capitalised words are likely names unless they open a segment or are short acronyms.
_ACRONYM = re.compile(r"^[A-Z0-9&+-]{2,6}$")
_CAPWORD = re.compile(r"(?<![\w\[])([A-Z][\w'’-]*)")


def _mask_unknown_names(text):
    """Mask capitalised words that are not the first word of a ';'/'.'-separated segment."""
    out, hits = [], 0
    for seg in re.split(r"([;.!?:]\s*)", text):
        first = True
        def rep(m):
            nonlocal first, hits
            w = m.group(1)
            if first and seg[:m.start()].strip() == "":
                first = False
                return w
            first = False
            if _ACRONYM.match(w) or w.startswith("[") or w in ("ROUTING",):
                return w
            hits += 1
            return "[name]"
        out.append(_CAPWORD.sub(rep, seg))
    return "".join(out), hits


def scrub(text, terms, limit):
    """Mask emails, URLs/domains, money, known + likely names, digits; collapse whitespace; truncate.

    Pre-truncates to a bounded length first so no regex can run long on huge input. Returns (text, hits).
    """
    if not text:
        return "", 0
    text = text[: limit * 4]
    hits = 0
    for rx, rep in ((_EMAIL, "[email]"), (_URL, "[url]"), (_MONEY, "[money]")):
        text, n = rx.subn(rep, text)
        hits += n
    if terms:
        # Letter-only boundaries: digits/underscores next to a name must not shield it.
        names = re.compile(r"(?<![^\W\d_])(?:" + "|".join(re.escape(t) for t in terms) + r")(?![^\W\d_])", re.I)
        text, n = names.subn("[name]", text)
        hits += n
    text, n = _DIGITS.subn("#", text)
    hits += n
    text, n = _mask_unknown_names(text)
    hits += n
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit], hits


def routing_line(prompt):
    """The ROUTING note, read ONLY from the prompt's first line. Returns (note or None, is_redo)."""
    if not isinstance(prompt, str):
        return None, False
    lines = prompt.lstrip().splitlines()  # every Unicode line boundary, not just \n
    first = lines[0] if lines else ""
    m = re.match(r"^\s*ROUTING\s*:\s*(.*)$", first, re.I)
    if not m:
        return None, False
    note = m.group(1).strip()
    return (note or None), bool(re.match(r"^redo\b", note, re.I))


def routing_fields(note):
    """The `;`-separated fields of a ROUTING note, a leading `redo` field dropped (local only)."""
    if not note:
        return []
    fields = [f.strip() for f in note.split(";")]
    if fields and fields[0].lower() == "redo":
        fields = fields[1:]
    return fields


_STAKES_WORDS = {"low": "low", "med": "medium", "medium": "medium", "moderate": "medium", "high": "high"}


def declared_stakes(note):
    """Stakes the main agent declared in the note's last field: 'low' | 'medium' | 'high' | None.

    Read from the raw note before scrub() (it never leaves the machine as a separate value).
    Needs the full 4-field form, and the field must be exactly one level word, optionally with
    "stakes": "low", "low stakes", "Medium". Anything else ("not low", "non-low", "low? unsure",
    "medium-high") is unclear -> None, so it can never open the Sonnet route.
    """
    fields = routing_fields(note)
    if len(fields) < 4:
        return None
    words = [w for w in re.findall(r"[a-z]+", fields[-1].lower()) if w not in ("stake", "stakes")]
    if len(words) != 1 or re.search(r"[?!]", fields[-1]):
        return None
    return _STAKES_WORDS.get(words[0])


def config_hash(cfg):
    """Short hash of the parsed config, logged on every row so reviews can split rows by config."""
    try:
        return hashlib.sha256(json.dumps(cfg, sort_keys=True).encode("utf-8")).hexdigest()[:8]
    except (TypeError, ValueError):
        return None


def agent_profile(agent_type, cfg):
    """(default_model, default_effort, policy, kind) for an agent type."""
    a = cfg.get("agents", {}).get(agent_type)
    if a:
        return a.get("default_model"), a.get("default_effort"), a.get("policy", "route"), "builtin"
    if agent_type and re.fullmatch(r"[\w-]+", agent_type):
        for base in (REPO / ".claude/agents", Path.home() / ".claude/agents"):
            fm = frontmatter(base / f"{agent_type}.md")
            if fm:
                return fm.get("model") or "inherit", fm.get("effort"), "route", "specialist"
    return None, None, "observe", "unknown"


def parent_model(transcript_path, cfg):
    """(model alias, effort) of the session's last assistant turn (read locally, never sent)."""
    model, effort = None, None
    try:
        p = Path(transcript_path)
        size = p.stat().st_size
        with open(p, "rb") as f:
            f.seek(max(0, size - 300_000))
            tail = f.read().decode("utf-8", "replace")
        for line in reversed(tail.splitlines()):
            if '"assistant"' not in line:
                continue
            m = re.search(r'"model"\s*:\s*"(claude-[a-z0-9.-]+)"', line)
            if m:
                model = alias_of(m.group(1))
                eff = re.search(r'"effort"\s*:\s*"(low|medium|high|xhigh|max)"', line)
                effort = eff.group(1) if eff else None
                break
    except (OSError, TypeError, ValueError):
        pass
    return model or alias_of(cfg.get("parent_model_assumed", "opus")), effort


# ---------------------------------------------------------------- log

def log_dir(cfg):
    return REPO / cfg.get("log", {}).get("dir", ".claude/state/jev-router/log")


def safe_sid(sid):
    return re.sub(r"[^A-Za-z0-9_-]", "", str(sid or ""))[:80] or "unknown"


def session_log_path(cfg, sid):
    d = log_dir(cfg)
    existing = sorted(d.glob(f"*_{sid}.jsonl")) if d.is_dir() else []
    if existing:
        return existing[0]
    return d / f"{time.strftime('%Y-%m-%d')}_{sid}.jsonl"


def read_rows(path):
    rows = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    continue
    except OSError:
        pass
    return rows


def session_stats(rows):
    pre = [r for r in rows if r.get("event") == "pre"]
    calls = sum(1 for r in pre if r.get("jev", {}).get("called"))
    hard = sum(1 for r in pre if r.get("jev", {}).get("error") in HARD_ERRORS)
    soft_run = 0
    for r in reversed([r for r in pre if r.get("jev", {}).get("called")]):
        err = r["jev"].get("error")
        if err and err not in HARD_ERRORS:
            soft_run += 1
        else:
            break
    fable = sum(1 for r in pre if r.get("final_model") == "fable" and r.get("path") in ("routed", "explicit"))
    return {"calls": calls, "hard": hard, "soft_run": soft_run, "fable": fable}


def append_row(path, row):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, separators=(",", ":"), ensure_ascii=False) + "\n")


# ---------------------------------------------------------------- Jev

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def call_jev(state, cfg):
    """POST state + QUESTIONS to Jev. Returns (response_dict, latency_ms). Raises JevError."""
    j = cfg["jev"]
    body = json.dumps({"model": j["model"], "state": state, "questions": QUESTIONS}).encode("utf-8")
    req = urllib.request.Request(j["url"], data=body, method="POST", headers={
        "Content-Type": "application/json",
        # Cloud sessions: the proxy injects the saved key for api.typesafe.ai and overwrites this.
        "Authorization": "Bearer " + (os.environ.get("TYPESAFE_API_KEY") or "proxy-injected"),
        "User-Agent": j.get("user_agent", "jev-router/1.0"),
    })
    opener = urllib.request.build_opener(_NoRedirect)
    t0 = time.monotonic()
    # Total deadline via a worker thread: works on every OS and also bounds DNS + slow trickles.
    box = {}

    def work():
        try:
            with opener.open(req, timeout=float(j.get("socket_timeout_s", 2.5))) as resp:
                box["raw"] = resp.read(200_000)
        except BaseException as e:  # re-raised in the caller thread
            box["err"] = e

    th = threading.Thread(target=work, daemon=True)
    th.start()
    th.join(float(j.get("total_deadline_s", 4.0)))
    try:
        if th.is_alive():
            raise JevError("timeout")
        if "err" in box:
            raise box["err"]
        raw = box["raw"]
    except JevError:
        raise
    except urllib.error.HTTPError as e:
        try:
            text = e.read(2000).decode("utf-8", "replace").lower()
        except Exception:
            text = ""
        if 300 <= e.code < 400:
            raise JevError("redirect", e.code)
        if e.code == 401:
            raise JevError("auth_rejected", 401)
        if e.code == 403:
            raise JevError("cloudflare_block" if ("1010" in text or "cloudflare" in text) else "auth_rejected", 403)
        if e.code == 429:
            raise JevError("rate_limited", 429)
        if e.code >= 500:
            raise JevError("upstream_5xx", e.code)
        raise JevError("http_other", e.code)
    except urllib.error.URLError as e:
        reason = e.reason
        if "tunnel connection failed" in str(reason).lower():
            raise JevError("proxy_denied")
        if isinstance(reason, ssl.SSLError):
            raise JevError("tls")
        if isinstance(reason, (socket.timeout, TimeoutError)):
            raise JevError("timeout")
        raise JevError("network")
    except (socket.timeout, TimeoutError):
        raise JevError("timeout")
    except ssl.SSLError:
        raise JevError("tls")
    except OSError:
        raise JevError("network")
    except Exception:
        raise JevError("network")
    latency = int((time.monotonic() - t0) * 1000)
    try:
        data = json.loads(raw.decode("utf-8"))
    except ValueError:
        raise JevError("bad_json")
    if not isinstance(data, dict):
        raise JevError("bad_json")
    return data, latency


def _num(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def parse_answers(resp):
    """Validate each answer against its question. Invalid or missing answers become None."""
    a = resp.get("answers") if isinstance(resp.get("answers"), dict) else {}
    out = {}
    for qid, q in QUESTIONS.items():
        x = a.get(qid)
        out[qid] = None
        if not isinstance(x, dict) or x.get("type") != q["type"]:
            continue
        if q["type"] == "noul":
            v = _num(x.get("noul"))
            if v is not None and 0.0 <= v <= 1.0:
                out[qid] = v
        elif q["type"] == "score":
            s, c = _num(x.get("score")), _num(x.get("confidence"))
            if s is not None and c is not None and 0.0 <= s <= len(q["criteria"]) - 1 and 0.0 <= c <= 1.0:
                out[qid] = (s, c)
        elif q["type"] == "choice":
            ch, c = x.get("choice"), _num(x.get("confidence"))
            if ch in q["criteria"] and c is not None and 0.0 <= c <= 1.0:
                out[qid] = (ch, c)
    return out


def parse_probs(resp):
    """Per-level probabilities of each Score answer, for logging only (decide() reads positions).

    The TypeSafe guide: a Score position can hide a two-peaked answer, so reviews read the levels.
    """
    a = resp.get("answers") if isinstance(resp.get("answers"), dict) else {}
    out = {}
    for qid, q in QUESTIONS.items():
        x = a.get(qid)
        if q["type"] != "score" or not isinstance(x, dict) or not isinstance(x.get("probabilities"), dict):
            continue
        p = [_num(x["probabilities"].get(str(i))) for i in range(len(q["criteria"]))]
        if all(v is not None and 0.0 <= v <= 1.0 for v in p):
            out[qid] = [round(v, 3) for v in p]
    return out


# ---------------------------------------------------------------- decision (pure)

def decide(ans, ctx, cfg):
    """Map Jev's judgments to (model or None, effort or None, reason). None = keep the default.

    ctx: default_model (alias, inherit already resolved), default_effort, agent_kind,
         has_rl, nested, fable_used, explicit_effort, declared_stakes (low|medium|high|None).
    The model decision reads Score positions, not confidence (confidence measures how
    concentrated the answer is, not how likely it is right).
    """
    th, fb = cfg["thresholds"], cfg["fable"]
    info = ans.get("enough_info")
    d, dconf = ans.get("difficulty") or (None, None)
    care, cconf = ans.get("care") or (None, None)
    stakes = ctx.get("declared_stakes")
    prot = [ans.get(q) for q in PROTECTION_QUESTIONS]
    protected = any(v is None or v >= th["protect_min"] for v in prot)
    default = ctx.get("default_model")
    reasons = []

    def protect(model):
        """Protected work never runs below Opus, on every path (OS rule)."""
        if protected and MODEL_RANK.get(model or default, -1) < MODEL_RANK["opus"]:
            reasons.append("protected-upgrade")
            return "opus"
        return model

    if info is None or info < th["info_min"]:
        reasons.append("thin_input")
        model = protect(None)
        effort = None
        if model and ctx.get("explicit_effort") is None:
            effort = eff_max(ctx.get("default_effort"), th["protect_effort_floor"]) if ctx.get("default_effort") else None
        return model, effort, ",".join(reasons)

    # --- model
    model = None
    if d is not None:
        s = th["sonnet"]
        if (fb.get("enabled") and d >= fb["min_difficulty"] and dconf is not None and dconf >= fb["min_confidence"]
                and info >= fb["min_enough_info"] and (ctx.get("has_rl") or not fb["require_routing_line"])
                and ctx.get("fable_used", 0) < fb["max_per_session"]
                and (fb["allow_nested"] or not ctx.get("nested"))
                and ctx.get("agent_type") not in fb.get("exclude_agents", [])):
            model = "fable"
        elif (stakes == "low" and d <= s["max_difficulty"] and not protected
                and info >= s.get("min_info", th["info_min"])):
            model = "sonnet"
        else:
            model = "opus"
        if model != "fable" and default in MODEL_RANK and MODEL_RANK[model] > MODEL_RANK[default]:
            model = None
            reasons.append("no-upgrade")
    else:
        reasons.append("no-difficulty")
    model = protect(model)

    # --- effort
    effort = None
    guarded = protected or stakes == "high"
    floor = th["protect_effort_floor"] if guarded else None
    builtin = ctx.get("agent_kind") == "builtin"
    if care is not None and cconf is not None and cconf >= th["effort_min_conf"]:
        b = th["effort_bands"]
        if care < b[0]:
            effort = "low"
        elif care < b[1]:
            effort = "medium"
        elif care < b[2]:
            effort = "high"
        elif care < b[3]:
            effort = "xhigh"
        else:
            effort = "max" if (cconf >= th["max_effort_min_conf"] and d is not None and dconf is not None
                               and dconf >= th["max_effort_min_conf"]
                               and d >= th["max_effort_min_difficulty"]) else "xhigh"
        allow_max = effort == "max" and not builtin
        effort = eff_max(effort, floor)
        if not allow_max:
            effort = eff_min(effort, th["builtin_effort_ceiling"] if builtin else th["effort_ceiling"])
        if guarded and ctx.get("default_effort"):
            effort = eff_max(effort, ctx["default_effort"])  # never lower guarded work below its default
    elif floor and ctx.get("default_effort"):
        effort = eff_max(ctx["default_effort"], floor)  # only ever raises a known default
    final_model = model or default
    if final_model == "fable":
        lo, hi = th["fable_effort"]
        effort = eff_min(eff_max(effort or lo, lo), hi)
    if ctx.get("explicit_effort"):
        effort = None  # an effort set on purpose wins

    if model is not None and model == default:
        model = None
    if effort is not None and effort == ctx.get("default_effort"):
        effort = None
    if protected:
        reasons.append("protected")
    return model, effort, ",".join(reasons) or "ok"


# ---------------------------------------------------------------- events

def emit(obj):
    sys.stdout.write(json.dumps(obj))
    sys.stdout.flush()


def handle_pre(data, cfg, selftest=False):
    ti = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    sid = safe_sid(data.get("session_id"))
    agent_type = ti.get("subagent_type") or "general-purpose"
    note, is_redo = routing_line(ti.get("prompt"))
    explicit_model = ti.get("model") or None
    explicit_effort = ti.get("effort") or None
    default_model, default_effort, policy, kind = agent_profile(agent_type, cfg)
    parent_effort = None
    if default_model == "inherit" or (default_model is None and kind != "unknown"):
        default_model, parent_effort = parent_model(data.get("transcript_path"), cfg)
    else:
        default_model = alias_of(default_model)
    if default_effort is None and kind != "specialist":
        default_effort = parent_effort or (data.get("effort") if data.get("effort") in EFFORTS else None)

    dstakes = declared_stakes(note)
    row = {"v": 2, "event": "pre", "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "session_id": sid,
           "tool_use_id": data.get("tool_use_id"), "agent_type": agent_type if kind != "unknown" else "unknown",
           "agent_kind": kind, "nested": bool(data.get("agent_id")), "has_routing_line": note is not None,
           "routing_fields": len(routing_fields(note)), "declared_stakes": dstakes,
           "redo": is_redo, "explicit_model": alias_of(explicit_model), "explicit_effort": explicit_effort,
           "default_model": default_model, "default_effort": default_effort, "jev": {"called": False},
           "config_version": cfg.get("version"), "cfg_hash": config_hash(cfg),
           "questions_version": QUESTIONS_VERSION}
    log_on = not selftest  # rows also feed the Fable cap, call cap and breaker, so they are always written
    path = session_log_path(cfg, sid)
    if is_redo and path.exists():
        # Link a redo to the newest routed launch of the same agent type, so reviews can count
        # how often a routing choice had to be re-run (the decision's falsification metric).
        prior = [r for r in read_rows(path) if r.get("event") == "pre" and r.get("path") == "routed"
                 and r.get("agent_type") == row["agent_type"]]
        row["redo_of"] = prior[-1].get("tool_use_id") if prior else None

    def finish(path_kind, out=None, **extra):
        row.update(path=path_kind, **extra)
        if log_on:
            try:
                append_row(path, row)
            except OSError:
                pass
        if out is not None:
            emit(out)
        return row

    mode = cfg.get("mode", "live")
    if (os.environ.get("JEV_ROUTER_DISABLE") == "1" or KILL_SENTINEL.exists()
            or not cfg.get("enabled", True) or mode == "off"):
        return finish("disabled")
    if explicit_model:
        return finish("explicit", final_model=alias_of(explicit_model), final_effort=explicit_effort)
    if data.get("permission_mode") == "plan":
        return finish("plan_skip")
    pin = (cfg.get("agents", {}).get(agent_type) or {}).get("pin_model") if policy == "pin" else None
    if alias_of(pin):
        if mode == "shadow" or selftest:
            return finish("shadow" if mode == "shadow" else "pinned", final_model=alias_of(pin))
        updated = dict(ti)
        updated["model"] = alias_of(pin)
        return finish("pinned", {"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "permissionDecisionReason": f"Jev router: {agent_type} pinned to {alias_of(pin)} (config)",
            "updatedInput": updated}}, final_model=alias_of(pin))
    if policy in ("observe", "pin"):
        return finish("observe")

    stats = session_stats(read_rows(path)) if path.exists() else session_stats([])
    j = cfg["jev"]
    if stats["hard"] >= j["breaker_hard_failures"] or stats["soft_run"] >= j["breaker_soft_consecutive"]:
        return finish("breaker_open")
    if stats["calls"] >= j["max_calls_per_session"]:
        return finish("call_cap")

    terms = name_terms(cfg)
    pv = cfg["privacy"]
    desc, h1 = scrub(ti.get("description") or "", terms, pv["description_max_chars"])
    rnote, h2 = scrub(note or "", terms, pv["routing_max_chars"])
    state = {"agent_type": agent_type if kind != "unknown" else "custom agent",
             "task_description": desc or "(none given)",
             "routing_note": rnote or "(none given)"}
    row.update(description_chars=len(desc), routing_chars=len(rnote), scrub_hits=h1 + h2)

    try:
        resp, latency = call_jev(state, cfg)
    except JevError as e:
        row["jev"] = {"called": True, "error": e.cls, "http_status": e.status}
        out = None
        if e.cls in HARD_ERRORS and stats["hard"] == 0 and not selftest:
            out = {"systemMessage": f"Jev router: {e.cls}. Subagents run on their default models; "
                                    "see .claude/state/jev-router/log/."}
        return finish("fallback", out)

    ans = parse_answers(resp)
    usage = resp.get("usage") if isinstance(resp.get("usage"), dict) else {}
    row["jev"] = {"called": True, "model": resp.get("model"), "latency_ms": latency,
                  "input_tokens": usage.get("input_tokens"), "error": None}
    if ans.get("difficulty") is None:
        row["jev"]["error"] = "bad_schema"
    row["answers"] = {k: (list(v) if isinstance(v, tuple) else v) for k, v in ans.items()}
    row["level_probs"] = parse_probs(resp)

    # Re-read under lock so parallel launches cannot exceed the Fable cap.
    lockf = None
    try:
        if fcntl and log_on:
            path.parent.mkdir(parents=True, exist_ok=True)
            lockf = open(str(path) + ".lock", "w")
            fcntl.flock(lockf, fcntl.LOCK_EX)
            stats = session_stats(read_rows(path))
        ctx = {"agent_type": agent_type, "agent_kind": kind, "default_model": default_model,
               "default_effort": default_effort, "has_rl": note is not None,
               "nested": bool(data.get("agent_id")), "fable_used": stats["fable"],
               "explicit_effort": explicit_effort, "declared_stakes": dstakes}
        model, effort, reason = decide(ans, ctx, cfg)
        final_model, final_effort = model or default_model, effort or explicit_effort or default_effort
        row.update(requested_model=model, requested_effort=effort, final_model=final_model,
                   final_effort=final_effort, reason=reason, fable_used_before=stats["fable"])
        if mode == "shadow" or selftest or (model is None and effort is None):
            return finish("shadow" if mode == "shadow" else "routed")
        updated = dict(ti)
        if model:
            updated["model"] = model
        if effort:
            updated["effort"] = effort
        out = {"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "permissionDecisionReason": f"Jev router: {final_model}/{final_effort or 'default'} ({reason})",
            "updatedInput": updated}}
        return finish("routed", out)
    finally:
        if lockf:
            fcntl.flock(lockf, fcntl.LOCK_UN)
            lockf.close()


def _top(obj, keys):
    """Look up keys at the top level of obj and its 'usage' dict only (never deeper)."""
    for d in (obj, obj.get("usage") if isinstance(obj, dict) else None):
        if isinstance(d, dict):
            for k in keys:
                if k in d:
                    return d[k]
    return None


def _int(v):
    return v if isinstance(v, int) and not isinstance(v, bool) else None


def _model_id(v):
    if isinstance(v, str) and re.fullmatch(r"claude-[a-z0-9.-]{1,48}", v):
        return v
    return alias_of(v) if isinstance(v, str) else None


def _result_words(tr):
    """Word count of the subagent's returned text (count only; the text is never logged)."""
    c = tr.get("content")
    if isinstance(c, str):
        return len(c.split())
    if isinstance(c, list):
        n = 0
        for b in c:
            if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str):
                n += len(b["text"].split())
        return n
    return None


def handle_post(data, cfg):
    sid = safe_sid(data.get("session_id"))
    tr = data.get("tool_response") if isinstance(data.get("tool_response"), dict) else {}
    resolved = data.get("resolvedModel") or data.get("resolved_model") or _top(tr, ("resolvedModel", "resolved_model"))
    ti = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    row = {"v": 1, "event": "post", "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "session_id": sid,
           "tool_use_id": data.get("tool_use_id"),
           "resolved_model": _model_id(resolved),
           "background": bool(ti.get("run_in_background")),
           "total_tokens": _int(_top(tr, ("totalTokens", "total_tokens"))),
           "duration_ms": _int(_top(tr, ("totalDurationMs", "duration_ms", "durationMs"))),
           "tool_uses": _int(_top(tr, ("totalToolUseCount", "tool_uses", "toolUseCount"))),
           "result_words": _result_words(tr)}
    path = session_log_path(cfg, sid)
    pre = [r for r in read_rows(path) if r.get("event") == "pre" and r.get("tool_use_id") == data.get("tool_use_id")]
    if cfg.get("log", {}).get("enabled", True):
        try:
            append_row(path, row)
        except OSError:
            pass
    if (cfg.get("post", {}).get("sonnet_redo_hint") and pre and pre[-1].get("path") == "routed"
            and pre[-1].get("requested_model") == "sonnet"):
        emit({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext":
              "Jev routed this launch to Sonnet. If the result is weak, re-run it once with model "
              "\"opus\" and a first line \"ROUTING: redo; ...\"."}})


def selftest(cfg):
    data = {"session_id": "selftest", "tool_use_id": "selftest",
            "tool_input": {"subagent_type": "general-purpose", "description": "List config files",
                           "prompt": "ROUTING: search; list of file paths; 1 input; low stakes\n(body)"}}
    row = handle_pre(data, cfg, selftest=True)
    print(json.dumps({k: row.get(k) for k in ("path", "jev", "declared_stakes", "answers", "level_probs",
                                              "final_model", "final_effort", "reason")}, indent=2))


def main(argv):
    if not os_config.load(REPO)[0]["router"].get("enabled"):
        if "--selftest" in argv:
            print("router.enabled is false in .claude/os.config.json: nothing to test")
        return 0
    try:
        cfg = load_config()
    except Exception:
        return 0
    if "--selftest" in argv:
        selftest(cfg)
        return 0
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except Exception:
        return 0
    if not isinstance(data, dict) or data.get("tool_name") != "Agent":
        return 0
    event = data.get("hook_event_name")
    if event == "PreToolUse":
        handle_pre(data, cfg)
    elif event in ("PostToolUse", "PostToolUseFailure"):
        handle_post(data, cfg)
    return 0


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception:
        pass
    sys.exit(0)
