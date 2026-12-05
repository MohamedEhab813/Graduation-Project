"""
enforcement/mocks.py – Step3Mock (F5).

Always returns PolicyDecision.ALLOW (no enforcement).
"""

from __future__ import annotations

from core.schemas import CFVerdict, PolicyDecision, SessionState, TaintReport, ToolCall


class Step3Mock:
    """Stub policy engine – allows everything."""

    def decide(
        self,
        user_msg: str,
        tool_call: ToolCall,
        taint: TaintReport,
        verdict: CFVerdict,
        session: SessionState,
    ) -> PolicyDecision:
        return PolicyDecision.allow()
