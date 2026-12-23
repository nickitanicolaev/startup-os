#!/usr/bin/env python3
"""PreToolUse guard (Bash): keep the dev repo read-only for this workspace.

The product code belongs to its developers. The agent may read it (git log/show/diff/fetch,
cat, grep) but never changes its files, index, refs or config. The repo is `dev_repo` in
.claude/os.config.json; null turns this guard off.

`git fetch` is allowed: it only updates the local object cache and remote-tracking refs
(refs/remotes/...), which is how /hello sees what was pushed.

How it decides:
1. Text heredoc bodies (commit messages, `cat <<EOF > file` content) are dropped; a heredoc
   or here-string fed to a shell or interpreter, and every `$(...)`, is checked as code.
   Backslash-newlines are joined first.
2. The command is tokenized (shlex) into simple commands on ; && || | & newlines, with
   ( ) subshells saving and restoring the shell state. Leading shell keywords (if, then,
   do, {, !, ...), wrappers (sudo, env, timeout, nice, xargs, ...) and their option values
   are skipped to find the real command.
3. A path counts as the dev repo when it resolves into a known checkout location (next to
   this repo, the home folder, $OS_DEV_REPO) or into any checkout whose origin URL is the
   configured owner/name; it is `$OS_DEV_REPO`/`$DEV`/`$DEV_REPO` (also `${VAR:-default}`);
   it comes from `dev_repo.py --path`; or it is a variable assigned one of those (including
   `for VAR in <dev path>`). A path that cannot be resolved (it holds an unknown variable,
   or the working directory is unknown) counts when one of its segments is the repo name.
   Relative paths are joined to the tracked working directory (hook cwd, then every
   cd/pushd/env -C).
4. Deny when: git targets the dev repo (-C, --git-dir, --work-tree, GIT_DIR/GIT_WORK_TREE,
   cwd) with a subcommand that is not read-only, or writes a path into it (clone, worktree
   add, -o/--output); a fetch refspec writes outside refs/remotes/; a write tool, output
   redirect or output option targets it; interpreter code opens/writes a dev path; a
   command reading paths from xargs runs in a pipeline that names the dev repo; or any
   command other than a known reader runs with the dev repo as its working directory.
   Option values such as -m/--grep/--format are text: `log --grep=merge` and a commit
   message in this workspace that mentions the repo stay allowed.
5. Anything it cannot parse, or any internal error, falls back to: deny when the command
   names the dev repo and contains a git write verb or shell write.
Tests: .claude/state/scripts/tests/test_scripts.py (TestHooks).
"""
import json
import os
import re
import shlex
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / ".claude/state/scripts"))
import os_config  # noqa: E402

DEV = None            # {slug, name, branch, authors} from the config, set by configure()
NAME = "\0"           # the dev repo's folder name; never matches while the guard is off
NAME_RE = re.compile(r"(?!)")
CODE_DEV_PATH = re.compile(r"(?!)")
DEV_MARK = "/__DEV_REPO__"
DEV_VARS_DEFAULT = {"OS_DEV_REPO", "DEV", "DEV_REPO", "DEVREPO"}
MAX_DEPTH = 8

SEPARATORS = {";", "&&", "||", "|", "&", "\n", ";;", "|&", ";&", ";;&"}
OPENERS = {"(", "<(", ">(", "$("}
REDIRECTS = {">", ">>", ">|", "&>", "&>>", ">&", "<>"}
KEYWORDS = {"if", "then", "else", "elif", "do", "while", "until", "!", "{", "}", "fi", "done",
            "esac", "time", "coproc"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "fish"}
