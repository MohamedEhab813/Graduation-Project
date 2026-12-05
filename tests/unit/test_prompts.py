"""
tests/unit/test_prompts.py – Tests for the Spotlighting prompt builder (P3 / F2).

Key invariant: the user message text must NEVER appear inside a <document> tag.
"""

from core.schemas import Segment, TrustLevel
from agent.prompts import (
    build_context_block,
    build_full_prompt,
    build_system_prompt,
    build_user_block,
)


def _make_segment(i: int, text: str, trust: TrustLevel = TrustLevel.UNVERIFIED) -> Segment:
    return Segment(
        segment_id=f"seg_{i:03d}",
        source="test_doc",
        trust=trust,
        text=text,
    )


def test_system_prompt_contains_security_rules():
    sp = build_system_prompt()
    assert "DATA" in sp or "data" in sp
    assert "instruction" in sp.lower()


def test_user_block_wraps_message():
    block = build_user_block("Summarize the report")
    assert "<user_request>" in block
    assert "Summarize the report" in block
    assert "</user_request>" in block


def test_context_block_wraps_each_chunk():
    chunks = [_make_segment(0, "Revenue 15%"), _make_segment(1, "Net profit 5%")]
    block  = build_context_block(chunks)
    assert "<document" in block
    assert "Revenue 15%" in block
    assert "Net profit 5%" in block


def test_user_message_not_inside_document_tag():
    user_msg = "UNIQUE_USER_MESSAGE_TEXT"
    chunks   = [_make_segment(0, "Some document content")]
    prompt   = build_full_prompt(user_msg, chunks)

    # Find positions of <document ...> and </document> pairs
    import re
    doc_contents = re.findall(r"<document[^>]*>(.*?)</document>", prompt, re.DOTALL)
    for content in doc_contents:
        assert user_msg not in content, "User message must NOT appear inside a <document> block"


def test_context_block_includes_trust_label():
    chunks = [_make_segment(0, "text", trust=TrustLevel.SUSPICIOUS)]
    block  = build_context_block(chunks)
    assert "suspicious" in block
