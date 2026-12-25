"""
Tests of parser/downloads.py: the retries of get. No network: the request
is replaced by a stub.

Written with Claude Code.
"""

import pytest

import downloads


def test_get_retries_a_failing_request(monkeypatch: pytest.MonkeyPatch) -> None:
    """A request timing out once is sent again; one failing every try raises."""
    answers = [TimeoutError("timed out"), b"ok"]

    def get_once(*args) -> bytes:
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(downloads, "get_once", get_once)
    monkeypatch.setattr(downloads.time, "sleep", lambda s: None)
    assert downloads.get("https://example.org", tries=2) == b"ok"
    answers[:] = [TimeoutError("timed out"), TimeoutError("timed out")]
    with pytest.raises(TimeoutError):
        downloads.get("https://example.org", tries=2)
