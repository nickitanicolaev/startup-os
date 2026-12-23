"""Tests for .claude/hooks/jev_router.py (Jev model/effort router for Agent launches).

Run: python3 -m unittest discover -s .claude/state/scripts/tests -v
No real network: a local mock Jev server and a fake CONNECT-refusing proxy stand in.
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import unittest.mock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import os_fixture as F

HOOK = Path(__file__).resolve().parents[4] / ".claude/hooks/jev_router.py"
REAL_CONFIG = Path(__file__).resolve().parents[4] / ".claude/state/jev-router/config.json"


def load_module():
    spec = importlib.util.spec_from_file_location("jev_router", HOOK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


R = load_module()
CFG = json.loads(REAL_CONFIG.read_text())


def answers(d=1.0, dc=0.9, care=1.0, cc=0.9, info=0.9, legal=0.0, fin=0.0, inv=0.0):
    return {"enough_info": info, "difficulty": (d, dc), "care": (care, cc),
            "binding_legal": legal, "financial_figures": fin, "investor_claims": inv}


def ctx(default="opus", effort="medium", kind="specialist", rl=True, nested=False, fable_used=0, explicit_effort=None,
        agent="brand-specialist", stakes="low"):
    return {"agent_type": agent, "agent_kind": kind, "default_model": default, "default_effort": effort,
            "has_rl": rl, "nested": nested, "fable_used": fable_used, "explicit_effort": explicit_effort,
            "declared_stakes": stakes if rl else None}


def cfg_with(**fable):
    c = json.loads(json.dumps(CFG))
    c["fable"].update(fable)
    return c


class TestDecide(unittest.TestCase):
    def test_easy_unprotected_goes_sonnet(self):
        self.assertEqual(R.decide(answers(d=1.0, care=1.0), ctx(), CFG)[0], "sonnet")

    def test_no_routing_line_never_sonnet(self):
        # No ROUTING line means no declared stakes, so the launch keeps its default.
        self.assertIsNone(R.decide(answers(d=0.3), ctx(rl=False), CFG)[0])
        self.assertEqual(R.decide(answers(d=0.3), ctx(rl=False, default="sonnet", kind="builtin",
                                                     agent="general-purpose"), CFG)[0], None)

    def test_each_protection_blocks_sonnet_and_floors_effort(self):
        for kw in ({"legal": 0.3}, {"fin": 0.3}, {"inv": 0.3}):
            m, e, why = R.decide(answers(d=0.5, care=0.2, **kw), ctx(), CFG)
            self.assertIsNone(m, kw)  # stays opus (default)
            self.assertEqual(e, "high", kw)
            self.assertIn("protected", why)

    def test_missing_protection_answer_counts_as_protected(self):
        a = answers(d=0.5)
        a["binding_legal"] = None
        self.assertIsNone(R.decide(a, ctx(), CFG)[0])

    def test_difficulty_confidence_no_longer_gates_model(self):
        # TypeSafe guide: confidence is rarely the gate; the Score position decides.
        self.assertEqual(R.decide(answers(d=0.5, dc=0.2), ctx(), CFG)[0], "sonnet")
        a = answers(d=0.5)
        a["difficulty"] = None
        m, _, why = R.decide(a, ctx(), CFG)
        self.assertIsNone(m)
        self.assertIn("no-difficulty", why)

    def test_thin_input_changes_nothing(self):
        self.assertEqual(R.decide(answers(info=0.3), ctx(), CFG), (None, None, "thin_input"))

    def test_declared_medium_or_high_or_missing_blocks_sonnet(self):
        for st in ("medium", "high", None):
            self.assertIsNone(R.decide(answers(d=1.0), ctx(stakes=st), CFG)[0], st)

    def test_declared_high_floors_effort_like_protected(self):
        m, e, why = R.decide(answers(d=1.0, care=0.2), ctx(stakes="high"), CFG)
        self.assertEqual((m, e), (None, "high"))
        self.assertNotIn("protected", why)

    def test_protection_vetoes_declared_low(self):
        for kw in ({"legal": 0.6}, {"fin": 0.6}, {"inv": 0.6}):
            self.assertIsNone(R.decide(answers(d=0.3, **kw), ctx(stakes="low"), CFG)[0], kw)

    def test_fable_requires_enabled_cap_rl_and_not_nested(self):
        top = answers(d=3.8, dc=0.9, care=3.0, info=0.9)
        self.assertIsNone(R.decide(top, ctx(), cfg_with(enabled=False))[0])  # disabled -> opus default
        on = cfg_with(enabled=True)
        m, e, _ = R.decide(top, ctx(), on)
        self.assertEqual((m, e), ("fable", "xhigh"))
        self.assertIsNone(R.decide(top, ctx(fable_used=2), on)[0])
        self.assertIsNone(R.decide(top, ctx(rl=False), on)[0])
        self.assertIsNone(R.decide(top, ctx(nested=True), on)[0])
        self.assertNotEqual(R.decide(top, ctx(agent="Explore", default="haiku", kind="builtin"), on)[0], "fable")

    def test_fable_effort_clamped_high_to_xhigh(self):
        on = cfg_with(enabled=True)
        self.assertEqual(R.decide(answers(d=3.8, care=0.1), ctx(), on)[1], "high")

    def test_no_upgrade_above_builtin_default(self):
        m, _, why = R.decide(answers(d=2.5), ctx(default="haiku", kind="builtin", agent="Explore"), CFG)
        self.assertIsNone(m)
        self.assertIn("no-upgrade", why)

    def test_protected_on_haiku_default_goes_opus(self):
        m, _, _ = R.decide(answers(d=2.5, fin=0.9), ctx(default="haiku", kind="builtin", agent="Explore"), CFG)
        self.assertEqual(m, "opus")

    def test_general_purpose_inherit_downgrades(self):
        self.assertEqual(R.decide(answers(d=0.5), ctx(default="opus", kind="builtin", agent="general-purpose"), CFG)[0], "sonnet")
        self.assertIsNone(R.decide(answers(d=2.5), ctx(default="sonnet", kind="builtin", agent="general-purpose"), CFG)[0])

    def test_effort_bands_ceiling_and_max_gate(self):
        eff = lambda care, cc=0.9, d=2.0, kind="specialist": R.decide(answers(d=d, care=care, cc=cc), ctx(effort=None, kind=kind), cfg_with(enabled=False))[1]
        self.assertEqual(eff(0.2), "low")
        self.assertEqual(eff(1.2), "medium")
        self.assertEqual(eff(2.2), "high")
        self.assertEqual(eff(3.0), "xhigh")
        self.assertEqual(eff(3.9, d=2.0), "xhigh")      # max needs difficulty >= 3.5
        self.assertEqual(eff(3.9, d=3.6), "max")
        self.assertEqual(eff(3.0, kind="builtin"), "high")  # built-in ceiling
        self.assertIsNone(eff(3.0, cc=0.3))               # low care confidence -> no change

    def test_protected_never_on_sonnet_default_any_path(self):
        sonnet_parent = ctx(default="sonnet", effort=None, kind="builtin", agent="general-purpose")
        self.assertEqual(R.decide(answers(info=0.3, legal=0.9), sonnet_parent, CFG)[0], "opus")      # thin input
        self.assertEqual(R.decide(answers(d=0.5, dc=0.3, fin=0.9), sonnet_parent, CFG)[0], "opus")   # low difficulty conf
        a = answers(d=0.5); a["difficulty"] = None
        a["investor_claims"] = 0.8
        self.assertEqual(R.decide(a, sonnet_parent, CFG)[0], "opus")                                 # bad schema

    def test_guarded_effort_never_lowers_inherited_default(self):
        c = ctx(default="opus", effort="xhigh", kind="builtin", agent="general-purpose")
        self.assertIsNone(R.decide(answers(d=2.0, care=0.2, legal=0.9), c, CFG)[1])   # stays at inherited xhigh
        self.assertIsNone(R.decide(answers(d=2.0, care=0.2, cc=0.2, legal=0.9), ctx(default="opus", effort=None, kind="builtin", agent="general-purpose"), CFG)[1])

    def test_max_effort_gates(self):
        off = cfg_with(enabled=False)
        self.assertEqual(R.decide(answers(d=3.6, dc=0.9, care=3.9), ctx(effort=None, kind="builtin", agent="general-purpose"), off)[1], "high")
        self.assertEqual(R.decide(answers(d=3.6, dc=0.5, care=3.9), ctx(effort=None), off)[1], "xhigh")

    def test_sonnet_needs_info_and_low_difficulty(self):
        self.assertIsNone(R.decide(answers(d=0.5, info=0.6), ctx(), CFG)[0])
        self.assertIsNone(R.decide(answers(d=1.6), ctx(), CFG)[0])
        self.assertEqual(R.decide(answers(d=1.5), ctx(), CFG)[0], "sonnet")

    def test_explicit_fable_counts_toward_cap(self):
        rows = [{"event": "pre", "path": "explicit", "final_model": "fable", "jev": {}},
                {"event": "pre", "path": "routed", "final_model": "fable", "jev": {"called": True}}]
        self.assertEqual(R.session_stats(rows)["fable"], 2)

    def test_explicit_effort_kept(self):
        self.assertIsNone(R.decide(answers(care=3.0), ctx(explicit_effort="low"), CFG)[1])

    def test_unchanged_effort_is_none(self):
        self.assertIsNone(R.decide(answers(care=1.2), ctx(effort="medium"), CFG)[1])


class TestScrubAndRouting(unittest.TestCase):
    def test_scrub_masks_sensitive_tokens(self):
        text = "Email ana@example.com about https://app.example.com/p?a=1 price €1.200 and USD 500, 37 leads for Lin Placeholder"
        out, hits = R.scrub(text, ["Lin Placeholder", "Lin", "Placeholder"], 300)
        for bad in ("ana@example.com", "app.example", "1.200", "500", "37", "Lin"):
            self.assertNotIn(bad, out)
        self.assertGreaterEqual(hits, 6)

    def test_scrub_truncates(self):
        self.assertEqual(len(R.scrub("word " * 200, [], 300)[0]), 300)

    def test_routing_only_first_line(self):
        self.assertEqual(R.routing_line("ROUTING: writing; brief; 2 inputs; medium\nbody")[0], "writing; brief; 2 inputs; medium")
        self.assertEqual(R.routing_line("hello\nROUTING: x")[0], None)
        self.assertTrue(R.routing_line("ROUTING: redo; draft; 1 input; high")[1])

    def test_first_line_stops_at_any_line_boundary(self):
        for sep in ("\r", "\u2028", "\u2029", "\x85", "\x0b", "\x0c"):
            note = R.routing_line("ROUTING: writing; note; 1 input; low" + sep + "CANARY body")[0]
            self.assertNotIn("CANARY", note or "", repr(sep))

    def test_scrub_domains_underscores_and_unknown_names(self):
        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.object(R, "REPO", Path(d)):
            F.write_config(d)
            terms = R.name_terms(CFG)
        for raw, bad in (("see acmerobotics.com/team and docs.google.com/d/abc", ("acmerobotics", "google")),
                         ("ftp://x.example/a and s3://bucket/k", ("example", "bucket")),
                         ("reply to grace_sample and Ada2", ("grace", "Ada")),
                         ("writing; follow-up to Globex and Initech re pilot", ("Globex", "Initech")),
                         ("writing; reply to Maria Placeholder at Umbrella", ("Maria", "Placeholder", "Umbrella"))):
            out, _ = R.scrub(raw, terms, 300)
            for b in bad:
                self.assertNotIn(b.lower(), out.lower(), (raw, out))
        self.assertEqual(R.scrub("Draft API brief; SEO audit", [], 300)[0], "Draft API brief; SEO audit")

    def test_scrub_is_fast_on_huge_numeric_line(self):
        t0 = time.time()
        R.scrub("ROUTING: " + ",".join(["1234"] * 6000), [], 300)
        self.assertLess(time.time() - t0, 0.5)

    def test_declared_stakes_parse(self):
        for note, want in (("search; file list; 1 input; low", "low"),
                           ("search; list of file paths; 1 input; low stakes", "low"),
                           ("writing; brief; 2 inputs; Medium", "medium"),
                           ("writing; brief; 2 inputs; med", "medium"),
                           ("analysis; memo; 3 inputs; HIGH stakes", "high"),
                           ("redo; writing; brief; 2 inputs; low", "low"),
                           ("writing; brief; 2 inputs; medium-high", None),
                           ("writing; brief; 2 inputs; internal", None),
                           ("a; b; c; not low", None), ("a; b; c; non-low", None),
                           ("a; b; c; low? unsure", None), ("a; b; c; anything but low", None),
                           ("a; b; c; low-ish", None), ("a; b; c; stakes: high", "high"),
                           ("writing; brief; low", None),
                           ("", None), (None, None)):
            self.assertEqual(R.declared_stakes(note), want, note)

    def test_routing_fields_drop_redo(self):
        self.assertEqual(len(R.routing_fields("redo; a; b; c; low")), 4)
        self.assertEqual(R.routing_fields(None), [])

    def test_questions_trimmed_and_versioned(self):
        self.assertEqual(set(R.QUESTIONS), {"enough_info", "difficulty", "care",
                                            "binding_legal", "financial_figures", "investor_claims"})
        self.assertRegex(R.QUESTIONS_VERSION, r"^[0-9a-f]{8}$")
        self.assertEqual(R.config_hash(CFG), R.config_hash(json.loads(json.dumps(CFG))))
        self.assertNotEqual(R.config_hash(CFG), R.config_hash(cfg_with(max_per_session=9)))

    def test_parse_probs_keeps_valid_score_levels_only(self):
        resp = {"answers": {"difficulty": {"type": "score", "score": 0.4, "confidence": 0.7,
                                           "probabilities": {"0": 0.69, "1": 0.28, "2": 0.03, "3": 0, "4": 0}},
                            "care": {"type": "score", "score": 1, "confidence": 0.5, "probabilities": {"0": 2.0}},
                            "enough_info": {"type": "noul", "noul": 0.8, "probabilities": {"0": 0.2}}}}
        self.assertEqual(R.parse_probs(resp), {"difficulty": [0.69, 0.28, 0.03, 0.0, 0.0]})

    def test_alias_of(self):
        self.assertEqual(R.alias_of("claude-sonnet-5-5"), "sonnet")
        self.assertEqual(R.alias_of("claude-fable-5-2"), "fable")
        self.assertIsNone(R.alias_of("other-model-4"))


# ---------------------------------------------------------------- subprocess + mock Jev

class MockJev(BaseHTTPRequestHandler):
    scenario = {"status": 200, "body": None, "delay": 0}
    received = []

    def log_message(self, *a):
        pass

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        MockJev.received.append({"headers": dict(self.headers), "body": self.rfile.read(n).decode(), "path": self.path})
        time.sleep(MockJev.scenario.get("delay", 0))
        body = MockJev.scenario.get("body") or {}
        raw = body if isinstance(body, str) else json.dumps(body)
        self.send_response(MockJev.scenario["status"])
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(raw.encode())


class RefuseConnect(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_CONNECT(self):
        self.send_response(403)
        self.end_headers()


def jev_body(d=0.5, dc=0.9, care=0.5, cc=0.9, legal=0.01):
    return {"model": "jev-1.14.0", "usage": {"input_tokens": 1000, "output_tokens": 50}, "answers": {
        "enough_info": {"type": "noul", "noul": 0.9},
        "difficulty": {"type": "score", "score": d, "confidence": dc,
                       "probabilities": {"0": 0.6, "1": 0.3, "2": 0.1, "3": 0.0, "4": 0.0}},
        "care": {"type": "score", "score": care, "confidence": cc},
        "binding_legal": {"type": "noul", "noul": legal},
        "financial_figures": {"type": "noul", "noul": 0.01},
        "investor_claims": {"type": "noul", "noul": 0.01}}}


class HookHarness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), MockJev)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.proxy = ThreadingHTTPServer(("127.0.0.1", 0), RefuseConnect)
        threading.Thread(target=cls.proxy.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.proxy.shutdown()

    def setUp(self):
        MockJev.received = []
        MockJev.scenario = {"status": 200, "body": jev_body(), "delay": 0}
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / ".claude/agents").mkdir(parents=True)
        (self.tmp / ".claude/agents/brand-specialist.md").write_text("---\nname: brand-specialist\nmodel: opus\neffort: medium\n---\nbody\n")
        (self.tmp / "wiki/entities/people").mkdir(parents=True)
        (self.tmp / "wiki/entities/people/lin-placeholder.md").write_text('---\ntitle: Linus "Lin" Placeholder\n---\n')
        F.write_config(self.tmp, router={"enabled": True})
        cfg = json.loads(json.dumps(CFG))
        cfg["jev"]["url"] = f"http://127.0.0.1:{self.srv.server_address[1]}/v1/systemone"
        cfg["jev"]["total_deadline_s"] = 1.0
        cfg["jev"]["socket_timeout_s"] = 0.8
        self.cfg = cfg
        self.write_cfg()

    def write_cfg(self):
        (self.tmp / "config.json").write_text(json.dumps(self.cfg))

    def env(self, **extra):
        e = {k: v for k, v in os.environ.items() if k.lower() not in ("https_proxy", "http_proxy", "all_proxy", "no_proxy")}
        e.update(JEV_ROUTER_REPO=str(self.tmp), JEV_ROUTER_CONFIG=str(self.tmp / "config.json"))
        e.pop("JEV_ROUTER_DISABLE", None)
        e.update(extra)
        return e

    def run_hook(self, tool_input, event="PreToolUse", sid="s1", tuid="t1", env=None, extra=None):
        payload = {"session_id": sid, "tool_use_id": tuid, "hook_event_name": event, "tool_name": "Agent",
                   "tool_input": tool_input, "permission_mode": "default"}
        payload.update(extra or {})
        p = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload), capture_output=True,
                           text=True, env=env or self.env(), timeout=20)
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout

    def rows(self, sid="s1"):
        out = []
        for f in (self.tmp / ".claude/state/jev-router/log").glob(f"*_{sid}.jsonl"):
            out += [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
        return out

    def ti(self, prompt="ROUTING: writing; short note; 1 input; low stakes\nCANARY-BODY-7731 secret body", agent="brand-specialist"):
        return {"subagent_type": agent, "description": "Draft note for Lin", "prompt": prompt}


class TestHookTransport(HookHarness):
    def test_routes_and_preserves_input(self):
        ti = self.ti()
        out = json.loads(self.run_hook(ti))
        hso = out["hookSpecificOutput"]
        self.assertEqual(hso["permissionDecision"], "allow")
        self.assertEqual(hso["updatedInput"]["model"], "sonnet")
        for k, v in ti.items():
            self.assertEqual(hso["updatedInput"][k], v)

    def test_privacy_payload_and_log(self):
        self.run_hook(self.ti())
        req = MockJev.received[0]
        body = json.loads(req["body"])
        self.assertEqual(set(body), {"model", "state", "questions"})
        self.assertEqual(set(body["state"]), {"agent_type", "task_description", "routing_note"})
        self.assertNotIn("CANARY", req["body"])
        self.assertNotIn("Lin", req["body"])
        log_text = "".join(json.dumps(r) for r in self.rows())
        for bad in ("CANARY", "Lin", "Draft note", "short note"):
            self.assertNotIn(bad, log_text)
        self.assertEqual(req["path"], "/v1/systemone")
        ua = req["headers"].get("User-Agent", "").lower()
        self.assertIn("jev-router", ua)
        for term in CFG["privacy"]["extra_scrub_terms"]:
            self.assertNotIn(term.lower(), ua)
        self.assertTrue(req["headers"].get("Authorization", "").startswith("Bearer "))

    def test_explicit_model_is_untouched(self):
        ti = self.ti()
        ti["model"] = "opus"
        self.assertEqual(self.run_hook(ti), "")
        self.assertEqual(MockJev.received, [])
        self.assertEqual(self.rows()[-1]["path"], "explicit")

    def test_kill_switch_and_shadow_and_plan(self):
        self.assertEqual(self.run_hook(self.ti(), env=self.env(JEV_ROUTER_DISABLE="1")), "")
        self.assertEqual(self.run_hook(self.ti(), extra={"permission_mode": "plan"}), "")
        self.cfg["mode"] = "shadow"
        self.write_cfg()
        self.assertEqual(self.run_hook(self.ti()), "")
        paths = [r["path"] for r in self.rows()]
        self.assertEqual(paths, ["disabled", "plan_skip", "shadow"])
        self.assertEqual(len(MockJev.received), 1)

    def test_off_by_default_reads_no_other_file(self):
        for router in ({}, {"enabled": False}):
            F.write_config(self.tmp, router=router)
            (self.tmp / "config.json").write_text("not json")
            self.assertEqual(self.run_hook(self.ti()), "")
            self.assertEqual((MockJev.received, self.rows()), ([], []))
            self.assertFalse((self.tmp / ".claude/state/jev-router").exists())

    def test_unknown_agent_observed_only(self):
        self.assertEqual(self.run_hook(self.ti(agent="my-plugin:thing")), "")
        self.assertEqual(MockJev.received, [])
        self.assertEqual(self.rows()[-1]["agent_type"], "unknown")

    def test_http_errors_fail_open_and_classify(self):
        for status, body, cls in ((401, "{}", "auth_rejected"), (403, "error code: 1010", "cloudflare_block"),
                                  (429, "{}", "rate_limited"), (503, "{}", "upstream_5xx"), (200, "not json", "bad_json")):
            MockJev.scenario = {"status": status, "body": body, "delay": 0}
            out = self.run_hook(self.ti(), sid=f"e{status}")
            self.assertNotIn("updatedInput", out)
            self.assertEqual(self.rows(f"e{status}")[-1]["jev"]["error"], cls)

    def test_first_hard_failure_toasts_then_breaker(self):
        MockJev.scenario = {"status": 401, "body": "{}", "delay": 0}
        self.assertIn("systemMessage", self.run_hook(self.ti(), tuid="a"))
        self.assertEqual(self.run_hook(self.ti(), tuid="b"), "")  # second hard: no repeat toast
        self.run_hook(self.ti(), tuid="c")
        self.assertEqual(len(MockJev.received), 2)
        self.assertEqual(self.rows()[-1]["path"], "breaker_open")

    def test_timeout_fails_open_fast(self):
        MockJev.scenario = {"status": 200, "body": jev_body(), "delay": 3}
        t0 = time.time()
        self.assertEqual(self.run_hook(self.ti()), "")
        self.assertLess(time.time() - t0, 2.5)
        self.assertEqual(self.rows()[-1]["jev"]["error"], "timeout")

    def test_proxy_refusal_classified(self):
        self.cfg["jev"]["url"] = "https://api.typesafe.ai/v1/systemone"
        self.write_cfg()
        env = self.env(HTTPS_PROXY=f"http://127.0.0.1:{self.proxy.server_address[1]}")
        self.run_hook(self.ti(), env=env)
        self.assertEqual(self.rows()[-1]["jev"]["error"], "proxy_denied")

    def test_parallel_fable_cap_holds(self):
        self.cfg["fable"]["enabled"] = True
        self.write_cfg()
        MockJev.scenario = {"status": 200, "body": jev_body(d=3.9, dc=0.95, care=3.0), "delay": 0}
        payload = lambda i: json.dumps({"session_id": "par", "tool_use_id": f"p{i}", "hook_event_name": "PreToolUse",
                                        "tool_name": "Agent", "tool_input": self.ti(), "permission_mode": "default"})
        procs = [subprocess.Popen([sys.executable, str(HOOK)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  text=True, env=self.env()) for _ in range(4)]
        outs = [p.communicate(payload(i), timeout=20)[0] for i, p in enumerate(procs)]
        fable = sum(1 for o in outs if o and json.loads(o)["hookSpecificOutput"]["updatedInput"].get("model") == "fable")
        self.assertEqual(fable, 2)

    def test_fable_cap_holds_with_logging_disabled(self):
        self.cfg["fable"]["enabled"] = True
        self.cfg["log"]["enabled"] = False
        self.write_cfg()
        MockJev.scenario = {"status": 200, "body": jev_body(d=3.9, dc=0.95, care=3.0), "delay": 0}
        picks = [json.loads(self.run_hook(self.ti(), tuid=f"f{i}") or "{}").get("hookSpecificOutput", {}).get("updatedInput", {}).get("model") for i in range(3)]
        self.assertEqual(picks.count("fable"), 2)

    def test_post_logs_resolved_model_and_redo_hint(self):
        self.run_hook(self.ti(), tuid="x1")
        out = self.run_hook(self.ti(), event="PostToolUse", tuid="x1",
                            extra={"resolvedModel": "claude-sonnet-5-5",
                                   "tool_response": {"content": "SECRET RESULT TEXT", "totalTokens": 1234}})
        self.assertIn("redo", out)
        post = [r for r in self.rows() if r["event"] == "post"][-1]
        self.assertEqual(post["resolved_model"], "claude-sonnet-5-5")
        self.assertEqual(post["total_tokens"], 1234)
        self.assertEqual(post["result_words"], 3)
        self.assertNotIn("SECRET", json.dumps(self.rows()))

    def test_post_counts_words_from_text_blocks_only(self):
        self.run_hook(self.ti(), tuid="w1")
        self.run_hook(self.ti(), event="PostToolUse", tuid="w1",
                      extra={"tool_response": {"content": [{"type": "text", "text": "one two three four"},
                                                           {"type": "image", "text": "ignored words here"}]}})
        post = [r for r in self.rows() if r["event"] == "post"][-1]
        self.assertEqual(post["result_words"], 4)
        self.assertNotIn("four", json.dumps(self.rows()))

    def test_post_ignores_nested_strings(self):
        self.run_hook(self.ti(), tuid="n1")
        self.run_hook(self.ti(), event="PostToolUse", tuid="n1",
                      extra={"tool_response": {"extra": {"meta": {"model": "claude: NESTED-SECRET", "tool_uses": "NESTED-2"}}},
                             "resolvedModel": "claude: SECRET"})
        self.assertNotIn("SECRET", json.dumps(self.rows()))
        self.assertNotIn("NESTED", json.dumps(self.rows()))

    def test_non_ascii_survives_cp1252_stdio(self):
        prompt = "ROUTING: writing; note; 1 input; low\nRéécris le texte — garde le ton « chaud » → ok"
        ti = {"subagent_type": "brand-specialist", "description": "Réécris — le ton", "prompt": prompt}
        payload = {"session_id": "enc", "tool_use_id": "e1", "hook_event_name": "PreToolUse", "tool_name": "Agent",
                   "tool_input": ti, "permission_mode": "default"}
        p = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                           capture_output=True, env=self.env(PYTHONIOENCODING="cp1252", PYTHONUTF8="0"), timeout=20)
        out = json.loads(p.stdout.decode("utf-8"))
        self.assertEqual(out["hookSpecificOutput"]["updatedInput"]["prompt"], prompt)
        self.assertEqual(out["hookSpecificOutput"]["updatedInput"]["description"], ti["description"])

    def test_row_carries_audit_fields_and_six_questions(self):
        self.run_hook(self.ti())
        body = json.loads(MockJev.received[0]["body"])
        self.assertEqual(len(body["questions"]), 6)
        self.assertNotIn("stakes", body["questions"])
        r = self.rows()[-1]
        self.assertEqual(r["v"], 2)
        self.assertEqual((r["declared_stakes"], r["routing_fields"]), ("low", 4))
        self.assertEqual(r["questions_version"], R.QUESTIONS_VERSION)
        self.assertRegex(r["cfg_hash"], r"^[0-9a-f]{8}$")
        self.assertEqual(r["level_probs"]["difficulty"], [0.6, 0.3, 0.1, 0.0, 0.0])

    def test_declared_high_stays_opus(self):
        out = self.run_hook(self.ti(prompt="ROUTING: writing; short note; 1 input; high\nbody"))
        upd = json.loads(out)["hookSpecificOutput"]["updatedInput"] if out else {}
        self.assertNotEqual(upd.get("model"), "sonnet")
        self.assertEqual(self.rows()[-1]["final_model"], "opus")

    def test_redo_links_to_prior_routed_launch(self):
        self.run_hook(self.ti(), tuid="r1")
        redo = self.ti(prompt="ROUTING: redo; writing; short note; 1 input; low\nbody")
        redo["model"] = "opus"
        self.assertEqual(self.run_hook(redo, tuid="r2"), "")
        r = self.rows()[-1]
        self.assertEqual((r["path"], r["redo_of"]), ("explicit", "r1"))

    def test_explore_pinned_to_sonnet_without_jev(self):
        ti = {"subagent_type": "Explore", "description": "Find files", "prompt": "find the config files"}
        hso = json.loads(self.run_hook(ti))["hookSpecificOutput"]
        self.assertEqual(hso["updatedInput"]["model"], "sonnet")
        self.assertEqual(hso["updatedInput"]["prompt"], ti["prompt"])
        self.assertEqual(MockJev.received, [])
        self.assertEqual((self.rows()[-1]["path"], self.rows()[-1]["final_model"]), ("pinned", "sonnet"))
        explicit = dict(ti, model="haiku")
        self.assertEqual(self.run_hook(explicit, tuid="t2"), "")
        self.assertEqual(self.run_hook(ti, tuid="t3", extra={"permission_mode": "plan"}), "")
        self.assertEqual([r["path"] for r in self.rows()][-2:], ["explicit", "plan_skip"])

    def test_malformed_and_other_tools_are_silent(self):
        for stdin in ("not json", json.dumps({"tool_name": "Bash", "hook_event_name": "PreToolUse"})):
            p = subprocess.run([sys.executable, str(HOOK)], input=stdin, capture_output=True, text=True, env=self.env())
            self.assertEqual((p.returncode, p.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main()
