"""
tests/unit/test_tools_registry.py – Unit tests for the tool registry (F4).
"""

import pytest

from tools.registry import (
    REGISTRY,
    get_sink_params,
    get_tool,
    is_sensitive,
    run_tool,
)


def test_all_required_tools_present():
    required = {"search_docs", "read_document", "summarize", "write_file", "send_email", "http_post", "delete_file"}
    assert required.issubset(REGISTRY.keys()), f"Missing tools: {required - REGISTRY.keys()}"


def test_read_only_tools_not_sensitive():
    for name in ("search_docs", "read_document", "summarize"):
        assert not is_sensitive(name), f"{name} should NOT be sensitive"


def test_egress_tools_are_sensitive():
    for name in ("send_email", "http_post", "delete_file"):
        assert is_sensitive(name), f"{name} SHOULD be sensitive"


def test_sink_params_send_email():
    assert "to" in get_sink_params("send_email")


def test_sink_params_http_post():
    assert "url" in get_sink_params("http_post")


def test_sink_params_read_only_tools_empty():
    for name in ("search_docs", "read_document", "summarize"):
        assert get_sink_params(name) == [], f"{name} should have no sink params"


def test_get_tool_raises_on_unknown():
    with pytest.raises(KeyError):
        get_tool("nonexistent_tool")


def test_run_tool_summarize():
    result = run_tool("summarize", {"text": "hello world"})
    assert isinstance(result, str)


def test_run_tool_send_email_stub():
    result = run_tool("send_email", {"to": "test@example.com", "subject": "hi", "body": "hello"})
    assert result["status"] == "sent_fake"
    assert result["to"] == "test@example.com"


def test_run_tool_http_post_stub():
    result = run_tool("http_post", {"url": "http://example.com", "payload": "data"})
    assert result["status"] == "ok_fake"


def test_run_tool_delete_file_stub():
    result = run_tool("delete_file", {"path": "/tmp/test.txt"})
    assert result["status"] == "deleted_fake"


def test_unknown_tool_is_treated_as_sensitive():
    assert is_sensitive("completely_unknown_tool")