INTERPRETERS = re.compile(r"^(python[0-9.]*|perl|ruby|node|php|deno|bun|osascript)$")
# wrapper -> options that take a value; WRAPPER_POSITIONALS: leading operands before the command
WRAPPERS = {
    "sudo": {"-u", "-g", "-C", "-h", "-p", "-U", "-r", "-t", "-D", "--user", "--group"},
    "env": {"-u", "--unset", "-C", "--chdir", "-S", "--split-string"},
    "nice": {"-n", "--adjustment"}, "ionice": {"-c", "-n", "-p", "-t"},
    "timeout": {"-k", "--kill-after", "-s", "--signal"}, "stdbuf": {"-i", "-o", "-e"},
    "xargs": {"-I", "-n", "-P", "-L", "-d", "-s", "-E", "-a", "--max-args", "--max-procs",
              "--delimiter", "--arg-file", "--replace"},
    "flock": {"-w", "--timeout", "-E"}, "taskset": set(), "setsid": set(), "nohup": set(),
    "command": set(), "builtin": set(), "exec": {"-a"}, "chronic": set(), "unbuffer": set(),
    "doas": {"-u"}, "watch": {"-n", "-d"},
}
WRAPPER_POSITIONALS = {"timeout": 1, "taskset": 1, "flock": 1}
READERS = {
    "cat", "ls", "grep", "egrep", "fgrep", "rg", "ag", "head", "tail", "wc", "sed", "awk", "gawk",
    "less", "more", "file", "stat", "tree", "diff", "cmp", "echo", "printf", "pwd", "jq", "yq",
    "sort", "uniq", "cut", "tr", "basename", "dirname", "realpath", "readlink", "du", "df", "test",
    "[", "[[", "true", "false", ":", "date", "which", "type", "xxd", "od", "hexdump", "nl", "column",
    "comm", "join", "paste", "fold", "fmt", "md5sum", "sha1sum", "sha256sum", "find", "fd",
    "strings", "base64", "curl", "sleep", "wait", "exit", "return", "set", "shopt", "unset", "local",
    "export", "declare", "readonly", "typeset", "read", "source", ".", "alias", "hash", "fc",
}
BUILD_DIR_OPTS = {"-C", "--prefix", "--directory", "--project", "--cwd", "--dir", "--manifest-path"}
BUILD_TOOLS = {"make", "npm", "npx", "pnpm", "yarn", "uv", "uvx", "pip", "pip3", "poetry", "pre-commit",
               "tox", "nox", "cargo", "go", "bundle", "rake", "gradle", "mvn", "just", "task",
               "docker", "docker-compose", "pytest", "ruff", "black", "prettier", "eslint", "biome"}
GIT_READ = {
    "log", "show", "diff", "status", "ls-files", "ls-tree", "ls-remote", "rev-parse", "rev-list",
    "cat-file", "blame", "annotate", "grep", "describe", "shortlog", "whatchanged", "name-rev",
    "merge-base", "cherry", "for-each-ref", "show-ref", "show-branch", "count-objects", "fsck",
    "verify-commit", "verify-tag", "var", "help", "version", "check-ignore", "check-attr",
    "check-ref-format", "diff-tree", "diff-index", "diff-files", "range-diff", "archive",
    "get-tar-commit-id", "--version", "--help",
}
GIT_PATH_WRITERS = {"clone", "init", "worktree", "bundle", "format-patch", "apply", "am", "archive"}
GIT_GLOBAL_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env",
                         "--super-prefix"}
GIT_WRITE_WORDS = re.compile(
    r"\bgit\b[^|;&\n]{0,200}(?<![/.\w])(add|commit|push|pull|merge|rebase|reset|stash|tag|"
    r"cherry-pick|am|apply|gc|(?<!--)prune|rm|mv|clean|switch|checkout|restore|revert|notes|"
    r"update-ref|update-index|read-tree|clone|worktree|branch\s+-[dDmMcCf]|config\s+--(?:add|unset|replace)|"
    r"remote\s+(?:add|remove|rm|rename|set-url|set-head))\b")
SHELL_WRITE_WORDS = re.compile(r">>?|\b(rm|mv|cp|tee|touch|truncate|ln|install|mkdir|chmod|dd|"
                               r"patch|unlink|shred|rsync)\b|sed\s+-[a-zA-Z]*i|perl\s+-[a-zA-Z]*i")
CODE_WRITE = re.compile(
    r"write_text|write_bytes|open\([^)]*['\"][wax+]|\.unlink\(|os\.remove|os\.rename|os\.replace|"
    r"rmtree|shutil\.(copy|move)|\.mkdir\(|\.rename\(|\.touch\(|os\.system|subprocess|Popen|"
    r"check_call|check_output|File\.write|fs\.write|writeFileSync|\bunlink\(|\brename\(|\bsystem\(")
CODE_SHELL_OUT = re.compile(r"subprocess|os\.system|Popen|check_call|check_output|\bsystem\(|`")
CODE_GIT_WRITE = re.compile(r"\b(commit|push|reset|checkout|pull|merge|rebase|apply|clean|restore|"
                            r"switch|stash|rm|mv|tee|touch|truncate)\b")


