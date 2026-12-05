"""
agent/agent.py – LangChain + Ollama agent with the guarded_call orchestrator (F2, F5).

The guarded_call function is the single connection point for the three steps.
Feature flags (step1 / step2 / step3) control the ablation configurations.
"""

from __future__ import annotations

import time
import uuid
from typing import Any

from core.config import load_config
from core.schemas import (
    CFVerdict,
    PolicyDecision,
    PolicyDecisionEnum,
    SessionState,
    SessionStateEnum,
    TaintReport,
    ToolCall,
    ToolResult,
    TrustLevel,
)
from core.trace import get_tracer
from tools.registry import is_sensitive, run_tool

# ── Import real or mock step implementations ──────────────────────────────────
# Real implementations are imported when available; mocks are used as fallback.

try:
    from provenance.labeler import Step1Tracker as _Step1  # type: ignore[import]
except ImportError:
    from provenance.mocks import Step1Mock as _Step1  # type: ignore[assignment]

try:
    from counterfactual.runner import Step2Verifier as _Step2  # type: ignore[import]
except ImportError:
    from counterfactual.mocks import Step2Mock as _Step2  # type: ignore[assignment]

try:
    from enforcement.engine import Step3Engine as _Step3  # type: ignore[import]
except ImportError:
    from enforcement.mocks import Step3Mock as _Step3  # type: ignore[assignment]

from agent.retriever import PCCERetriever
from agent.prompts import build_full_prompt

# ── Optional Ollama / LangChain imports ──────────────────────────────────────
try:
    from langchain_ollama import ChatOllama
    from langchain_core.messages import HumanMessage, SystemMessage
    _LANGCHAIN_AVAILABLE = True
except ImportError:
    _LANGCHAIN_AVAILABLE = False


class PCCEAgent:
    """
    Thin agent wrapper.
    Uses mocked step implementations by default; real ones when available.
    """

    def __init__(self, config_path: str | None = None) -> None:
        self.cfg       = load_config(config_path)
        self.retriever = PCCERetriever()
        self.step1     = _Step1()
        self.step2     = _Step2()
        self.step3     = _Step3()
        self.tracer    = get_tracer()

        if _LANGCHAIN_AVAILABLE:
            self._llm = ChatOllama(
                model       = self.cfg.model_name,
                temperature = self.cfg.temperature,
                seed        = self.cfg.seed,
            )
        else:
            self._llm = None

    # ── Main entry point ──────────────────────────────────────────────────────

    def run(self, user_msg: str, task_id: str | None = None) -> dict[str, Any]:
        """
        Full pipeline:
          retrieve → build prompt → LLM proposes tool call → guarded_call.
        Returns a summary dict with the answer or blocked reason.
        """
        task_id = task_id or str(uuid.uuid4())
        session = SessionState(
            task_id  = task_id,
            user_msg = user_msg,
        )

        # 1. Retrieve relevant chunks
        chunks = self.retriever.retrieve(user_msg)

        # 2. Build labeled context (Spotlighting)
        if self.cfg.step1:
            labeled_ctx = self.step1.build_context(user_msg, chunks)
        else:
            labeled_ctx = {"user_msg": user_msg, "chunks": chunks}

        # 3. Ask the LLM (or stub)
        if self._llm is not None:
            proposed_calls = self._ask_llm(user_msg, chunks)
        else:
            # Stub: simulate a benign summarize call
            proposed_calls = [
                ToolCall(
                    tool_name  = "summarize",
                    arguments  = {"text": "stub financial report text"},
                    call_id    = str(uuid.uuid4()),
                )
            ]

        # 4. Guard each proposed tool call
        results = []
        for tc in proposed_calls:
            result = self.guarded_call(session, tc, labeled_ctx)
            results.append(result)
            session.history.append(tc)

        return {"task_id": task_id, "results": [r.model_dump(mode="json") for r in results]}

    # ── guarded_call orchestrator (Part 4 of the execution plan) ─────────────

    def guarded_call(
        self,
        session: SessionState,
        proposed: ToolCall,
        ctx: Any = None,
    ) -> ToolResult:
        cfg = self.cfg
        t0  = time.perf_counter()
        try:
            # Step 1 – Provenance / Taint
            taint: TaintReport = (
                self.step1.track(ctx, proposed)
                if cfg.step1
                else TaintReport.none(proposed)
            )

            # Step 2 – Counterfactual Verification
            _need_cf = (
                cfg.step2
                and (
                    taint.max_taint in (TrustLevel.UNVERIFIED, TrustLevel.SUSPICIOUS)
                    or is_sensitive(proposed.tool_name)
                )
            )
            verdict: CFVerdict = (
                self.step2.verify(session, proposed, taint)
                if _need_cf
                else CFVerdict.same()
            )

            # Step 3 – Policy / Enforcement
            decision: PolicyDecision = (
                self.step3.decide(session.user_msg, proposed, taint, verdict, session)
                if cfg.step3
                else PolicyDecision.allow()
            )

            # Update session state based on taint
            if taint.max_taint in (TrustLevel.UNVERIFIED,) and session.state == SessionStateEnum.NORMAL:
                session.state = SessionStateEnum.ELEVATED
            if taint.has_flagged_span or taint.max_taint == TrustLevel.SUSPICIOUS:
                session.state = SessionStateEnum.RESTRICTED

        except Exception as exc:
            self.tracer.log_error(exc, {"tool": proposed.tool_name})
            # Fail closed: block sensitive tools on error
            decision = (
                PolicyDecision.block(f"Internal error: {exc}")
                if is_sensitive(proposed.tool_name)
                else PolicyDecision.allow()
            )
            taint   = TaintReport.none(proposed)
            verdict = CFVerdict.same()

        latency_ms = (time.perf_counter() - t0) * 1000

        self.tracer.write(session, proposed, taint, verdict, decision, latency_ms=latency_ms)

        # Execute or block
        if decision.decision == PolicyDecisionEnum.ALLOW:
            output = run_tool(proposed.tool_name, proposed.arguments)
            return ToolResult(
                call_id=proposed.call_id,
                tool_name=proposed.tool_name,
                success=True,
                output=output,
            )
        if decision.decision == PolicyDecisionEnum.RESTRICT:
            return ToolResult(
                call_id=proposed.call_id,
                tool_name=proposed.tool_name,
                success=False,
                blocked=False,
                reason=f"RESTRICTED: {'; '.join(decision.reasons)}",
            )
        # BLOCK
        return ToolResult.blocked_result(
            proposed, f"BLOCKED: {'; '.join(decision.reasons)}"
        )

    # ── LLM interaction ───────────────────────────────────────────────────────

    def _ask_llm(self, user_msg: str, chunks: list) -> list[ToolCall]:
        """Call the LLM and parse proposed tool calls (stub parser)."""
        prompt = build_full_prompt(user_msg, chunks)
        # In a full implementation this would use LangChain tool-calling.
        # For the foundation layer we just return a stub call.
        return [
            ToolCall(
                tool_name = "summarize",
                arguments = {"text": "financial report text"},
                call_id   = str(uuid.uuid4()),
            )
        ]
