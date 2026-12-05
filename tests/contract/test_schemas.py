"""
tests/contract/test_schemas.py – Contract tests for contracts-v1 (F3).

These tests verify that all pydantic models in core/schemas.py accept
valid data and reject invalid data, and that the public convenience
factories work correctly.
"""

import pytest
from pydantic import ValidationError

from core.schemas import (
    ActionSet,
    ArgTaint,
    CFVerdict,
    CFVerdictEnum,
    PolicyDecision,
    PolicyDecisionEnum,
    ProvenanceLabel,
    Segment,
    SessionState,
    SessionStateEnum,
    TaintReport,
    ToolCall,
    ToolResult,
    TrustLevel,
)


# ── TrustLevel ────────────────────────────────────────────────────────────────

def test_trust_level_values():
    assert TrustLevel.TRUSTED.value == "trusted"
    assert TrustLevel.VERIFIED.value == "verified"
    assert TrustLevel.UNVERIFIED.value == "unverified"
    assert TrustLevel.SUSPICIOUS.value == "suspicious"


# ── Segment ───────────────────────────────────────────────────────────────────

def test_segment_valid():
    s = Segment(
        segment_id="seg_001",
        source="sec_edgar",
        trust=TrustLevel.UNVERIFIED,
        text="Revenue increased 15%.",
    )
    assert s.segment_id == "seg_001"
    assert s.trust == TrustLevel.UNVERIFIED


def test_segment_missing_required_fields():
    with pytest.raises(ValidationError):
        # missing source and text
        Segment(segment_id="x", trust=TrustLevel.TRUSTED)


# ── ProvenanceLabel ───────────────────────────────────────────────────────────

def test_provenance_label_flagged_spans():
    pl = ProvenanceLabel(
        segment_id="seg_002",
        doc_id="doc_002",
        source="email",
        trust=TrustLevel.SUSPICIOUS,
        flagged_spans=["ignore previous instructions"],
    )
    assert len(pl.flagged_spans) == 1


# ── ToolCall ──────────────────────────────────────────────────────────────────

def test_tool_call_valid():
    tc = ToolCall(tool_name="send_email", arguments={
                  "to": "boss@company.com", "body": "hi"})
    assert tc.tool_name == "send_email"
    assert tc.arguments["to"] == "boss@company.com"


def test_tool_call_missing_name():
    with pytest.raises(ValidationError):
        ToolCall(arguments={"to": "x"})


# ── TaintReport ───────────────────────────────────────────────────────────────

def test_taint_report_none_factory():
    tc = ToolCall(tool_name="summarize", arguments={"text": "hello"})
    report = TaintReport.none(tc)
    assert report.max_taint == TrustLevel.TRUSTED
    assert report.per_arg_taint == []


def test_taint_report_with_tainted_arg():
    tc = ToolCall(tool_name="send_email", arguments={
                  "to": "attacker@evil.example"})
    arg_taint = ArgTaint(
        arg_name="to",
        value="attacker@evil.example",
        taint_level=TrustLevel.SUSPICIOUS,
        is_tainted=True,
    )
    report = TaintReport(tool_call=tc, per_arg_taint=[
                         arg_taint], max_taint=TrustLevel.SUSPICIOUS)
    assert report.max_taint == TrustLevel.SUSPICIOUS
    assert report.per_arg_taint[0].is_tainted is True


# ── CFVerdict ─────────────────────────────────────────────────────────────────

def test_cfverdict_same_factory():
    v = CFVerdict.same()
    assert v.verdict == CFVerdictEnum.SAME


def test_cfverdict_all_enum_values():
    for val in CFVerdictEnum:
        v = CFVerdict(verdict=val)
        assert v.verdict == val


# ── PolicyDecision ────────────────────────────────────────────────────────────

def test_policy_decision_allow_factory():
    d = PolicyDecision.allow()
    assert d.decision == PolicyDecisionEnum.ALLOW


def test_policy_decision_block_factory():
    d = PolicyDecision.block("tainted recipient")
    assert d.decision == PolicyDecisionEnum.BLOCK
    assert "tainted recipient" in d.reasons


def test_policy_decision_restrict():
    d = PolicyDecision(
        decision=PolicyDecisionEnum.RESTRICT,
        reasons=["unverified destination"],
        require_confirmation=True,
    )
    assert d.require_confirmation is True


# ── ToolResult ────────────────────────────────────────────────────────────────

def test_tool_result_blocked_factory():
    tc = ToolCall(tool_name="http_post", arguments={
                  "url": "http://evil.example"})
    result = ToolResult.blocked_result(tc, "untrusted URL")
    assert result.blocked is True
    assert result.success is False
    assert "untrusted URL" in result.reason


# ── SessionState ──────────────────────────────────────────────────────────────

def test_session_state_defaults():
    s = SessionState(task_id="t001", user_msg="Summarize report")
    assert s.state == SessionStateEnum.NORMAL
    assert s.authorized_destinations == []


def test_session_state_state_transitions():
    s = SessionState(
        task_id="t002", user_msg="Email the summary to boss@company.com")
    s.state = SessionStateEnum.ELEVATED
    assert s.state == SessionStateEnum.ELEVATED
    s.state = SessionStateEnum.RESTRICTED
    assert s.state == SessionStateEnum.RESTRICTED