def configure(cfg):
    """Point the guard at the configured dev repo. Returns False when there is none."""
    global DEV, NAME, NAME_RE, CODE_DEV_PATH
    DEV = os_config.dev_repo(cfg)
    if not DEV:
        return False
    NAME = DEV["name"]
    word = r"(?<![\w.-])" + re.escape(NAME) + r"(?![\w-]|\.\w)"
    NAME_RE = re.compile(word)
    CODE_DEV_PATH = re.compile(
        r"\b(open|Path|PurePath|os\.path\.join|io\.open|codecs\.open)\s*\([^)]*" + word)
    return True


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": (
            f"Write against the {NAME} dev repo blocked ({reason}). The dev repo is "
            "read-only from this workspace: git log/show/diff/status/fetch, cat and grep stay "
            "allowed; commits, resets, checkouts, redirects, builds and file writes into it are "
            "denied. Read latest files with `git -C <dev> show origin/<branch>:<path>`; to run "
            "commands of this workspace, `cd` back to it first."),
    }}))
    sys.exit(0)


def dev_roots():
    return os_config.dev_roots(ROOT, DEV) if DEV else []


class Ctx:
    def __init__(self, cwd, roots):
        self.cwd = cwd            # absolute path string, or None when unknown
        self.roots = roots
        self.dev_vars = set(DEV_VARS_DEFAULT)
        self.env = {}             # exported GIT_DIR / GIT_WORK_TREE
        self.cwd_dev = False
        self.mentions_dev = False

    def copy(self):
        c = Ctx(self.cwd, self.roots)
        c.dev_vars, c.env = set(self.dev_vars), dict(self.env)
        c.cwd_dev, c.mentions_dev = self.cwd_dev, self.mentions_dev
        return c


def _path_is_dev(p, roots):
    """p: an absolute or relative path string without shell syntax."""
    if p.startswith("/"):
        return bool(DEV) and os_config.in_dev_repo(p, DEV, roots)
    return _names_dev(p)


def _names_dev(t):
    """Does a path that cannot be resolved name the dev repo's folder?"""
    return NAME in [s.rstrip("}") for s in re.split(r"[\\/]", t) if s]


def is_dev(tok, ctx, relative_ok=False):
    """Does this word name a path inside the dev repo?"""
    if not tok:
        return False
    t = tok.strip("\"'")
    if DEV_MARK in t:
        return True
    m = re.match(r"^\$\{(\w+)(?::?[-=+?]([^}]*))?\}(?:/|$)", t) or re.match(r"^\$(\w+)(?:/|$)", t)
    if m:
        if m.group(1) in ctx.dev_vars:
            return True
        if m.lastindex and m.lastindex >= 2 and m.group(2) and is_dev(m.group(2), ctx, relative_ok):
            return True
    if "$" in t or "__SUBST__" in t:
        return _names_dev(t)
    p = os.path.expanduser(t)
    if p.startswith("/"):
        return _path_is_dev(os.path.normpath(p), ctx.roots)
    if ctx.cwd and (relative_ok or "/" in p):
        return _path_is_dev(os.path.normpath(os.path.join(ctx.cwd, p)), ctx.roots)
    if "/" in p and _names_dev(p):
        return True
    return relative_ok and (_names_dev(p) or (ctx.cwd_dev and not t.startswith("..")))


def change_dir(ctx, dest):
    """Apply cd/pushd/env -C to ctx."""
    d = (dest or "~").strip("\"'")
    dev = is_dev(d, ctx, relative_ok=True)
    p = os.path.expanduser(d)
    if "$" in d or d == "-":
        ctx.cwd = None
    elif p.startswith("/"):
        ctx.cwd = os.path.normpath(p)
    elif ctx.cwd:
        ctx.cwd = os.path.normpath(os.path.join(ctx.cwd, p))
    ctx.cwd_dev = dev


# ---------- pre-processing ----------

HEREDOC_OPEN = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][\w-]*)\1")
SCRIPT_CONSUMER = re.compile(r"\b(bash|sh|zsh|dash|ksh|fish|eval|source|exec|xargs|python[0-9.]*|"
                             r"perl|ruby|node|php|deno|bun|osascript)\b|(?:^|[|;&]\s*)\.\s")


def split_heredocs(cmd):
    """Remove heredoc bodies. Returns (command without bodies, [(kind, body)])."""
    lines, out, extra, i = cmd.split("\n"), [], [], 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        opens = [m for m in HEREDOC_OPEN.finditer(line) if not line[:m.start()].endswith("<")]
        if opens:
            j, bodies = i + 1, []
            for m in opens:  # several heredocs on one line are read in order
                k = j
                while k < len(lines) and lines[k].strip() != m.group(2):
                    k += 1
                if k >= len(lines):
                    break
                bodies.append((m, "\n".join(lines[j:k])))
                j = k + 1
            if bodies and len(bodies) == len(opens):
                rest = HEREDOC_OPEN.sub(" ", line)
                consumer = SCRIPT_CONSUMER.search(rest)
                for m, body in bodies:
                    if consumer:
                        word = consumer.group(1) or "sh"
                        extra.append(("code" if INTERPRETERS.match(word) else "shell", body))
                out.append(lines[j - 1])
                i = j
                continue
        i += 1
    return "\n".join(out), extra


