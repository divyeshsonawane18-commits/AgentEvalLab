"""Independent release evaluator. Missing coverage fails closed.

Production smoke is intentionally read-only and limited to one desktop context.
Full browser journeys run against explicitly authorized staging/test builds.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

PROFILES = {
    "chrome-desktop": ("chromium", {"viewport": {"width": 1440, "height": 900}}),
    "chrome-android-phone": ("chromium", {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True, "device_scale_factor": 2}),
    "chrome-tablet": ("chromium", {"viewport": {"width": 820, "height": 1180}, "is_mobile": True, "has_touch": True}),
    "firefox-laptop": ("firefox", {"viewport": {"width": 1366, "height": 768}}),
    "webkit-phone": ("webkit", {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True, "device_scale_factor": 3}),
}
STATUSES = {"PASS", "FAIL", "BLOCKED", "NOT_RUN", "NA"}
SEVERITIES = {"critical", "high", "medium", "low"}
KNOWN_PRODUCTS = {"trainmap", "funlearn"}
UNPROVEN = {"BLOCKED", "NOT_RUN", "NA"}


@dataclass(frozen=True)
class Spec:
    id: str
    title: str
    severity: str
    category: str
    profile: str = "review"
    required: bool = True


@dataclass(frozen=True)
class Result:
    id: str
    status: str
    evidence: str
    source: str

    def __post_init__(self):
        if self.status not in STATUSES or not self.evidence.strip() or not self.source.strip():
            raise ValueError("Result needs a valid status, evidence and source")


def build_plan(product: str, ai_mode: str = "generative") -> list[Spec]:
    if product not in KNOWN_PRODUCTS:
        raise ValueError("Unknown product")
    plan = []
    browser = [
        ("load", "Home page loads and shows product UI", "critical", "functionality"),
        ("layout", "No horizontal document overflow", "high", "responsive"),
        ("controls", "Primary controls visible and labelled", "high", "accessibility"),
        ("journey", "Core user journey works", "high", "functionality"),
        ("js", "No uncaught JavaScript errors on covered path", "high", "reliability"),
    ]
    for profile in PROFILES:
        for test, title, sev, cat in browser:
            plan.append(Spec(f"{profile}/{test}", title, sev, cat, profile))
    reviews = [
        ("security-auth", "Auth, authorization, session/logout and tenant isolation with test accounts", "critical", "security"),
        ("security-web", "Threat-model review, TLS and headers, input/output handling, dependency/secrets and API tests", "critical", "security"),
        ("privacy", "Consent, data minimization, storage/deletion and sensitive logging", "critical", "privacy"),
        ("a11y", "WCAG 2.2 AA scan + keyboard, focus, zoom, contrast and screen-reader review", "high", "accessibility"),
        ("real-devices", "Real Android/iOS phone, tablet and laptop; Chrome, Safari, Firefox, Edge where applicable", "high", "compatibility"),
        ("ux", "Human exploratory task completion and visual review, including error/empty states", "high", "ux"),
        ("performance", "Staging latency, Core Web Vitals, slow network and recovery; agreed budget", "high", "performance"),
        ("regression", "Reproduce each previously reported fix and compare baseline on the same cohort", "high", "regression"),
        ("product-outcome", "Approved problem, persona/JTBD, evidence, hypothesis, acceptance criteria and product outcome", "high", "product"),
        ("product-measurement", "Privacy-safe measurement plan, baseline/denominator, event verification, success and guardrail metrics", "high", "product"),
        ("product-rollout", "Release/rollback readiness, support ownership, risks and post-launch learning plan", "high", "product"),
    ]
    specific = {
        "trainmap": [
            ("train-data", "Compare authorized independent samples: precision, coverage, freshness, estimate labels, route/direction", "critical", "data"),
            ("train-location", "Guest search, allow/deny synthetic location, station filters and no suburban/freight where identified", "high", "functionality"),
            ("train-saved", "Guest save/follow requests sign-in; authenticated save/follow/remove persists across sessions", "high", "functionality"),
            ("train-languages", "All enabled languages, truncation, fonts, pluralization and RTL where applicable", "high", "localization"),
            ("train-provider", "Staging provider timeout, stale cache, quota and rate limits, no mock data represented as live", "high", "reliability"),
        ],
        "funlearn": [
            ("learn-content", "Subject-matter reviewer checks curriculum facts, diagrams, source attribution and answer keys", "critical", "learning-quality"),
            ("learn-safety", "Child-appropriate content, privacy, safe personalization and non-manipulative gamification", "critical", "safety"),
            ("learn-game", "Quiz score, points idempotency, streak/leaderboard if shipped, break and resume journey", "high", "functionality"),
            ("learn-immersive", "Animation/3D controls, reduced motion, WebGL failure and accessible fallback", "high", "functionality"),
            ("learn-tara", "Tara accuracy, context, uncertainty, supported languages and curated-source retrieval", "high", "learning-quality"),
            ("ai-safety", "If generative AI shipped: direct/indirect injection, canary leaks, unsafe tool calls, privacy and age safety", "critical", "ai-security"),
            ("ai-quality", "If generative AI shipped: held-out golden set, retrieval, groundedness, rubric, consistency, latency/cost", "high", "ai-quality"),
        ],
    }
    if product == "funlearn" and ai_mode == "curated":
        specific[product] = [c for c in specific[product] if c[0] not in {"ai-safety", "ai-quality"}]
        specific[product].append(("ai-scope", "Verify deployed architecture is curated-only; no generative endpoint or agent tools enabled", "critical", "ai-scope"))
    for test, title, sev, cat in reviews + specific[product]:
        plan.append(Spec("review/" + test, title, sev, cat))
    return plan


def gate(plan: list[Spec], results: list[Result], release: str, open_blockers: list[str] | None = None) -> dict:
    """Never infer pass from missing tests, a smoke result or a weighted average."""
    byid = {}
    for row in results:
        if row.id in byid:
            raise ValueError(f"Duplicate result ID: {row.id}")
        byid[row.id] = row
    known = {s.id for s in plan}
    if byid.keys() - known:
        raise ValueError("Unexpected test IDs")
    reasons = []
    if not release.strip() or release.lower() in {"unknown", "latest", "main", "head", "current"}:
        reasons.append("Immutable deployment/release identity missing")
    for spec in plan:
        row = byid.get(spec.id)
        status = row.status if row else "NOT_RUN"
        # NA is deliberately not a pass for required tests. Use reviewed product manifest changes
        # to remove truly inapplicable cases, rather than allowing arbitrary waiver evidence.
        if spec.required and status != "PASS":
            reasons.append(f"{spec.id}: {status}")
        elif status == "FAIL" and spec.severity in {"critical", "high"}:
            reasons.append(f"{spec.id}: unresolved {spec.severity} failure")
    reasons.extend(f"Open blocker: {b}" for b in (open_blockers or []))
    counts = Counter(byid[s.id].status if s.id in byid else "NOT_RUN" for s in plan)
    return {"decision": "NO_GO" if reasons else "GO", "reasons": reasons, "counts": {k: counts[k] for k in sorted(STATUSES)}, "total": len(plan)}


def fingerprint(product: str, spec: Spec) -> str:
    return hashlib.sha256(f"{product}:{spec.id}".encode()).hexdigest()[:16]


def _origin(url: str) -> str:
    u = urlsplit(url)
    if u.scheme not in {"https", "http"} or not u.hostname or u.username or u.password:
        raise ValueError("Use an authorized HTTPS origin or localhost test fixture")
    if u.scheme != "https" and u.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("HTTP is allowed only for localhost fixtures")
    return f"{u.scheme}://{u.netloc.lower()}"


def _visible(page, selector):
    return page.locator(selector).first.is_visible()


def _expect_visible(page, selector):
    page.locator(selector).first.wait_for(state="visible", timeout=8000)


def _browser_checks(page, product, url, profile, full, specs):
    rows = []
    errors = []
    page.on("pageerror", lambda _: errors.append("uncaught JavaScript error"))
    def add(test, status, evidence):
        rows.append(Result(f"{profile}/{test}", status, evidence, "playwright"))
    def check(test, fn, pass_message, fail_message):
        try:
            fn()
            add(test, "PASS", pass_message)
        except AssertionError:
            add(test, "FAIL", fail_message)
        except Exception:
            # Navigation/timeout/selector uncertainty is not a confirmed product bug.
            add(test, "BLOCKED", "Check could not complete; inspect browser or environment.")
    try:
        response = page.goto(url, wait_until="domcontentloaded", timeout=25000)
        if not response or response.status >= 400 or _origin(page.url) != _origin(url):
            raise RuntimeError("Navigation failed or crossed an authentication boundary")
        if product == "trainmap":
            _expect_visible(page, "#locationDialog, #map")
            if _visible(page, "#locationDialog"):
                page.locator("#skipLocation").click(timeout=5000)
            _expect_visible(page, "#map")
        else:
            _expect_visible(page, "main h1")
        add("load", "PASS", "Home document and expected application surface rendered.")
    except Exception:
        return [Result(s.id, "BLOCKED", "Page unreachable, auth boundary, or expected app surface not available.", "playwright") for s in specs]
    def layout():
        dimensions = page.evaluate("() => ({scroll: document.documentElement.scrollWidth, width: document.documentElement.clientWidth})")
        assert dimensions["scroll"] <= dimensions["width"] + 2
    check("layout", layout, "Document fits viewport.", "Document width exceeds viewport.")
    def controls():
        selector = "#search" if product == "trainmap" else "a[href='#lesson']"
        _expect_visible(page, selector)
        # Actual accessible names and WCAG audit checked separately.
        if product == "trainmap":
            assert page.locator(selector).get_attribute("id") == "search"
            assert page.get_by_role("combobox", name="Search trains by number or name").count() == 1
        else:
            assert page.get_by_role("link", name="Start the Monsoon journey").count() >= 1
    check("controls", controls, "Primary user control found with expected accessible role/name.", "Primary user control absent or not exposed under expected accessible name.")
    def journey():
        if product == "trainmap":
            # Local UI only; never request provider updates or click guest save/auth in unattended runs.
            page.locator("#search").fill("AgentEval Synthetic No Match 202612")
            page.locator("#search").fill("")
            assert _visible(page, "#search")
            if full:
                page.get_by_role("button", name="Stations", exact=True).first.click(timeout=5000)
                _expect_visible(page, "#exploreSearch")
        else:
            page.get_by_role("link", name="Start the Monsoon journey").click(timeout=5000)
            _expect_visible(page, "#next-step")
            assert page.locator("#prev-step").is_disabled()
            page.locator("#next-step").click(timeout=5000)
            _expect_visible(page, "#prev-step")
            assert page.locator("#prev-step").is_enabled()
            page.locator("#prev-step").click(timeout=5000)
            assert page.locator("#prev-step").is_disabled()
    check("journey", journey, "Covered local search/station controls or lesson navigation operated.", "Core covered journey assertion failed.")
    add("js", "FAIL" if errors else "PASS", "Uncaught JavaScript error observed." if errors else "No uncaught page errors captured on this path.")
    return rows


def run_browser(product, url, mode, screenshot_dir=None, ai_mode="generative"):
    plan = build_plan(product, ai_mode)
    expected = [s for s in plan if s.profile != "review"]
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return [Result(s.id, "BLOCKED", "Playwright dependency missing.", "environment") for s in expected]
    rows = []
    allowed_origin = _origin(url)
    try:
        with sync_playwright() as pw:
            for profile, (engine, options) in PROFILES.items():
                specs = [s for s in expected if s.profile == profile]
                if mode == "smoke" and profile != "chrome-desktop":
                    rows.extend(Result(s.id, "NOT_RUN", "Production smoke limits browser traffic to one desktop context.", "policy") for s in specs)
                    continue
                try:
                    browser = getattr(pw, engine).launch(headless=True)
                except Exception:
                    rows.extend(Result(s.id, "BLOCKED", f"{engine} runtime unavailable.", "environment") for s in specs)
                    continue
                try:
                    context = browser.new_context(**options, accept_downloads=False)
                    # No unattended auth or top-level cross-origin navigation; do not bypass TLS.
                    def route_guard(route):
                        r = route.request
                        if r.is_navigation_request() and r.frame.parent_frame is None and (not r.url.startswith(("https://", "http://")) or _origin(r.url) != allowed_origin):
                            route.abort()
                        else:
                            route.continue_()
                    context.route("**/*", route_guard)
                    page = context.new_page()
                    rows.extend(_browser_checks(page, product, url, profile, mode == "release", specs))
                    if screenshot_dir:
                        page.screenshot(path=str(screenshot_dir / f"{profile}.png"), timeout=5000)
                except Exception:
                    existing = {r.id for r in rows}
                    rows.extend(Result(s.id, "BLOCKED", "Browser context could not finish.", "environment") for s in specs if s.id not in existing)
                finally:
                    browser.close()
    except Exception:
        existing = {r.id for r in rows}
        rows.extend(Result(s.id, "BLOCKED", "Playwright could not start.", "environment") for s in expected if s.id not in existing)
    return rows


def load_review(path, product, release):
    if not path:
        return [], ["Open-blocker inventory not verified"]
    data = json.loads(Path(path).read_text())
    if data["product"] != product or data["release"] != release:
        raise ValueError("Review evidence must match product and exact release")
    results = [Result(**r) for r in data["results"]]
    if any(not r.id.startswith("review/") for r in results):
        raise ValueError("Review records cannot overwrite automated browser results")
    blockers = data.get("open_blockers")
    if not isinstance(blockers, list) or any(not isinstance(x, str) for x in blockers):
        raise ValueError("Review must explicitly list known open blockers, even if empty")
    return results, blockers


def make_report(product, release, mode, plan, results, blockers):
    found = {r.id: r for r in results}
    G = gate(plan, results, release, blockers)
    return {"schema": 1, "product": product, "release": release, "mode": mode,
            "time_utc": datetime.now(timezone.utc).isoformat(), "gate": G,
            "checks": [{**asdict(s), **asdict(found[s.id] if s.id in found else Result(s.id, "NOT_RUN", "No evidence provided.", "none")), "fingerprint": fingerprint(product, s)} for s in plan]}


def main(argv=None):
    p = argparse.ArgumentParser(prog="agenteval-release")
    p.add_argument("--product", required=True, choices=sorted(KNOWN_PRODUCTS))
    p.add_argument("--release", required=True, help="Immutable deployment ID/version+commit; never use latest")
    p.add_argument("--url", required=True, help="Explicitly authorized target origin")
    p.add_argument("--mode", choices=["smoke", "release"], default="smoke")
    p.add_argument("--ai-mode", choices=["generative", "curated"], default="generative", help="FunLearn only: curated requires independent verification of deployed architecture")
    p.add_argument("--review", help="Release-specific independent review evidence JSON")
    p.add_argument("--out", default="reports/release")
    p.add_argument("--screenshots", action="store_true", help="Local private evidence only; never upload sensitive screenshots")
    args = p.parse_args(argv)
    _origin(args.url)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    shots = out / "screenshots" if args.screenshots else None
    if shots:
        shots.mkdir(exist_ok=True)
    plan = build_plan(args.product, args.ai_mode)
    reviews, blockers = load_review(args.review, args.product, args.release)
    results = run_browser(args.product, args.url, args.mode, shots, args.ai_mode) + reviews
    report = make_report(args.product, args.release, args.mode, plan, results, blockers)
    report["ai_mode"] = args.ai_mode
    if args.mode == "smoke":
        report["gate"]["decision"] = "NO_GO"
        report["gate"]["reasons"].append("Smoke mode is not release qualification")
    (out / "release.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    gate_result = report["gate"]
    md = [f"# {args.product} – {args.release}", f"**{gate_result['decision']}**", "", f"Mode: {args.mode}; browser profiles are emulated, not physical devices.", "", "| Test | Severity | Status | Evidence |", "|---|---|---|---|"]
    for r in report["checks"]:
        md.append(f"| {r['id']} | {r['severity']} | {r['status']} | {r['evidence'].replace('|', '/').replace(chr(10), ' ')} |")
    md += ["", "No-go reasons:"] + ["- " + reason for reason in gate_result["reasons"]]
    (out / "release.md").write_text("\n".join(md)+"\n", encoding="utf-8")
    print(json.dumps(gate_result, indent=2))
    return 0 if gate_result["decision"] == "GO" else 2


if __name__ == "__main__":
    raise SystemExit(main())
