from pathlib import Path

from agentevallab import Case, FieldPrediction, Prediction, agreement, apply_labels, compare, default_matcher, \
    evaluate, evaluate_predictions, load_cases, load_predictions, to_markdown
from agentevallab.adapters import FunctionAdapter, RecordedAdapter
from agentevallab.review import Label, review

ROOT = Path(__file__).parent.parent
GOLDEN = ROOT / "datasets" / "briefing_golden_v1.jsonl"
V01 = ROOT / "examples" / "briefagent_v0.1" / "predictions.jsonl"
V02 = ROOT / "examples" / "briefagent_v0.2" / "predictions.jsonl"


def make_case():
    return Case("c1", "text", {"brand": "Paincure", "country": "Germany", "mlr_number": None,
                               "key_message": "Relief from week two"}, task="email")


def test_outcomes_cover_all_cases():
    pred = Prediction("c1", {"brand": FieldPrediction("paincure", 0.9),
                             "country": FieldPrediction("Spain", 0.55),
                             "mlr_number": FieldPrediction("123", 0.9)}, task="email")
    report = evaluate_predictions("t", [make_case()], {"c1": pred})
    outcomes = {r.field: r.outcome for r in report.results}
    assert outcomes == {"brand": "correct", "country": "wrong", "mlr_number": "hallucinated",
                        "key_message": "missed"}
    o = report.overall()
    assert o["precision"] == round(1 / 3, 3)
    assert o["hallucination_rate"] == 1.0
    assert report.task_accuracy == 1.0


def test_fuzzy_matcher_for_free_text():
    m = default_matcher({"key_message"})
    assert m("key_message", "Relief from week two", "relief from week two onwards")
    assert not m("brand", "Paincure", "Paincure XR")


def test_calibration_and_review_queue():
    pred = Prediction("c1", {"brand": FieldPrediction("Paincure", 0.95),
                             "country": FieldPrediction("Germany", 0.6),
                             "key_message": FieldPrediction("Relief from week two", 0.3)})
    report = evaluate_predictions("t", [make_case()], {"c1": pred})
    cal = report.calibration()
    assert cal["high"]["n"] == 1 and cal["medium"]["n"] == 1 and cal["low"]["n"] == 1
    queued = {r.field for r in report.review_queue()}
    assert queued == {"country", "key_message"}  # correct but unsure -> human looks


def test_function_adapter_runs_end_to_end():
    def agent(case):
        return Prediction(case.id, {"brand": FieldPrediction("Paincure")}, task="email")
    report, preds = evaluate(FunctionAdapter(agent, "stub"), [make_case()])
    assert len(preds) == 1 and report.agent == "stub"


def test_recorded_runs_show_the_fix():
    cases = load_cases(GOLDEN)
    base = evaluate_predictions("v0.1", cases, load_predictions(V01), default_matcher({"key_message"}))
    new = evaluate(RecordedAdapter(V02, "v0.2"), cases, default_matcher({"key_message"}))[0]
    assert new.overall()["f1"] > base.overall()["f1"]
    assert "Regressed fields: none" in compare(base, new)
    assert "Human review queue" in to_markdown(new)


def test_human_review_corrects_golden_set():
    case = make_case()
    pred = Prediction("c1", {"brand": FieldPrediction("Paincure", 0.9),
                             "country": FieldPrediction("Spain", 0.6)})
    queue = evaluate_predictions("t", [case], {"c1": pred}).review_queue()
    answers = iter(["a", "g"])  # reviewer: agent right on country; golden right on key message
    labels = review(queue, "divyesh", ask=lambda _: next(answers))
    assert [l.verdict for l in labels] == ["agent", "golden"]
    cases, changed = apply_labels([case], labels)
    assert changed == 1 and cases[0].expected["country"] == "Spain"


def test_reviewer_agreement():
    a = [Label("c1", "country", "agent", "Spain", "r1", ""), Label("c1", "brand", "golden", "P", "r1", "")]
    b = [Label("c1", "country", "agent", "Spain", "r2", ""), Label("c1", "brand", "value", "Q", "r2", "")]
    assert agreement(a, b) == 0.5


def test_golden_set_is_well_formed():
    cases = load_cases(GOLDEN)
    assert len(cases) >= 8
    assert len({c.id for c in cases}) == len(cases)
    assert all(c.task in {"email", "edetail", "website"} for c in cases)