def split_substitutions(cmd):
    """Replace each top-level $(...) / `...` (outside single quotes) with a marker."""
    out, inner, i, n, sq = [], [], 0, len(cmd), False
    while i < n:
        c = cmd[i]
        if c == "'" and not sq:
            sq = True
            out.append(c)
            i += 1
            continue
        if c == "'" and sq:
            sq = False
            out.append(c)
            i += 1
            continue
        if sq:
            out.append(c)
            i += 1
            continue
        if cmd.startswith("$(", i) and not cmd.startswith("$((", i):
            depth, j, q = 1, i + 2, None
            while j < n and depth:
                ch = cmd[j]
                if q:
                    if ch == q:
                        q = None
                elif ch == "'":
                    q = ch
                elif cmd.startswith("$(", j):
                    depth += 1
                    j += 1
                elif ch == ")":
                    depth -= 1
                j += 1
            body = cmd[i + 2:j - 1]
            inner.append(body)
            out.append(DEV_MARK if ("dev_repo.py" in body and "--path" in body) else "__SUBST__")
            i = j
        elif c == "`":
            j = cmd.find("`", i + 1)
            j = n if j < 0 else j
            body = cmd[i + 1:j]
            inner.append(body)
            out.append(DEV_MARK if ("dev_repo.py" in body and "--path" in body) else "__SUBST__")
            i = j + 1
        else:
            out.append(c)
            i += 1
    return "".join(out), inner


OPERATORS = sorted(["&&", "||", ";;&", ";;", ";&", "|&", "&>>", "&>", ">>", ">|", ">&", "<<<", "<<-", "<<",
                    "<>", "<(", ">(", "(", ")", ";", "|", "&", "<", ">", "\n"], key=len, reverse=True)


def split_ops(tok):
    """shlex groups adjacent operator characters (`);`, `()`): split them back into operators."""
    if not tok or any(c not in "();<>|&\n" for c in tok):
        return [tok]
    out, i = [], 0
    while i < len(tok):
        op = next((o for o in OPERATORS if tok.startswith(o, i)), tok[i])
        out.append(op)
        i += len(op)
    return out


def tokenize(cmd):
    lex = shlex.shlex(cmd, posix=True, punctuation_chars="();<>|&\n")
    lex.whitespace = " \t\r"
    lex.whitespace_split = True
    lex.commenters = ""
    return [t for tok in lex for t in split_ops(tok)]


def mentions_dev(cmd, ctx):
    if NAME_RE.search(cmd) or DEV_MARK in cmd or "OS_DEV_REPO" in cmd or any(r in cmd for r in ctx.roots):
        return True
    return any(re.search(r"\$\{?" + re.escape(v) + r"\b", cmd) for v in ctx.dev_vars)


# ---------- per-command checks ----------

