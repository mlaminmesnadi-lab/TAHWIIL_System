# Phase 0 Reading Notes

## 1. ReAct: Synergizing Reasoning and Acting in Language Models
**Reference:** Yao, S., Zhao, J., Yu, D., et al. (ICLR 2023, `arXiv:2210.03629`).

### Core Problem & Idea
Prior work treated verbal reasoning and action generation separately. **Chain-of-Thought (CoT)** reasons step by step using only internal model weights; because it cannot query the outside world, a single factual mistake propagates into confident hallucination. Conversely, **Act-only** agents call tools directly from observations without maintaining an explicit plan or handling exceptions.

**ReAct** interleaves both in a single closed loop: **`Thought -> Action -> Observation`**. A *Thought* updates the internal plan or interprets unexpected results without changing the environment; an *Action* invokes an external tool or API; an *Observation* returns ground-truth data from the environment before the next *Thought*.

### Key Findings & Limitations
- **Grounded accuracy:** External observations anchor each reasoning step in real data, sharply cutting factual hallucination compared to CoT alone.
- **Auditability & recovery:** Because reasoning traces sit beside tool calls, humans can inspect *why* an action was chosen, and the model can revise its plan when a tool returns an error or empty result.
- **Failure mode:** Smaller or poorly constrained models can fall into repetitive `Thought -> Action` loops if tool outputs are ambiguous—requiring deterministic tool validation and a hard step budget.

### Application in TAHWIL
In `tahwil/agent00.py`, our local `llama3.1` agent runs a native tool-calling ReAct loop at `temperature = 0` capped at `max_steps = 4`. Rather than estimating clinical severity or inventing hospital capacity from prompt text, the agent calls `calculate_NEWS2` and `select_best_hospital`, observes their validated Python `dict` outputs, and synthesizes the clinical SBAR referral summary strictly from observed facts.

---

## 2. Building Effective Agents
**Reference:** Schluntz, E., & Zhang, B. (Anthropic Engineering Blog, December 2024).

### Core Distinction: Workflows vs. Agents
Anthropic separates LLM systems into two categories:
- **Workflows:** Systems where LLMs and tools follow predefined deterministic code paths (prompt chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer).
- **Agents:** Systems where an LLM dynamically directs its own control flow and tool calls over multiple turns to achieve an open-ended goal.

The central engineering rule is **simplicity first**: never delegate fixed, rule-based logic to an autonomous model when plain code is faster, cheaper, and verifiable; reserve agentic loops strictly for tasks whose step sequence cannot be hardcoded in advance (such as open-ended multi-party negotiation).

### Agent-Computer Interface (ACI) & Safety Guardrails
Just as human software relies on clean UI, reliable agents depend on **poka-yoke ("mistake-proof") tool design**:
1. Give the model **only** the tools that belong to its role.
2. Hide internal state and file paths inside tools rather than asking the model to pass databases or paths as arguments.
3. Return consistent structured outputs for both success and failure (`{"status": "not_found"}`), enforce `max_steps` stopping rules, treat external inputs as untrusted data, and pause at **human-in-the-loop gates** before irreversible decisions.

### Application in TAHWIL
TAHWIL directly applies these principles: clinical NEWS2 scoring and input validation run deterministically in Python (`tahwil/functions.py`), `tools_definitions` exposes only `calculate_NEWS2` and `select_best_hospital` while keeping `data/hospitals.json` internal to the tool, peer A2A messages are validated via Pydantic (`tahwil/schemas.py`), and final transfer commitment requires human physician sign-off.

---

## 3. The Contract Net Protocol
**Reference:** Smith, R. G. (*The Contract Net Protocol: High-Level Communication and Control in a Distributed Problem Solver*, IEEE Transactions on Computers, C-29(12), 1104–1113, 1980).

### Core Problem & Architecture
In distributed environments, **no single node possesses an accurate global view** of every peer's real-time capacity, and relying on a central coordinator creates a bottleneck and single point of failure. Smith models task allocation as opportunistic negotiation between two dynamic roles:
- **Manager:** The node holding a task that must be placed and monitoring its completion.
- **Contractor:** Any autonomous peer node capable of evaluating its own local resources and bidding on the task.

### Four-Phase Negotiation Lifecycle
1. **Task Announcement:** The Manager broadcasts (or uses *focused addressing* toward ranked candidates) a specification containing eligibility requirements, task summary, and a **bid expiration time**.
2. **Bidding:** Each Contractor privately checks its own local state and replies with a structured **Bid**—or an explicit **Refusal** when focused addressing is used and no capacity exists.
3. **Awarding / Reservation:** The Manager ranks incoming bids against domain criteria and awards the task to the best Contractor, placing a time-bounded hold.
4. **Confirmation & Timeout Recovery:** Explicit deadlines on announcements and holds ensure that silent nodes, lost capacity, or competing requests never deadlock the Manager; expired steps automatically trigger re-allocation to the next best bidder.

### Application in TAHWIL
Inter-hospital transfer in Algeria matches Smith's setting: bed availability is private to each hospital (`get_available_beds` MCP tool), while only specialties and transit times are public. In `docs/protocol.md`, the Referring Agent acts as **Manager** (`TRANSFER_REQUEST` -> evaluates `OFFER`/`REFUSAL` -> `RESERVATION` -> `CONFIRMATION`), Receiving Hospital Agents act as **Contractors**, and strict timestamps (`response_deadline`, `expires_at`) drive automatic re-routing on refusal or timeout.
