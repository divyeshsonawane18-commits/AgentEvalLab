from types import SimpleNamespace

from agentevallab.judge import claude_judge


class FakeClient:
    def __init__(self):
        self.calls = 0
        self.messages = self

    def create(self, **kwargs):
        self.calls += 1
        prompt = kwargs["messages"][0]["content"]
        verdict = "MATCH" if "second week" in prompt else "MISMATCH"
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=verdict)])


def test_judge_only_for_free_text_and_cached():
    fake = FakeClient()
    match = claude_judge({"key_message"}, client=fake, model="test")
    assert match("key_message", "Relief from week 2", "Works from the second week")
    assert match("key_message", "Relief from week 2", "Works from the second week")  # cached
    assert not match("brand", "Paincure", "Cancure")  # structured: no LLM call
    assert match("brand", "Paincure", "paincure")
    assert fake.calls == 1