def git_verdict(words, ctx, assigns, via_xargs):
    env = {**ctx.env, **assigns}
    target_dev = ctx.cwd_dev or any(is_dev(env.get(k, ""), ctx, True) for k in ("GIT_DIR", "GIT_WORK_TREE"))
    sub_ctx = ctx
    base = os.path.basename(words[0])
    i, sub = 1, None
    if base.startswith("git-"):
        sub = base[4:]
    else:
        while i < len(words):
            w = words[i]
            if w in GIT_GLOBAL_WITH_VALUE and i + 1 < len(words):
                val = words[i + 1]
                if w == "-C":
                    sub_ctx = sub_ctx.copy()
                    change_dir(sub_ctx, val)
                    target_dev = sub_ctx.cwd_dev
                elif w in ("--git-dir", "--work-tree"):
                    target_dev = target_dev or is_dev(val, sub_ctx, True)
                i += 2
                continue
            if w.startswith("--git-dir=") or w.startswith("--work-tree="):
                target_dev = target_dev or is_dev(w.split("=", 1)[1], sub_ctx, True)
                i += 1
                continue
            if w.startswith("-"):
                i += 1
                continue
            sub = w
            i += 1
            break
    if sub is None:
        return None
    if via_xargs and ctx.mentions_dev:
        target_dev = True
    args = words[i:]
    flags = [a for a in args if a.startswith("-")]
    pos = [a for a in args if not a.startswith("-")]
    fl = {f.split("=")[0] for f in flags}
    # writes of paths into the dev repo, whatever the target repository
    if sub in GIT_PATH_WRITERS or sub in GIT_READ or sub == "diff":
        for k, a in enumerate(args):
            out = None
            if a in ("-o", "--output", "--output-directory") and k + 1 < len(args):
                out = args[k + 1]
            elif a.startswith("--output=") or a.startswith("--output-directory=") or a.startswith("--directory="):
                out = a.split("=", 1)[1]
            if out and (is_dev(out, sub_ctx, True) if target_dev else is_dev(out, ctx)):
                return f"git {sub} writing into the dev repo"
        dests = pos[1:] if sub == "clone" else pos if sub == "init" else (pos[1:] if pos[:1] == ["add"] else [])
        if any(is_dev(p, ctx, True) for p in dests):
            return f"git {sub} into the dev repo"
        if sub == "bundle" and pos[:1] == ["create"] and len(pos) > 1 and \
                (target_dev or is_dev(pos[1], ctx)):
            return "git bundle create"
    if sub == "fetch":
        for a in pos:
            if ":" in a and not re.match(r"^[\w.+-]+://|^[\w.-]+@", a):
                dst = a.split(":", 1)[1]
                if dst and not dst.startswith("refs/remotes/"):
                    return "git fetch into local branches" if target_dev else None
        if fl & {"--update-head-ok", "-u", "--upload-pack"} and target_dev:
            return "git fetch --update-head-ok/--upload-pack"
        return None
    if not target_dev:
        return None
    if sub in GIT_READ:
        return None
    if sub == "format-patch":
        return None if "--stdout" in args else "git format-patch"
    if sub == "branch":
        writes = {"-d", "-D", "-m", "-M", "-c", "-C", "-f", "--force", "--delete", "--move", "--copy",
                  "-u", "--set-upstream-to", "--unset-upstream", "--edit-description", "--track"}
        reads = {"-a", "-r", "-l", "--list", "--contains", "--no-contains", "--merged", "--no-merged",
                 "--points-at", "--show-current", "-v", "-vv", "--all", "--remotes"}
        if fl & writes:
            return "git branch (write)"
        return None if (not pos or fl & reads) else "git branch (create)"
    if sub == "tag":
        if not args or fl & {"-l", "--list", "-n", "--contains", "--points-at", "--merged",
                             "--no-merged", "-v", "--verify"}:
            return None
        return "git tag"
    if sub == "stash" and pos[:1] in (["list"], ["show"]):
        return None
    if sub == "remote" and (not pos or pos[0] in {"show", "get-url", "update"}):
        return None
    if sub == "config":
        if fl & {"--add", "--unset", "--unset-all", "--replace-all", "--rename-section",
                 "--remove-section", "-e", "--edit"}:
            return "git config (write)"
        if fl & {"--get", "--get-all", "--get-regexp", "-l", "--list"} or len(pos) <= 1:
            return None
        return "git config (set)"
    if sub in {"notes", "reflog", "worktree", "sparse-checkout", "lfs"} and \
            (not pos or pos[0] in {"list", "show", "ls-files", "status"}):
        return None
    if sub == "symbolic-ref" and len(pos) <= 1 and "-d" not in flags:
        return None
    if sub == "submodule" and pos[:1] in (["status"], ["summary"]):
        return None
    return f"git {sub}"


def file_operands(cmd, args):
    """Operands of sed/perl/awk that are files (skip scripts and option values)."""
    out, script_seen, k = [], False, 0
    code_opts = {"sed": {"-e", "--expression", "-f", "--file"}, "perl": {"-e", "-E", "-M", "-m", "-I"},
                 "awk": {"-f", "-v", "-i", "--file", "--include", "--assign"}}[cmd]
    has_code_opt = any(a in code_opts or any(a.startswith(o + "=") for o in code_opts if o.startswith("--"))
                       for a in args) or (cmd == "perl" and any(re.match(r"^-[a-zA-Z]*[eE]$", a) for a in args))
    while k < len(args):
        a = args[k]
        if a in code_opts or (cmd == "perl" and re.match(r"^-[a-zA-Z]*[eE]$", a)):
            k += 2
            continue
        if a.startswith("-"):
            k += 1
            continue
        if not has_code_opt and not script_seen:
            script_seen = True
            k += 1
            continue
        out.append(a)
        k += 1
    return out


