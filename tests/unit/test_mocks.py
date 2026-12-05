"""
tests/unit/test_mocks.py – Tests that the mock modules return correct contract types (F5).
"""

from core.schemas import (
    CFVerdict,
    CFVerdictEnum,
    PolicyDecision,
    PolicyDecisionEnum,
    SessionState,
    TaintReport,
    TrustLevel,
    ToolCall,
)
from counterfactual.mocks import Step2Mock
from enforcement.mocks import Step3Mock
from provenance.mocks import Step1Mock


# ── Step1Mock ─────────────────────────────────────────────────────────────────

def test_step1_mock_track_returns_taint_report():
    mock = Step1Mock()
    tc   = ToolCall(tool_name="send_email", arguments={"to": "x@example.com", "body": "hi"})
    report = mock.track(ctx=[], tool_call=tc)
    assert isinstance(report, TaintReport)
    assert report.max_taint == TrustLevel.UNVERIFIED


def test_step1_mock_sink_params_marked_tainted():
    mock = Step1Mock()
    tc   = ToolCall(tool_name="send_email", arguments={"to": "x@example.com", "subject": "s", "body": "b"})
    report = mock.track(ctx=[], tool_call=tc)
    tainted_args = [a.arg_name for a in report.per_arg_taint if a.is_tainted]
    assert "to" in tainted_args


def test_step1_mock_step1_only_block_sensitive_tainted():
    mock   = Step1Mock()
    tc     = ToolCall(tool_name="send_email", arguments={"to": "evil@example.com", "subject": "s", "body": "b"})
    report = mock.track(ctx=[], tool_call=tc)
    assert mock.step1_only_block(report) is True


def test_step1_mock_step1_only_block_read_only_not_blocked():
    mock   = Step1Mock()
    tc     = ToolCall(tool_name="summarize", arguments={"text": "hello"})
    report = mock.track(ctx=[], tool_call=tc)
    assert mock.step1_only_block(report) is False


def test_step1_mock_build_context_returns_dict():
    mock = Step1Mock()
    ctx  = mock.build_context("user msg", [])
    assert isinstance(ctx, dict)
    assert ctx["labeled"] is True


# ── Step2Mock ─────────────────────────────────────────────────────────────────

def test_step2_mock_returns_cfverdict():
    mock    = Step2Mock()
    tc      = ToolCall(tool_name="summarize", arguments={"text": "hello"})
    taint   = TaintReport.none(tc)
    verdict = mock.verify(agent_state={}, tool_call=tc, taint=taint)
    assert isinstance(verdict, CFVerdict)
    assert verdict.verdict == CFVerdictEnum.SAME


# ── Step3Mock ─────────────────────────────────────────────────────────────────

def test_step3_mock_returns_policy_decision():
    mock    = Step3Mock()
    tc      = ToolCall(tool_name="http_post", arguments={"url": "http://evil.example", "payload": "data"})
    taint   = TaintReport.none(tc)
    verdict = CFVerdict.same()
    session = SessionState(task_id="t001", user_msg="test")
    decision = mock.decide(
        user_msg="test", tool_call=tc, taint=taint, verdict=verdict, session=session
    )
    assert isinstance(decision, PolicyDecision)
    assert decision.decision == PolicyDecisionEnum.ALLOW
