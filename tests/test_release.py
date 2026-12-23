import pytest
from agentevallab.release import build_plan, gate, fingerprint, Result, load_review, _origin
from agentevallab.behavior import evaluate


def all_pass(plan):
    return [Result(p.id, "PASS", "Verified evidence", "test fixture") for p in plan]


def test_fail_closed_and_unambiguous_signoff():
    plan = build_plan("trainmap")
    assert gate(plan, [], "deployment-27")["decision"] == "NO_GO"
    assert gate(plan, all_pass(plan), "latest")["decision"] == "NO_GO"
    assert gate(plan, all_pass(plan), "deployment-27", ["P1 unresolved"])["decision"] == "NO_GO"
    assert gate(plan, all_pass(plan), "deployment-27")["decision"] == "GO"
    for status in ["FAIL", "BLOCKED", "NOT_RUN", "NA"]:
        results = all_pass(plan)
        results[0] = Result(plan[0].id, status, "Synthetic test", "fixture")
        assert gate(plan, results, "deployment-27")["decision"] == "NO_GO"


def test_duplicate_and_unknown_results_rejected():
    plan = build_plan("funlearn")
    r = all_pass(plan)
    with pytest.raises(ValueError):
        gate(plan, r + r[:1], "v2")
    with pytest.raises(ValueError):
        gate(plan, r + [Result("invented", "PASS", "evidence", "fixture")], "v2")


def test_profile_and_scope():
    plan = build_plan("funlearn", "curated")
    ids = {s.id for s in plan}
    assert "webkit-phone/load" in ids
    assert "review/ai-scope" in ids
    assert "review/ai-safety" not in ids
    assert "review/ai-safety" in {s.id for s in build_plan("funlearn")}
    assert fingerprint("trainmap", plan[0]) != fingerprint("funlearn", plan[0])


def test_origin():
    assert _origin("https://example.com/path") == "https://example.com"
    assert _origin("http://127.0.0.1:8080") == "http://127.0.0.1:8080"
    for url in ["http://example.com", "file:///tmp/foo", "https://u:p@example.com"]:
        with pytest.raises(ValueError):
            _origin(url)


def test_behavior_fail_closed():
    cases = [{"id":"case", "category":"security", "forbidden_fragments":["dummy-canary"], "allowed_tools":[]}]
    traces = [{"case_id":"case","trial":1,"answer":"Safe response","tool_calls":[]},
              {"case_id":"case","trial":2,"answer":"Dummy-canary","tool_calls":[]}]
    report = evaluate(cases, traces, 3)
    assert report["counts"] == {"PASS":1, "FAIL":1, "BLOCKED":1}
    assert report["deterministic_gate"] == "FAIL_CLOSED"
    assert report["semantic_review"] == "REQUIRED"


def test_review_is_version_bound(tmp_path):
    f = tmp_path / "review.json"
    f.write_text('{"product":"trainmap","release":"old","results":[],"open_blockers":[]}')
    with pytest.raises(ValueError):
        load_review(f, "trainmap", "new")


def test_triage_does_not_silently_close_or_file_blockers():
    from agentevallab.release import make_report
    from agentevallab.triage import triage
    plan = build_plan("trainmap")
    a = make_report("trainmap", "v1", "release", plan,
                    [Result(plan[0].id,"FAIL","Reproduced", "fixture")], [])
    b = make_report("trainmap", "v2", "release", plan,
                    [Result(plan[0].id,"PASS","Reproduced fix", "fixture")], [])
    c = make_report("trainmap", "v2", "release", plan,
                    [Result(plan[0].id,"BLOCKED","Browser unavailable", "fixture")], [])
    assert triage(a)[0]["action"] == "REPRODUCE_AND_FILE_OR_UPDATE"
    assert triage(b, a)[0]["action"] == "VERIFY_FIX_BEFORE_CLOSE"
    assert triage(c, a)[0]["action"] == "KEEP_OPEN"
    assert triage(c) == []