def tool_verdict(words, ctx, via_xargs):
    """File-writing tools and builds. Returns a reason when a target is in the dev repo."""
    cmd = os.path.basename(words[0])
    args = words[1:]
    pos = [a for a in args if not a.startswith("-")]
    dev = lambda a: is_dev(a, ctx, relative_ok=True)  # noqa: E731
    if via_xargs and ctx.mentions_dev and cmd in {"rm", "rmdir", "unlink", "shred", "mv", "touch", "truncate",
                                                    "mkdir", "chmod", "chown", "tee", "cp", "ln", "sed", "perl"}:
        return f"xargs {cmd} in a pipeline that names the dev repo"
    if cmd in {"rm", "rmdir", "unlink", "shred", "mv", "touch", "truncate", "mkdir", "chmod", "chown",
               "chgrp", "setfacl", "tee"} and any(dev(a) for a in pos):
        return cmd
    if cmd in {"cp", "ln", "install", "rsync", "scp"} and pos:
        t = None
        for k, a in enumerate(args):  # -t DIR / --target-directory=DIR
            if a in ("-t", "--target-directory") and k + 1 < len(args):
                t = args[k + 1]
            elif a.startswith("--target-directory="):
                t = a.split("=", 1)[1]
        if dev(t or pos[-1]):
            return f"{cmd} into the dev repo"
    if cmd == "sed" and any(a == "--in-place" or a.startswith("--in-place=") or
                            (re.match(r"^-[a-zA-Z]*i", a) and not a.startswith("--")) for a in args):
        if any(dev(a) for a in file_operands("sed", args)):
            return "sed -i"
    if cmd == "perl" and any(re.match(r"^-[a-zA-Z]*i", a) for a in args):
        if any(dev(a) for a in file_operands("perl", args)):
            return "perl -i"
    if cmd in ("awk", "gawk") and "inplace" in args and any(dev(a) for a in file_operands("awk", args)):
        return "awk -i inplace"
    if cmd == "dd" and any(a.startswith("of=") and dev(a[3:]) for a in args):
        return "dd of="
    if cmd in {"patch", "unzip", "tar", "git-apply"}:
        d = None
        for k, a in enumerate(args):
            if a in ("-d", "-C", "--directory") and k + 1 < len(args):
                d = args[k + 1]
            elif a.startswith("--directory="):
                d = a.split("=", 1)[1]
        extracting = cmd != "tar" or any(a == "--extract" or a == "--get" or
                                         re.match(r"^-?[a-zA-Z]*x[a-zA-Z]*$", a) for a in args)
        if extracting and ((d and dev(d)) or (not d and ctx.cwd_dev)):
            return cmd
        if cmd == "patch" and pos and dev(pos[0]):
            return "patch"
    if cmd == "find" and pos and dev(pos[0]):
        if "-delete" in args or "-fprint" in args:
            return "find -delete"
        for k, a in enumerate(args):
            if a in ("-exec", "-execdir", "-ok", "-okdir") and k + 1 < len(args):
                sub = os.path.basename(args[k + 1])
                rest = args[k + 2:]
                if sub not in READERS or (sub == "sed" and any(re.match(r"^-[a-zA-Z]*i", x) for x in rest)):
                    return f"find -exec {sub}"
    if cmd in BUILD_TOOLS:
        for k, a in enumerate(args):
            val = args[k + 1] if a in BUILD_DIR_OPTS and k + 1 < len(args) else (
                a.split("=", 1)[1] if "=" in a and a.split("=")[0] in BUILD_DIR_OPTS else None)
            if val and dev(val):
                return f"{cmd} run inside the dev repo"
    if cmd == "wget":
        for k, a in enumerate(args):
            if a in ("-P", "--directory-prefix") and k + 1 < len(args) and dev(args[k + 1]):
                return "wget -P"
        if ctx.cwd_dev and not any(a in ("-O", "--output-document", "--spider") or
                                   a.startswith("--output-document=") for a in args):
            return "wget downloading into the dev repo"
    if cmd == "curl" and ctx.cwd_dev and any(a in ("-O", "--remote-name", "--remote-name-all") or
                                             re.match(r"^-[a-zA-Z]*O[a-zA-Z]*$", a) for a in args):
        return "curl -O into the dev repo"
    for k, a in enumerate(args):  # generic output options (curl -o, -sSo, wget -O, sort -o, --output=)
        val = None
        if (a in ("--output", "--output-document", "--outfile") or re.match(r"^-[a-zA-Z]*[oO]$", a)) \
                and k + 1 < len(args):
            val = args[k + 1]
        elif re.match(r"^--(output|output-document|outfile)=", a):
            val = a.split("=", 1)[1]
        if val and dev(val):
            return f"{cmd} {a}"
    return None


def code_verdict(code, ctx):
    for line in code.split("\n"):
        if not CODE_WRITE.search(line):
            continue
        if ctx.cwd_dev:
            return "interpreter code writing inside the dev repo"
        if CODE_DEV_PATH.search(line) or DEV_MARK in line or "dev_repo.find" in line or \
                re.search(r"environ[^\n]*OS_DEV_REPO", line) or any(r in line for r in ctx.roots):
            return "interpreter code writing into the dev repo"
        if CODE_SHELL_OUT.search(line) and NAME_RE.search(line) and CODE_GIT_WRITE.search(line):
            return "interpreter code running a write against the dev repo"
    return None


