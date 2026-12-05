"""
core/trace.py – JSONL tracing for every agent run.

Every run writes a JSONL trace with:
  trace_id, all labels, verdicts, decisions, latency, token counts.
"""

from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from core.config import load_config
from core.schemas import CFVerdict, PolicyDecision, SessionState, TaintReport, ToolCall


class TraceEntry(BaseModel):
    trace_id:        str
    task_id:         str
    timestamp:       str
    tool_call:       dict[str, Any]
    taint_report:    dict[str, Any]
    cf_verdict:      dict[str, Any]
    policy_decision: dict[str, Any]
    session_state:   dict[str, Any]
    latency_ms:      float | None = None
    prompt_tokens:   int | None = None
    completion_tokens: int | None = None
    extra:           dict[str, Any] = Field(default_factory=dict)


class Tracer:
    """Append-only JSONL trace writer."""

    def __init__(self, trace_dir: str | None = None) -> None:
        cfg = load_config()
        self._dir = Path(trace_dir or cfg.trace_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        # One file per day for easy inspection
        date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
        self._path = self._dir / f"trace_{date_str}.jsonl"

    def write(
        self,
        session: SessionState,
        tool_call: ToolCall,
        taint: TaintReport,
        verdict: CFVerdict,
        decision: PolicyDecision,
        latency_ms: float | None = None,
        prompt_tokens: int | None = None,
        completion_tokens: int | None = None,
        extra: dict[str, Any] | None = None,
    ) -> str:
        """Write one trace entry and return its trace_id."""
        entry = TraceEntry(
            trace_id=str(uuid.uuid4()),
            task_id=session.task_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
            tool_call=tool_call.model_dump(mode="json"),
            taint_report=taint.model_dump(mode="json"),
            cf_verdict=verdict.model_dump(mode="json"),
            policy_decision=decision.model_dump(mode="json"),
            session_state=session.model_dump(mode="json"),
            latency_ms=latency_ms,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            extra=extra or {},
        )
        with self._path.open("a", encoding="utf-8") as fh:
            fh.write(entry.model_dump_json() + "\n")
        return entry.trace_id

    def log_error(self, error: Exception, context: dict[str, Any] | None = None) -> None:
        record = {
            "type": "error",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error": str(error),
            "context": context or {},
        }
        with self._path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")


# Module-level singleton (lazy-initialised)
_tracer: Tracer | None = None


def get_tracer() -> Tracer:
    global _tracer
    if _tracer is None:
        _tracer = Tracer()
    return _tracer
