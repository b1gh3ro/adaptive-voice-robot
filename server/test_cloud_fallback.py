"""
Unit tests for the cloud fallback in server.py (fake Gemini client: no network, no quota).
Run:  python test_cloud_fallback.py
"""

import server


class FakeError(Exception):
    def __init__(self, code):
        super().__init__(f"HTTP {code}")
        self.code = code


class FakeResponse:
    text = '{"transcript": "say goodbye", "actions": ["wave"], "reply": "Bye!"}'


class FakeClient:
    """Fails with the given status code for the listed models, answers for the rest."""
    def __init__(self, failures):
        self.failures, self.calls = failures, []
        self.models = self

    def generate_content(self, model, contents, config):
        self.calls.append(model)
        if model in self.failures:
            raise FakeError(self.failures[model])
        return FakeResponse()


def run(failures):
    server._client = FakeClient(failures)
    try:
        result, model = server.ask_cloud(["prompt"])
        return result, model, server._client.calls
    except RuntimeError as e:
        return None, str(e), server._client.calls


def main():
    server.CLOUD_MODELS = ["primary", "backup"]
    cases = [
        # failures,                        expected model,  expected calls
        ({},                               "primary",       ["primary"]),
        ({"primary": 503},                 "backup",        ["primary", "backup"]),   # overloaded
        ({"primary": 504},                 "backup",        ["primary", "backup"]),   # timed out
        ({"primary": 404},                 "backup",        ["primary", "backup"]),   # model retired
        ({"primary": 401},                 None,            ["primary"]),             # bad key: don't retry
        ({"primary": 503, "backup": 429},  None,            ["primary", "backup"]),   # all failed
    ]
    fails = 0
    for failures, want_model, want_calls in cases:
        result, model, calls = run(failures)
        ok = calls == want_calls and (model == want_model if want_model else result is None)
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'}  failures={failures!s:34} -> "
              f"{'answered by ' + model if result else 'gave up'}  calls={calls}")
    print(f"\n{'ALL PASSED' if not fails else f'{fails} FAILED'}")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
