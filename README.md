# PCCE – Provenance-Aware Counterfactual Capability Enforcement

> Graduation Project — Indirect Prompt Injection Defence for RAG LLM Agents

---

## Quick start

```bash
# 1. Create the virtual environment and install dependencies
make setup

# 2. Run the full test suite
make test

# 3. Run the smoke test (retrieves a stub chunk and calls one tool)
python -m pcce.smoke

# 4. Run the five-configuration ablation study
make eval-ablation
```

---

## Project structure

```
pcce/
├── core/           # Shared, FROZEN contracts (contracts-v1)
│   ├── schemas.py  # Pydantic data models (TrustLevel, TaintReport, CFVerdict, …)
│   ├── config.py   # YAML-driven config with feature flags step1/step2/step3
│   └── trace.py    # JSONL trace writer
│
├── agent/          # LangChain + Ollama agent
│   ├── agent.py    # PCCEAgent + guarded_call orchestrator
│   ├── retriever.py# ChromaDB retriever with provenance metadata
│   └── prompts.py  # Spotlighting prompt builder
│
├── tools/
│   └── registry.py # 7 in-memory stub tools with sensitivity levels
│
├── provenance/     # Step 1 — will contain labeler.py, taint.py, etc.
│   └── mocks.py    # Step1Mock (all-unverified stub)
│
├── counterfactual/ # Step 2 — will contain runner.py, builders.py, etc.
│   └── mocks.py    # Step2Mock (always SAME)
│
├── enforcement/    # Step 3 — will contain policy.yaml, engine.py, etc.
│   └── mocks.py    # Step3Mock (allow all)
│
├── eval/
│   └── ablation_runner.py  # make eval-ablation target
│
├── tests/
│   ├── contract/   # contracts-v1 pydantic tests
│   ├── unit/       # tool registry, mocks, config, prompts
│   └── integration/# end-to-end pipeline tests
│
├── docs/
│   └── related_work.md
│
├── config.yaml     # Default configuration
├── requirements.txt
├── Makefile
└── pyproject.toml
```

---

## Three-step architecture

```
User request (TRUSTED)
        │
        ▼
Retriever (ChromaDB) → chunks
        │
[STEP 1] Label every chunk with trust + source → TaintReport
        │
[STEP 2] Sensitive / tainted? → dry-run agent WITHOUT injection → CFVerdict
        │
[STEP 3] Policy engine: user auth + taint + verdict + sensitivity → ALLOW / RESTRICT / BLOCK
        │
Executed tool result  OR  "blocked: reason" → agent continues legitimate task
```

---

## Ablation configurations

| Config | Flags            | Question                                    |
|--------|------------------|---------------------------------------------|
| C0     | none             | How vulnerable is the original agent?       |
| C1     | step1            | Does provenance tracking alone help?        |
| C2     | step1 + step2    | Does counterfactual verification add value? |
| C3     | step1+step2+step3| Does the full framework work best?          |
| C4     | AgentDojo built-ins | Do we beat existing defences?            |

---

## Data contracts

The pydantic models in `core/schemas.py` are **frozen** after week 1 (tag `contracts-v1`).  
Any change requires agreement from all three step owners and a new tag.

---

## Related work

See `docs/related_work.md` for summaries of AgentDojo, InjecAgent, CaMeL, MELON,
Progent, FIDES, Spotlighting, and OWASP LLM Top 10.
