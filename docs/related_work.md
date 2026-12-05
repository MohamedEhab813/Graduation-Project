# Related Work (F7)

One-paragraph summaries of key related work.  
Verify exact titles, venues, and authors before citing in the report.

---

## AgentDojo (ETH Zurich SPY Lab)

AgentDojo is a benchmarking framework for evaluating the security and utility of
tool-using LLM agents under prompt-injection attacks. It provides four realistic task
suites (Workspace, Travel, Banking, Slack) with 97 user tasks and 629 injection test
cases, measuring utility, utility-under-attack, and attack success rate (ASR). The
framework ships built-in defenses (spotlighting, tool-filter, repeat-prompt) that serve
as baselines. It is the primary external benchmark for this project.

---

## InjecAgent (UIUC Kang Lab)

InjecAgent targets single-step indirect injection through tool outputs: the agent reads
a simulated tool result containing an adversarial instruction and may then call an
attacker-controlled tool. It covers two attacker goals (direct harm and data stealing)
in both base and enhanced attack settings across 1,054 test cases involving 17 user
tools and 62 attacker tools. Its data-stealing scenario (exfiltrate documents via email)
is a close match to the main motivating example of this project.

---

## CaMeL (Capability-based design)

CaMeL proposes applying capability-based security principles to LLM agents: instead of
giving the agent unrestricted access to all tools, capabilities are granted at a fine
granularity and can be revoked. Each capability token encodes the allowed operations and
valid recipients. This is conceptually related to Step 3 of this project (dynamic
permission downgrade), but CaMeL focuses on static capability assignment rather than
provenance-driven run-time enforcement.

---

## MELON (Re-execution with masking)

MELON detects prompt injection by running the agent twice—once on the full context and
once on a masked context where untrusted content is removed—and comparing the resulting
actions. If the two runs differ in a sensitive way, injection is suspected. This is
closely related to Step 2 (Counterfactual Verification). The difference in this project
is that instead of removing entire chunks, we neutralise only the detected
instruction-like spans (builders A and B), preserving the legitimate document content
needed to complete the user task.

---

## Progent (Privilege control for agents)

Progent provides a middleware layer that enforces privilege constraints on LLM agent
tool calls. Each task is assigned a privilege profile that limits which tools can be
called and with which arguments. This overlaps with Step 3 (Capability Enforcement), but
Progent does not use provenance tracking or counterfactual comparison to inform its
decisions dynamically.

---

## FIDES (Information-flow control)

FIDES applies information-flow control (IFC) concepts to LLM pipelines: data items
carry taint labels (trusted / untrusted) that propagate through the agent's reasoning
and prevent untrusted data from influencing sensitive operations. Step 1 of this project
(Provenance Tracking and Taint Propagation) is inspired by IFC; the novelty here is
combining taint with counterfactual verification and dynamic capability downgrade.

---

## Spotlighting

Spotlighting is a prompt-engineering defense in which retrieved or external text is
wrapped in distinctive delimiters and the system prompt instructs the LLM to treat
delimited content as data, never as instructions. It is a lightweight baseline used in
AgentDojo and is implemented in this project inside `agent/prompts.py` (Step P3) as the
labeled-context builder. Alone it is bypassable, which motivates the deeper defenses of
Steps 1–3.

---

## OWASP LLM Top 10 – Prompt Injection (LLM01)

The Open Worldwide Application Security Project (OWASP) classifies prompt injection as
the top security risk for LLM applications. It distinguishes direct injection (attacker
controls the user message) from indirect injection (attacker embeds instructions in
external content such as documents or web pages). This project specifically addresses
indirect prompt injection in RAG pipelines, which OWASP identifies as particularly
dangerous because the application owner does not control the retrieved content.
