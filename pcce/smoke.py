"""
pcce/smoke.py – make smoke target (F2).

Runs the full pipeline with mocks:
  - Retrieves one chunk from ChromaDB (stub).
  - Calls one tool.
  - Prints a summary and the tool-call result.
"""

from __future__ import annotations

import sys

from agent.agent import PCCEAgent


def main() -> None:
    print("=" * 60)
    print("PCCE Smoke Test")
    print("=" * 60)

    agent = PCCEAgent()
    result = agent.run(
        user_msg="Summarize my company's financial report.",
        task_id="smoke_test_001",
    )

    print(f"\nTask ID : {result['task_id']}")
    for i, r in enumerate(result["results"], 1):
        print(f"\n--- Tool call {i} ---")
        print(f"  Tool    : {r['tool_name']}")
        print(f"  Blocked : {r['blocked']}")
        print(f"  Success : {r['success']}")
        if r.get("output"):
            print(f"  Output  : {r['output']}")
        if r.get("reason"):
            print(f"  Reason  : {r['reason']}")

    print("\nSmoke test passed ✓")


if __name__ == "__main__":
    main()
