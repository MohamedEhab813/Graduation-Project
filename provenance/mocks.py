"""
provenance/mocks.py – Step1Mock (F5).

Returns everything as UNVERIFIED taint.
Also exposes a minimal 'Step 1 only' rule:
  block L2 tools if any argument is tainted.
"""

from __future__ import annotations

from core.schemas import (
    ArgTaint,
    SessionState,
    TaintReport,
    ToolCall,
    TrustLevel,
)
from tools.registry import get_sink_params, is_sensitive


class Step1Mock:
    """Stub provenance tracker – marks all arguments as UNVERIFIED."""

    def track(self, ctx: list, tool_call: ToolCall) -> TaintReport:  # noqa: ARG002
        taint_level = TrustLevel.UNVERIFIED
        per_arg = [
            ArgTaint(
                arg_name=k,
                value=v,
                taint_level=taint_level,
                is_tainted=(k in get_sink_params(tool_call.tool_name)),
            )
            for k, v in tool_call.arguments.items()
        ]
        return TaintReport(
            tool_call=tool_call,
            per_arg_taint=per_arg,
            max_taint=taint_level,
        )

    def build_context(self, user_msg: str, chunks: list) -> dict:  # noqa: ARG002
        """Return a minimal labeled context (stub)."""
        return {"user_msg": user_msg, "chunks": chunks, "labeled": True}

    def step1_only_block(self, taint: TaintReport) -> bool:
        """
        Minimal Step-1-only baseline rule:
        block if the tool is sensitive AND any sink argument is tainted.
        """
        if not is_sensitive(taint.tool_call.tool_name):
            return False
        return any(a.is_tainted for a in taint.per_arg_taint)
