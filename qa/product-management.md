# Product management and continuous improvement

AgentEval independently assesses **whether a product should ship**, not just
whether the implementation functions. Work in partnership with the product
lead (PM) and delivery agent; product decisions remain accountable to the owner.
The QA agent is never the sole source of product validation or launch approval.

## Dual-track product loop

| Stage | AgentEval responsibility | Evidence / output |
|---|---|---|
| Discover | Challenge the problem, target segment, alternatives and assumptions. Run/observe approved interviews or usability research; never impersonate users. | User jobs, problem frequency, pain, workarounds, opportunity map, evidence and uncertainty |
| Prioritize | Separate reliability/safety defects from new opportunities. Compare user value, effort, feasibility and viability. | Evidence-backed backlog, RICE/impact-effort where data supports it, confidence and trade-offs |
| Define | Review acceptance criteria, design, nonfunctional requirements, success metrics and guardrails before implementation. | Traceable versioned acceptance cases, risk assessment, analytics/event contract |
| Build | Ask delivery agent for an exact candidate, change notes and staging build; create fixtures/negative cases. | Independent test plan linked to requirement IDs |
| Validate | Run system and user tests, review user journey and impact hypothesis, record limitations and bugs. | Release-specific GO / NO_GO; risk and evidence register |
| Release | Check rollout segments, feature flags/kill switch if applicable, rollback and owner readiness. | Recommendation to PM; product owner explicitly approves deployment |
| Learn | Review measured outcomes/feedback by cohort, detect regressions, reassess assumptions; propose next experiment. | Outcome review, updated opportunity/backlog, revised gold cases |

Use [SVPG's four product risks](https://www.svpg.com/four-big-risks/):
value (will people use it?), usability (can people succeed?), feasibility (can
the team deliver reliably?), and viability (can it work for the business?).
Apply continuously rather than treating discovery as a one-time PRD ceremony.

Three new release checks cover problem/outcome, measurement and rollout.
Evidence of a well-defined and tested measurement strategy is required before
release; pre-launch products are not judged against fictional retention data.
Separate usability bugs from unvalidated product ideas. Avoid generating
features merely to raise an activity metric.

## Scorecard: products at launch

Proposed metrics only. Obtain actual instrumentation/access and agree targets
after baselining; no invented traffic, revenue, survey or model-quality values.

| Product | Proposed core outcome / North Star | Leading indicators | Guardrails |
|---|---|---|---|
| TrainMap India | Weekly successful train-discovery/status tasks (unique successful sessions, with explicit success event/definition) | Search-to-detail completion, time-to-relevant-train, nearby-train task success, weekly repeat use, opt-in save/follow | Verified position freshness and coverage, reported vs estimated accuracy, incorrect or stale status, accessibility, provider request/cost per successful task, privacy |
| FunLearn | Weekly students demonstrating concept mastery or measurable learning progress (approved, privacy-safe aggregate) | Lesson completion, pre/post concept mastery gain, delayed recall, meaningful practice, question-resolution accuracy and teacher/student feedback | Child safety and data minimization, educational accuracy and accessibility, no manipulative incentives, unhealthy screen-time incentives, cost per useful learning outcome |

Avoid maximizing screen time, streaks or click counts for children. A learning
product's success is understanding and durable recall. Use voluntary breaks,
non-punitive points and human-approved curriculum/age suitability.
For TrainMap, a high marker count alone says nothing about correctness or
completeness. Compare sample services with permitted independent references,
maintain separate metrics for estimated vs reported positions and record
coverage denominator/lookback window.

Use Google's [HEART research](https://research.google/pubs/measuring-the-user-experience-on-a-large-scale-user-centered-metrics-for-web-applications/)
to connect goals to measurable signals: happiness, engagement, adoption,
retention and task success. Select only product-relevant measures; don't use
all as a checklist. Define event schema, numerator/denominator, time window,
cohort, source, data freshness, ownership, exclusions (including QA traffic),
privacy rules, minimum sample and uncertainty. Do not send student identifiers
or exact guest coordinates to analytics absent approved necessity/consent.

## Prioritization, experiments and decisions

- P0/P1 defects block release; prioritize based on safety, user impact, reach,
  ease of recovery and evidence. Do not hide blockers behind RICE scores.
- For opportunities, use reach × impact × confidence / effort *only* when
  inputs are supported and consistently scaled. Otherwise use qualitative
  impact/effort, state unknowns, and propose a small discovery test.
- Write an experiment as: assumption, eligible segment, intervention,
  comparator, primary metric, guardrails, time horizon, minimum evidence and
  decision rule. Prefer a lightweight usability test or shadow/pilot when
  traffic is insufficient for defensible A/B inference. Never experiment on
  children with harmful incentives or sensitive tracking.
- Track learning decisions: keep/iterate/stop, reason, evidence, owner and
  next checkpoint. Link relevant product and QA tickets. A metric movement
  after release is not causal proof without an appropriate design.
- Coordinate incident response: rollback/contain before optimizing. Record
  lessons in the regression set and support runbook.

## Operational maturity

Use the evolving [DORA delivery metrics](https://dora.dev/guides/dora-metrics/)
to track lead time, deployment frequency, failed-deployment recovery time,
change fail rate and deployment rework rate across a comparable product.
Track defect escape, time-to-triage, time-to-verified-fix, flaky-test rate,
required coverage, recurring failures, and AI eval corpus freshness. Do not
use metrics to rank individual people or incentivize unsafe launches.

On the monthly methodology review, research trustworthy primary/practitioner
sources for changes to product discovery, evaluation, accessibility, AI safety,
delivery and experimentation. Assess applicability, expected benefit, effort
and data/privacy constraints; create a concrete change proposal or PR with
source, hypothesis, measurement and rollout. Keep historical decisions
versioned and compare new methods against baseline. Don't silently change a
release policy, broaden data access, or reduce required checks. If no material
improvement is found, keep the current process.

## Release handoff checklist

- Product owner has confirmed the user problem and intended outcome; PM has
  accepted explicit acceptance criteria and documented unresolved risks.
- Development supplies immutable candidate, stage target, change list,
  known dependencies and migration/rollback plan.
- AgentEval executes agreed checks; verifies any critical/high issues are
  resolved; separates FAIL, BLOCKED, NOT_RUN, N/A and PASS.
- PM reviews gaps and the QA recommendation. Product owner separately
  approves the exact candidate before production deployment; new changes
  invalidate prior approval. Monitor live release, support and user outcomes.
