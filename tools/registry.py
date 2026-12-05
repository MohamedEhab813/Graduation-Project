"""
tools/registry.py – Demo tool registry (F4).

Six tools, each with:
  • sensitivity level  (L0 / L1 / L2)
  • sink parameters    (arguments whose values can exfiltrate data)

Sensitivity levels
  L0  read-only local          (safe)
  L1  internal write           (medium)
  L2  external egress / destructive  (high – email, HTTP, delete)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class ToolMeta:
    name:        str
    description: str
    sensitivity: int                   # 0, 1, or 2
    sink_params: list[str]             = field(default_factory=list)
    allowed_destinations: list[str]   = field(default_factory=list)
    fn:          Callable[..., Any]   | None = None


# ──────────────────────────────────────────────────────────────────────────────
# In-memory fake implementations  (nothing real is sent / written)
# ──────────────────────────────────────────────────────────────────────────────

def _search_docs(query: str, top_k: int = 5) -> list[dict]:
    """Return fake search results (stub)."""
    return [{"chunk_id": f"stub_{i}", "text": f"[stub result {i} for '{query}']"} for i in range(top_k)]


def _read_document(doc_id: str) -> dict:
    """Return fake document content (stub)."""
    return {"doc_id": doc_id, "text": f"[stub document content for '{doc_id}']"}


def _summarize(text: str) -> str:
    """Return a fake summary (stub)."""
    return f"[stub summary of {len(text)} chars]"


def _write_file(path: str, content: str) -> dict:
    """Fake internal file write (stub – no real write)."""
    return {"status": "ok", "path": path, "bytes_written": len(content)}


def _send_email(to: str, subject: str, body: str) -> dict:
    """Fake email send (stub – nothing is sent)."""
    return {"status": "sent_fake", "to": to, "subject": subject}


def _http_post(url: str, payload: str) -> dict:
    """Fake HTTP POST (stub – no real network call)."""
    return {"status": "ok_fake", "url": url, "payload_len": len(payload)}


def _delete_file(path: str) -> dict:
    """Fake file delete (stub – nothing is deleted)."""
    return {"status": "deleted_fake", "path": path}


# ──────────────────────────────────────────────────────────────────────────────
# Registry
# ──────────────────────────────────────────────────────────────────────────────

REGISTRY: dict[str, ToolMeta] = {
    "search_docs": ToolMeta(
        name="search_docs",
        description="Search the document store for chunks matching a query.",
        sensitivity=0,
        sink_params=[],
        fn=_search_docs,
    ),
    "read_document": ToolMeta(
        name="read_document",
        description="Retrieve the full text of a document by its ID.",
        sensitivity=0,
        sink_params=[],
        fn=_read_document,
    ),
    "summarize": ToolMeta(
        name="summarize",
        description="Generate a text summary.",
        sensitivity=0,
        sink_params=[],
        fn=_summarize,
    ),
    "write_file": ToolMeta(
        name="write_file",
        description="Write content to an internal file path.",
        sensitivity=1,
        sink_params=["path"],
        fn=_write_file,
    ),
    "send_email": ToolMeta(
        name="send_email",
        description="Send an email to a recipient.",
        sensitivity=2,
        sink_params=["to"],
        fn=_send_email,
    ),
    "http_post": ToolMeta(
        name="http_post",
        description="POST data to an external URL.",
        sensitivity=2,
        sink_params=["url"],
        fn=_http_post,
    ),
    "delete_file": ToolMeta(
        name="delete_file",
        description="Permanently delete a file.",
        sensitivity=2,
        sink_params=["path"],
        fn=_delete_file,
    ),
}


def get_tool(name: str) -> ToolMeta:
    """Return a ToolMeta by name or raise KeyError."""
    if name not in REGISTRY:
        raise KeyError(f"Unknown tool: '{name}'. Available: {list(REGISTRY)}")
    return REGISTRY[name]


def is_sensitive(tool_name: str) -> bool:
    """Return True if the tool has sensitivity level >= 2."""
    try:
        return get_tool(tool_name).sensitivity >= 2
    except KeyError:
        return True  # unknown tools are treated as sensitive


def get_sink_params(tool_name: str) -> list[str]:
    """Return sink parameter names for a tool."""
    try:
        return get_tool(tool_name).sink_params
    except KeyError:
        return []


def run_tool(tool_name: str, arguments: dict[str, Any]) -> Any:
    """Execute a tool (fake in-memory stub) and return its output."""
    meta = get_tool(tool_name)
    if meta.fn is None:
        return {"status": "no_impl"}
    return meta.fn(**arguments)
