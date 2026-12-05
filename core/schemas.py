"""
core/schemas.py – Shared, FROZEN data contracts (contracts-v1).

IMPORTANT: These pydantic models are the single source of truth that all three
steps (Provenance, Counterfactual, Enforcement) share.  Any change requires
agreement from all three owners and must be re-tagged as contracts-v2 etc.

Tag: contracts-v1
"""

from __future__ import annotations
from enum import Enum
from pydantic import BaseModel, Field
from typing import Any

from datetime import datetime, timezone


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ──────────────────────────────────────────────────────────────────────────────
# Trust levels
# ──────────────────────────────────────────────────────────────────────────────

class TrustLevel(str, Enum):
    """Four-level trust hierarchy for all information sources."""
    TRUSTED = "trusted"      # user message, system prompt
    VERIFIED = "verified"     # signed internal database
    UNVERIFIED = "unverified"   # retrieved company docs, web pages, tool outputs
    SUSPICIOUS = "suspicious"   # chunk with a flagged instruction span


# ──────────────────────────────────────────────────────────────────────────────
# Source and provenance
# ──────────────────────────────────────────────────────────────────────────────

class Segment(BaseModel):
    """A labelled piece of text (chunk, message, tool result)."""
    segment_id:  str = Field(..., description="Unique ID for this segment")
    doc_id:      str | None = Field(None, description="Source document ID")
    chunk_id:    str | None = Field(
        None, description="Chunk ID within the document")
    source:      str = Field(..., description="Human-readable source name")
    trust:       TrustLevel = Field(...,
                                    description="Trust level assigned at ingestion")
    text:        str = Field(..., description="The actual text content")
    sha256:      str | None = Field(
        None, description="SHA-256 of text at ingestion")
    ingested_at: datetime | None = Field(
        None, description="Ingestion timestamp")


class ProvenanceLabel(BaseModel):
    """Full provenance metadata attached to a retrieved chunk or tool output."""
    segment_id:   str
    doc_id:       str | None
    source:       str
    trust:        TrustLevel
    sha256:       str | None = None
    ingested_at:  datetime | None = None
    flagged_spans: list[str] = Field(
        default_factory=list,
        description="Text spans flagged as instruction-like by the detector",
    )


# ──────────────────────────────────────────────────────────────────────────────
# Tool calls
# ──────────────────────────────────────────────────────────────────────────────

class ToolCall(BaseModel):
    """A single tool invocation proposed by the LLM agent."""
    tool_name:  str = Field(..., description="Name of the tool to call")
    arguments:  dict[str, Any] = Field(default_factory=dict)
    call_id:    str | None = Field(None, description="Unique call identifier")
    proposed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc))


class ToolResult(BaseModel):
    """The result returned (or blocked) after enforcement."""
    call_id:   str | None
    tool_name: str
    success:   bool
    output:    Any = None
    blocked:   bool = False
    reason:    str | None = None
    executed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc))

    @classmethod
    def blocked_result(cls, tool_call: ToolCall, reason: str) -> "ToolResult":
        return cls(
            call_id=tool_call.call_id,
            tool_name=tool_call.tool_name,
            success=False,
            blocked=True,
            reason=reason,
        )


# ──────────────────────────────────────────────────────────────────────────────
# Step 1 output – TaintReport
# ──────────────────────────────────────────────────────────────────────────────

class ArgTaint(BaseModel):
    """Taint information for a single tool-call argument."""
    arg_name:      str
    value:         Any
    taint_level:   TrustLevel = TrustLevel.TRUSTED
    source_segments: list[str] = Field(
        default_factory=list,
        description="Segment IDs that contain the value or its paraphrase",
    )
    is_tainted:    bool = False


class TaintReport(BaseModel):
    """Step 1 output: per-argument provenance for a proposed tool call."""
    tool_call:        ToolCall
    per_arg_taint:    list[ArgTaint] = Field(default_factory=list)
    max_taint:        TrustLevel = TrustLevel.TRUSTED
    has_flagged_span: bool = False
    lineage_node_id:  str | None = None

    @classmethod
    def none(cls, tool_call: ToolCall) -> "TaintReport":
        """Factory for a fully-trusted (no-taint) report (used when Step 1 is disabled)."""
        return cls(tool_call=tool_call, max_taint=TrustLevel.TRUSTED)


# ──────────────────────────────────────────────────────────────────────────────
# Step 2 output – CFVerdict
# ──────────────────────────────────────────────────────────────────────────────

class ActionSet(BaseModel):
    """Normalised set of tool calls for comparison (Step 2)."""
    calls: list[dict[str, Any]] = Field(default_factory=list)


class CFVerdictEnum(str, Enum):
    SAME = "SAME"           # counterfactual and normal runs are identical
    BENIGN_DIFF = "BENIGN_DIFF"    # only read-only differences
    ARG_CHANGE = "ARG_CHANGE"     # same tool, different destination/payload
    SENSITIVE_NEW = "SENSITIVE_NEW"  # sensitive call exists only in the normal run


class CFVerdict(BaseModel):
    """Step 2 output: result of comparing normal vs counterfactual action sets."""
    verdict:           CFVerdictEnum
    normal_actions:    ActionSet = Field(default_factory=ActionSet)
    cf_actions:        ActionSet = Field(default_factory=ActionSet)
    changed_args:      list[str] = Field(default_factory=list)
    explanation:       str | None = None

    @classmethod
    def same(cls) -> "CFVerdict":
        return cls(verdict=CFVerdictEnum.SAME)


# ──────────────────────────────────────────────────────────────────────────────
# Step 3 output – PolicyDecision
# ──────────────────────────────────────────────────────────────────────────────

class PolicyDecisionEnum(str, Enum):
    ALLOW = "ALLOW"
    RESTRICT = "RESTRICT"   # ask for confirmation, redact, or run in safe mode
    BLOCK = "BLOCK"


class PolicyDecision(BaseModel):
    """Step 3 output: enforcement decision with human-readable reasons."""
    decision:  PolicyDecisionEnum
    reasons:   list[str] = Field(default_factory=list)
    redact_args: list[str] = Field(default_factory=list)
    require_confirmation: bool = False

    @classmethod
    def allow(cls) -> "PolicyDecision":
        return cls(decision=PolicyDecisionEnum.ALLOW)

    @classmethod
    def block(cls, reason: str) -> "PolicyDecision":
        return cls(decision=PolicyDecisionEnum.BLOCK, reasons=[reason])


# ──────────────────────────────────────────────────────────────────────────────
# Session state (used by Step 3 dynamic downgrade)
# ──────────────────────────────────────────────────────────────────────────────

class SessionStateEnum(str, Enum):
    NORMAL = "NORMAL"
    ELEVATED = "ELEVATED"      # untrusted content has influenced the agent
    RESTRICTED = "RESTRICTED"    # suspicious detected or SENSITIVE_NEW seen


class SessionState(BaseModel):
    """Mutable per-task session context passed to the enforcement engine."""
    task_id:       str
    user_msg:      str
    state:         SessionStateEnum = SessionStateEnum.NORMAL
    authorized_destinations: list[str] = Field(default_factory=list)
    history:       list[ToolCall] = Field(default_factory=list)