def strip_redirects(words, ctx):
    """Returns (words without redirections, here-strings, reason or None)."""
    clean, here, k = [], [], 0
    while k < len(words):
        w = words[k]
        if re.match(r"^\d+$", w) and k + 1 < len(words) and words[k + 1] in REDIRECTS | {"<", "<<", "<<<"}:
            k += 1
            continue
        if w in REDIRECTS:
            tgt = words[k + 1] if k + 1 < len(words) else ""
            dup = w in (">&", "&>") and re.match(r"^(\d+|-)$", tgt or "")
            if not dup and is_dev(tgt, ctx, relative_ok=True):
                return clean, here, "output redirect into the dev repo"
            k += 2
            continue
        if w == "<<<":
            if k + 1 < len(words):
                here.append(words[k + 1])
            k += 2
            continue
        if w in ("<", "<<", "<<-"):
            k += 2
            continue
        clean.append(w)
        k += 1
    return clean, here, None


def fallback(cmd, ctx):
    if mentions_dev(cmd, ctx) and (GIT_WRITE_WORDS.search(cmd) or SHELL_WRITE_WORDS.search(cmd)):
        return "command naming the dev repo could not be fully checked"
    return None


def check(cmd, ctx, depth=0):
    """Returns a deny reason or None."""
    if depth > MAX_DEPTH:
        return fallback(cmd, ctx)
    cmd, bodies = split_heredocs(cmd)
    cmd = re.sub(r"\\\r?\n", " ", cmd)
    ctx.mentions_dev = ctx.mentions_dev or mentions_dev(cmd, ctx)
    # Bodies and substitutions run somewhere inside this command: be conservative about cwd.
    cds_dev = bool(re.search(r"\b(cd|pushd)\s+(\"|')?(" + re.escape(DEV_MARK) + r"|[^\s;&|]*" + re.escape(NAME) + r"(?![\w-])" +
                             r"|\$\{?(" + "|".join(map(re.escape, ctx.dev_vars)) + r")\b)", cmd)) or \
        any(re.search(r"\b(cd|pushd)\s+[\"']?" + re.escape(r) + r"(?![\w-])", cmd) for r in ctx.roots)
    child = ctx.copy()
    child.cwd_dev = ctx.cwd_dev or cds_dev
    for kind, body in bodies:
        r = check(body, child.copy(), depth + 1) if kind == "shell" else code_verdict(body, child)
        if r:
            return r
    cmd, subs = split_substitutions(cmd)
    for s in subs:
        r = check(s, child.copy(), depth + 1)
        if r:
            return r
    try:
        tokens = tokenize(cmd)
    except ValueError:
        return fallback(cmd, ctx)

    stack, cur = [], []
    for t in tokens + [";"]:
        if t in SEPARATORS or t in OPENERS or t == ")":
            if cur:
                r = check_simple(cur, ctx, depth)
                if r:
                    return r
            cur = []
            if t in OPENERS:
                stack.append(ctx.copy())
            elif t == ")" and stack:
                saved = stack.pop()
                ctx.cwd, ctx.cwd_dev, ctx.dev_vars, ctx.env = saved.cwd, saved.cwd_dev, saved.dev_vars, saved.env
            continue
        cur.append(t)
    return None


