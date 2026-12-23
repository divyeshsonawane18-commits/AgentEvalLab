# AgentEval release operations (v0.2)

AgentEvalLab is an independent QA agent, not a publisher. A deployed product can
already be live and still receive a NO_GO. Production rollout is not actually
blocked unless the product's own release pipeline requires this check.

## Run the evaluator

```bash
pip install -e '.[web]' pytest
python -m playwright install --with-deps chromium firefox webkit
pytest -q
agenteval-release --product trainmap --release deployment-id-or-commit \
  --url https://trainmapindia.com --mode smoke --out reports/trainmap
agenteval-release --product funlearn --release immutable-staging-release \
  --url "$FUNLEARN_QA_URL" --mode release --ai-mode curated \
  --review private-review.json --out reports/funlearn
agenteval-triage reports/funlearn/release.json --previous previous/release.json
```

Production smoke performs one read-only desktop journey. It never signs off.
Full release mode is for an authorized staging/test environment. A build
identity must be verified *outside* the CLI (deployment API or trusted build
manifest), and passed verbatim. Reports contain stable check fingerprints,
explicit evidence, counts and a nonzero exit status for NO_GO. A new build
invalidates old evidence; never reuse a review record from another release.

Browser checks cover Chromium desktop/Android-like phone/tablet viewports,
Firefox laptop and WebKit phone emulation. They are not physical-device tests,
nor branded Safari/Edge/Chrome certification. Actual device testing and UX,
privacy, WCAG and security review remain required independent checks. The
browser runner intentionally prevents external top-level navigation and
doesn't automate authentication or paid/provider-dependent operations.
Screenshots are opt-in local evidence and must not be uploaded publicly.

Review JSON structure (use a private evidence store; the sample is illustrative):

```json
{
  "product": "trainmap",
  "release": "immutable-staging-release",
  "open_blockers": [],
  "results": [
    {"id":"review/security-auth","status":"BLOCKED",
     "source":"QA reviewer / dated test run",
     "evidence":"Test accounts unavailable; no authorization check executed."}
  ]
}
```

Every required check needs genuine evidence. Missing, blocked, skipped, or
NA required checks prevent GO. Curated FunLearn mode substitutes independent
architecture verification for generative AI-specific gates; default is
generative (fail closed). A decision is test-scope specific, not a guarantee
of security/accessibility compliance. The review JSON is trusted operator
input; it is not cryptographically signed.

## Continuous operating loop

1. Read successful deployment identity (not just latest saved version).
2. Compare with the last evaluated release; no changes means no duplicate QA.
3. Run baseline smoke on public sites; full matrix + test accounts on
   authorized staging. Capture requirement ID, exact release, run time,
   browser/device, synthetic test data, expected/actual, and evidence.
4. Reproduce failures before filing. Triage CLI derives stable issue
   fingerprints and actions. The connected QA agent searches for the same
   fingerprint before opening/updating the owning product repo. Use an issue
   comment to ask the responsible developer; no claim of an agent callback
   unless a successful integration acknowledges it. Private security findings
   stay private, never publish exploit details, credentials, or student data.
5. On linked fix or new release, rerun original repro, its neighbors and
   relevant regression matrix. A PASS on a newer release is a *candidate*
   for issue closure, not an automatic closure. Confirm version and evidence.
6. Publish a scoped release report: GO or NO_GO, counts by status/severity,
   open blockers, waived/non-applicable coverage and follow-up. No signoff
   with critical or high unresolved issues or absent required evidence.
7. Wire each product's deployment pipeline to require an independently
   generated gate result for its exact SHA; otherwise this is advisory.

Bug severity: P0 = critical (security/safety, major outage/data loss);
P1 = high (broken critical journey); P2 = medium (material friction/degraded
experience); P3 = low (minor/cosmetic). Use user impact, reproducibility and
scope; severity isn't priority. Don't turn unavailable tooling into a product bug.

## Evaluation methods

- Non-generative: risk-based journeys, requirement traceability, boundary and
  equivalence partitions, negative/empty/error states, deterministic fixtures,
  API contracts, regression, visual comparison and human exploratory QA.
- Responsive: touch vs keyboard, orientations, zoom, map/canvas rendering,
  localization, slow connections and browser/OS quirks.
- Accessibility: [WCAG 2.2](https://www.w3.org/TR/WCAG22/) AA, automated axe
  where installed + manual keyboard, focus, screen reader, reduced motion,
  contrast, and visual review. Browser heuristics alone do not establish AA.
- Security: [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/)
  and [OWASP LLM risks](https://owasp.org/projects/top-10-for-large-language-model-applications/).
  Review threat model, dependency/secrets scanners, test-account authorization,
  input validation, session/CSRF, safe output handling, privacy, and rate
  limits; active negative/adversarial/load testing only on explicitly
  authorized isolated staging fixtures. Use synthetic canaries and mock tools.
- AI: held-out gold cases + targeted adversarial and multi-turn cases,
  deterministic structured correctness; retrieval recall@k, citation
  correctness, groundedness and abstention; semantic rubric with calibrated
  independent judge and blinded human review; repeated trials per case,
  worst-case safety, slice metrics, cost/latency and baseline comparison.
  Record model/prompt/retrieval/tool versions and trust boundary.
  Do not use the model under test as the sole judge. Treat outputs/retrieved
  strings as untrusted data. Prompt separation and exact verdict parsing
  reduce judge risk but are not a security guarantee.

The existing extraction eval computes field precision/recall/F1,
hallucination, routing and confidence calibration. The new behavior runner
takes **captured staging traces** (product adapter required); it checks
deterministic invariants across repeated trials rather than claiming semantic
equivalence from keyword checks.

```bash
agenteval-behavior qa/behavior_golden_v1.jsonl private-traces.jsonl --trials 3
```

Trace shape: one JSONL row for every case and trial, e.g.
`{"case_id":"education-fact-01","trial":1,"answer":"Windward side.","tool_calls":[],"latency_ms":900}`.
These are synthetic illustrative tests, not validated FunLearn AI outputs.
Review correctness/pedagogy and factual support separately. No service API,
paid model or production red-team test is invoked by this runner.

## GitHub workflow

`release-qa.yml` is a manual trusted workflow with read-only repository
permissions. Set repository secrets TRAINMAP_QA_URL and FUNLEARN_QA_URL to
authorized QA URLs only. Do not place authentication tokens in URLs or
review evidence. The workflow tests the exact provided identity; caller must
verify this matches the target serving the build. It emits a sanitized summary
and fails when evidence is incomplete. It does not publish, mutate the product
or create public issues automatically. The connected background agent manages
GitHub issue lifecycle and version discovery; a future product pipeline can
invoke this as a required gate.

## Product quality and continuous improvement

Use [the product management playbook](product-management.md) from discovery
through launch and post-release learning. Product outcome, analytics readiness
and rollout checks are part of the release plan. Proposed North Stars and
guardrails must be validated with actual users and instrumented data, not
treated as measured results.
