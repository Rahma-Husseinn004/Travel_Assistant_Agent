from egypt_travel.graph.schemas import PlaceIds
from egypt_travel.llm import RobustStructured


class FlakyModel:
    """Fails like Groq does when a model answers in plain text, then succeeds."""
    def __init__(self, failures):
        self.failures, self.calls, self.seen = failures, 0, []

    def with_structured_output(self, schema, **kw):
        outer = self

        class R:
            def invoke(self, msgs):
                outer.calls += 1
                outer.seen.append(len(msgs))
                if outer.calls <= outer.failures:
                    raise RuntimeError("Error code: 400 - tool_use_failed: Tool choice is required, but model did not call a tool")
                return schema(ids=["karnak"])
        return R()


def test_retries_then_succeeds():
    m = FlakyModel(failures=2)
    out = RobustStructured(PlaceIds, m, retries=2).invoke(["sys", "user"])
    assert out.ids == ["karnak"] and m.calls == 3
    assert m.seen == [2, 3, 4]          # a reminder message is appended on every retry


def test_gives_up_after_max_retries():
    import pytest
    with pytest.raises(RuntimeError):
        RobustStructured(PlaceIds, FlakyModel(failures=5), retries=2).invoke(["x"])
