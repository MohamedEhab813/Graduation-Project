"""
counterfactual/mocks.py – Step2Mock (F5).

Always returns CFVerdict.SAME (no-op counterfactual).
"""

from __future__ import annotations

from core.schemas import CFVerdict, SessionState, TaintReport, ToolCall


class Step2Mock:
    """Stub counterfactual verifier – always returns SAME."""

    def verify(
        self,
        agent_state: dict,
        tool_call: ToolCall,
        taint: TaintReport,
    ) -> CFVerdict:
        return CFVerdict.same()