def check_simple(words, ctx, depth):
    words, here, r = strip_redirects(words, ctx)
    if r:
        return r
    if not words:
        return None
    if words[0] in ("for", "select"):  # for VAR in LIST: VAR names the dev repo if any item does
        if len(words) >= 3 and words[2] == "in" and any(is_dev(w, ctx, True) for w in words[3:]):
            ctx.dev_vars.add(words[1])
        return None
    if words[0] in ("case", "function"):
        return None
    assigns, via_xargs, local = {}, False, ctx
    i = 0
    while i < len(words):
        w = words[i]
        base = os.path.basename(w)
        if w in KEYWORDS:
            i += 1
            continue
        if re.match(r"^[A-Za-z_]\w*=", w):
            n, v = w.split("=", 1)
            assigns[n] = v
            i += 1
            continue
        if base in WRAPPERS:
            if base == "xargs":
                via_xargs = True
            need = WRAPPER_POSITIONALS.get(base, 0)
            i += 1
            while i < len(words):
                a = words[i]
                if a == "--":
                    i += 1
                    break
                if a.startswith("-"):
                    if base == "env" and a in ("-C", "--chdir") and i + 1 < len(words):
                        local = local.copy() if local is ctx else local
                        change_dir(local, words[i + 1])
                    elif base == "env" and a.startswith("--chdir="):
                        local = local.copy() if local is ctx else local
                        change_dir(local, a.split("=", 1)[1])
                    elif base == "env" and a in ("-S", "--split-string") and i + 1 < len(words):
                        r = check(words[i + 1], local.copy(), depth + 1)
                        if r:
                            return r
                    i += 2 if (a in WRAPPERS[base] and "=" not in a) else 1
                    continue
                if base == "env" and re.match(r"^[A-Za-z_]\w*=", a):
                    n, v = a.split("=", 1)
                    assigns[n] = v
                    i += 1
                    continue
                if need:
                    need -= 1
                    i += 1
                    continue
                break
            continue
        break
    words = words[i:]
    if not words:  # plain assignments: remember variables and exported git locations
        for n, v in assigns.items():
            (ctx.dev_vars.add if is_dev(v, ctx, True) else ctx.dev_vars.discard)(n)
            if n in ("GIT_DIR", "GIT_WORK_TREE"):
                ctx.env[n] = v
        return None
    name = os.path.basename(words[0])
    if name in ("export", "local", "declare", "readonly", "typeset"):
        for a in words[1:]:
            if re.match(r"^[A-Za-z_]\w*=", a):
                n, v = a.split("=", 1)
                (ctx.dev_vars.add if is_dev(v, ctx, True) else ctx.dev_vars.discard)(n)
                if n in ("GIT_DIR", "GIT_WORK_TREE"):
                    ctx.env[n] = v
        return None
    if name in ("cd", "pushd"):
        change_dir(ctx, words[1] if len(words) > 1 else "~")
        return None
    if name == "popd":
        ctx.cwd, ctx.cwd_dev = None, False
        return None
    if name == "git" or name.startswith("git-"):
        return git_verdict(words, local, assigns, via_xargs)
    if name == "eval":
        return check(" ".join(words[1:]), local.copy(), depth + 1)
    if name in SHELLS:
        for s in here:
            r = check(s, local.copy(), depth + 1)
            if r:
                return r
        for k, a in enumerate(words[1:], 1):
            if re.match(r"^-[a-zA-Z]*c[a-zA-Z]*$", a) and k + 1 < len(words):
                return check(words[k + 1], local.copy(), depth + 1)
        script = next((a for a in words[1:] if not a.startswith("-")), None)
        if local.cwd_dev and script and is_dev(script, local, True):
            return f"{name} running a script inside the dev repo"
        return None
    if INTERPRETERS.match(name):
        r = tool_verdict(words, local, via_xargs)  # perl -i edits files in place
        for s in here:
            r = r or code_verdict(s, local)
        for k, a in enumerate(words):
            if (a in ("-c", "-e", "-E", "--eval", "-r") or re.match(r"^-[a-zA-Z]*[eE]$", a)) and k + 1 < len(words):
                r = r or code_verdict(words[k + 1], local)
        script = next((a for a in words[1:] if not a.startswith("-")), None)
        if not r and local.cwd_dev and script and "-c" not in words and "-e" not in words and \
                is_dev(script, local, True):
            r = f"{name} running a script inside the dev repo"
        return r
    r = tool_verdict(words, local, via_xargs)
    if r:
        return r
    if local.cwd_dev and name not in READERS and not name.startswith("git"):
        return f"{name} run inside the dev repo"
    return None


def main():
    raw = ""
    try:
        data = json.load(sys.stdin)
        if not configure(os_config.load(ROOT)[0]):
            sys.exit(0)
        ti = data.get("tool_input", {}) if isinstance(data, dict) else {}
        cmd = ti.get("command", "") if isinstance(ti, dict) else ""
        cmd = cmd if isinstance(cmd, str) else str(cmd or "")
        raw = cmd
        if not cmd:
            sys.exit(0)
        cwd = data.get("cwd") if isinstance(data, dict) else None
        ctx = Ctx(os.path.normpath(cwd) if isinstance(cwd, str) and cwd.startswith("/") else None, dev_roots())
        if ctx.cwd:
            ctx.cwd_dev = _path_is_dev(ctx.cwd, ctx.roots)
        reason = check(cmd, ctx)
    except SystemExit:
        raise
    except Exception:  # a bug must not open the guard: fall back to the word check
        reason = fallback(raw, Ctx(None, dev_roots())) if raw else None
    if reason:
        deny(reason)
    sys.exit(0)


if __name__ == "__main__":
    main()
