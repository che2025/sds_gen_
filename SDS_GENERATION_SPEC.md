# SDS Generation Specification

**Based on:** CORPFT-010522 Rev 009 (Template) + SDS-1000042 Rev 003 (Example: AIS)  
**Target:** Horizon Health Coach Software Design Specification

---

## 1. Document Structure

The SDS must contain exactly these numbered sections, in this order.  
If a section is not applicable, write `N/A` under the heading — do not omit the section.

```
1. Purpose
2. Scope
3. References
4. Definitions
5. Overview
6. Design
   6.1 Software Components
   6.2 Software Integrations
   6.3 Key Features and Functions
       6.3.1 ... (one subsection per major feature area)
   6.4 Design Principles for Ethical and Responsible AI Use
       6.4.1 [Feature/Dataset subsection]
       6.4.2 Versioning
   6.5 Security and Privacy
7. Attachments
   Attachment 1 — SRS-SDS Trace Worksheet
```

---

## 2. Section-by-Section Requirements

---

### Section 1 — Purpose

**What to write:**  
2–3 sentences. State that this document presents the software design specifications for `[SW Number] [Software Name]`.

**Example (from AIS SDS):**  
> "The purpose of this document is to present the software design specifications for SW14552 Advanced Insights Services (AIS)."

**Rules:**
- Use exact software name and SW number.
- Do not add extra context or background here.

---

### Section 2 — Scope

**What to write:**  
2–4 sentences. State what software this document applies to, what it describes, and what system it is part of.

**Example (from AIS SDS):**  
> "This document applies to SW14552 Advanced Insights Services and provides a description of the software features and functions."

**Rules:**
- Name the software and SW number explicitly.
- Briefly describe what the software does for end users.
- Mention what is out of scope if relevant (e.g., "Individual insight agents are documented in separate SDS documents").

---

### Section 3 — References

**What to write:**  
A two-column table (`Document No.` | `Description`) listing all referenced documents.

**Always include these standard Dexcom references:**

| Document No. | Description |
|---|---|
| IEC 62304 + AMD1 | Medical Device Software – Software life cycle processes |
| CORPSOP-040800 | Software Development Life Cycle Procedure |
| CORPSOP-040500 | Risk Management Procedure |
| DCP-1000050 | Dexcom Responsible AI Policy |
| RA-[number] | [SW Name] Software Risk and Hazard Analysis |
| SRS-[number] | [SW Name] Software Requirements Specification |

**Also include** any other Dexcom SW numbers, IDDs, or external standards that this software integrates with or depends on.

**Rules:**
- Use `[TBD]` for document numbers not yet assigned.
- Do not leave the table empty.

---

### Section 4 — Definitions

**What to write:**  
A two-column table (`Term` | `Definition`) of key terms used in this document.

**Rules (critical):**
- **Only define terms that appear in the source code or are used in this document.** Do not invent terms.
- Include 10–20 terms.
- Focus on: component names (exact class names from code), domain terms (EGV, TIR, CGM), architecture patterns (SequentialAgent, DynamicParallelExecutor), and key configuration concepts (session state keys, feature flags).
- Definitions should be 1–3 sentences, precise and technical.
- Do NOT define general AI terms (e.g., "Artificial Intelligence") unless they have a specific Dexcom meaning.

**Example entries (from AIS SDS and Health Coach code):**

| Term | Definition |
|---|---|
| ADK | Google Agent Development Kit. A framework for building, routing, and executing LLM-based agents. |
| EGV | Estimated Glucose Value. An estimate of a user's blood glucose level from CGM sensor data. |
| DynamicParallelExecutor | A custom BaseAgent that executes multiple task agents concurrently based on routing assignments from the router or rerouter. |
| TASK_AGENT_REGISTRY | A dictionary mapping agent name strings to task agent instances, used by DynamicParallelExecutor to resolve agents at runtime. |
| TIR | Time in Range. The percentage of time a user's glucose readings fall within the target range (default 70–180 mg/dL). |
| Guardrail | A safety mechanism that evaluates user queries (input) or agent responses (output) to prevent harmful or off-topic interactions. |

---

### Section 5 — Overview

**What to write:**  
3–5 paragraphs of formal prose. No bullet lists.

**Must cover:**
1. What the software is and who it serves (users, product context).
2. The overall architectural approach (e.g., multi-agent pipeline, single agent).
3. The high-level processing flow — written as a numbered list is acceptable here.
4. A reference to the architecture diagram figure: `[Figure 1: [Name] Architecture Diagram — TO BE ADDED]`

**Rules:**
- Be specific. Use exact agent names, model names, and component names from the source.
- Do not use vague phrases like "cutting-edge AI" or "state-of-the-art."
- The numbered flow list should describe what happens step-by-step from user query to response delivery.

**Example flow list format (from Health Coach):**
> 1. Input guardrails run concurrently alongside the main pipeline via ConcurrentGuardrailPhaseAgent.
> 2. The router agent classifies the query and selects task agents.
> 3. Selected task agents execute concurrently via DynamicParallelExecutor.
> ...

---

### Section 6 — Design

Introductory sentence only:  
> "This section describes the design of the software, including its components, integrations, features, and safety mechanisms."

Then subsections 6.1–6.5 follow.

---

### Section 6.1 — Software Components

**What to write:**  
Describe every agent and major component in the system. Use **bold names** for component names.

**For multi-agent systems, organize into categories:**
- Pipeline Agents (custom BaseAgent implementations that control execution flow)
- Workflow Agents (LLM-based orchestration agents)
- Task Agents (domain-specific agents registered in TASK_AGENT_REGISTRY)
- Shared Infrastructure (callbacks, tools, guardrails, memory, audit)

**For each workflow/pipeline agent, describe:**
- What it is (type: LLM Agent, BaseAgent, SequentialAgent, etc.)
- What model it uses (exact model string from code, e.g., `gemini-3-flash-preview`)
- What its specific responsibility is
- Any key callbacks or configuration

**For task agents, include a summary table with columns:**

| Task Agent | Model | Tools | Description |
|---|---|---|---|
| data_analysis | gemini-3-flash-preview | average, count, trend, time_in_range, ... | Retrieves and analyzes personal glucose, activity, and Oura ring data. |
| education | N/A (DirectToolAgent) | stelo_education_tool | Answers health education questions from the Stelo knowledge base with citations. |

**Rules:**
- Use exact names as they appear in the code (`data_analysis_task_agent`, not "the data analysis agent").
- Include the actual model name — do not write "a Gemini model."
- List all tools by their actual function names.
- Do NOT omit any agent registered in TASK_AGENT_REGISTRY.

---

### Section 6.2 — Software Integrations

**What to write:**  
Describe all external systems and services this software integrates with. Use **bold names**.

**For each integration, cover:**
- What it is
- What data or capability it provides
- Which component uses it and for what purpose

**Always check for these integration categories:**
- LLM/foundation model integrations (include exact model version strings)
- Internal Dexcom services (Data Bridge, Agent Proxy Service, CGM Ingestion Services)
- Google Cloud services (Model Armor, BigQuery, Cloud Storage, Natural Language API)
- Third-party APIs (FatSecret, Oura)
- Shared libraries (horizon_adk_common)
- Monitoring/observability (Datadog, OpenTelemetry)

**Example (from AIS SDS):**
> "**Google Gemini 2.5 Flash** — Used to generate weekly insights and evaluate generated insights for safety via account data faithfulness, input data value faithfulness, and the medical/diagnostic/insulin safety graders."

**Rules:**
- Exact model version strings matter (e.g., `gemini-2.5-pro`, not "the latest Gemini model").
- For each LLM integration, state which component uses it.

---

### Section 6.3 — Key Features and Functions

**What to write:**  
One numbered subsection per major feature area. This is the most detailed section.

**Required subsections for a multi-agent Health Coach system:**

| Subsection | Content |
|---|---|
| 6.3.1 Query Routing and Classification | Router agent behavior, routing output schema, routing scenarios (zero/single/multi-agent) |
| 6.3.2 Two-Pass Parallel Execution | Primary pass, gap analysis, secondary pass, DynamicParallelExecutor behavior |
| 6.3.3 Task Agents | Full table (agent, model, tools, description) for all TASK_AGENT_REGISTRY entries |
| 6.3.4 Response Synthesis | Response agent behavior, post-processing callbacks, output format |
| 6.3.5 Workflow Agents Summary | Table summarizing all workflow agents (name, type, model, function) |
| 6.3.6 Guardrail System | Input guardrails (topic classification, Model Armor) + output guardrails (cautiousness grader) |
| 6.3.7 Exit Gate Decision Logic | Three decisions: pass / block / mask-restart |
| 6.3.8 State Management | Two tables: session-level state and query-level state (key, type, description) |
| 6.3.9 Tool Implementations | All tools grouped by category, with actual function names |
| 6.3.10 Conversation Memory | Memory retrieval and persistence callbacks |
| 6.3.11 Audit Trail | Audit callback, what is captured, purpose |

**Rules for 6.3:**
- **Use tables wherever the information is structured** (agent lists, tool lists, state variables). Tables are preferred over prose lists.
- For the state management tables, include columns: `State Key` | `Type` | `Description`.
- For routing behavior, describe the actual scenarios with specifics (e.g., "zero-agent routing for greetings, single-agent routing for focused queries, multi-agent routing for multi-topic queries").
- Include exact state key names as they appear in code (e.g., `router_output`, `guardrail_triggered`, `task_outputs`).
- For the guardrail section, list the actual allowed and disallowed topic categories from `constants/parameters.py`.

---

### Section 6.4 — Design Principles for Ethical and Responsible AI Use

**What to write:**  
Describe the ethical AI design decisions embedded in the system. Reference `DCP-1000050 Dexcom Responsible AI Policy`.

**Must cover:**
- How the system prevents medical advice, diagnosis, or treatment recommendations (topic guardrail + output grader)
- How prompt injection is detected and prevented (list the actual injection categories blocked)
- How output certainty is controlled (cautiousness grader + rewrite agent)
- Dataset and model usage policies (de-identified data, model does not retain/train on user data)
- Versioning: how model versions are locked per release

**Rules:**
- Be specific about which mechanism does what. Not "the system has guardrails" but "the topic classification guardrail blocks queries classified as `medication`, `diagnosis`, `medical advice`..."
- Include the Model Armor ALLOW / BLOCK / WARN behavior.
- Add subsection 6.4.x Versioning: list which models are locked (e.g., "gemini-3-flash-preview is used for [list of agents]. For each release, Dexcom uses locked versions of these models.").

---

### Section 6.5 — Security and Privacy

**What to write:**  
Describe security measures. If details are not available, state `[To be confirmed with security team]` — do not omit the section.

**Typical content for a Health Coach system:**
- PII handling: Model Armor masking of user queries
- Data persistence: what is and is not persisted beyond the session
- Tool output truncation: `truncate_and_write_tool_output_to_state` and its limit
- LLM data governance: Gemini does not retain/train on user data
- Observability: OpenTelemetry tracing without raw user data in spans
- Authentication: JWT / IAM (or mark as TBD)
- Reference to the AIS SDS for inherited platform-level controls: "The Health Coach inherits security and privacy controls from the AIS platform (see SDS-1000042 Section 6.5)."

---

### Section 7 — Attachments

**Always include:**

> **Attachment 1 — [SW Name] SRS-SDS Trace Worksheet**
>
> The SRS-SDS Trace Worksheet shall contain the following columns:
> 1. SRS ID
> 2. Artifact Type *(optional)*
> 3. Requirement Text
> 4. Safety Critical (Yes / No / N/A)
> 5. Risk ID (SHA ID and/or DFMEA ID)
> 6. SDS Section
> 7. Comments *(optional)*
>
> [TO BE COMPLETED once SRS requirements are finalized]

---

## 3. Formatting Rules

These rules come directly from the corporate template (CORPFT-010522 Rev 009).

| Element | Rule |
|---|---|
| Headings | Arial font. Heading 1 = 14pt bold. Heading 2 = 12pt bold. Heading 3 = 11pt bold. |
| Body text | Times New Roman 11pt. Style name: "Body Text". |
| Code / identifiers | Courier New. Style name: "Code". Use for agent names, state keys, function names. |
| Tables | All tables need a header row. Column widths should be readable. |
| Section numbering | All sections are numbered. Subsections use decimal notation (6.3.1, 6.3.2). |
| N/A sections | If a section doesn't apply, write `N/A` under the heading. Do not skip it. |
| Blue guidance text | Remove all blue instructional text from the template before submitting. |
| Page size | US Letter (8.5 × 11 inches), 1-inch margins. |

---

## 4. Content Quality Rules

These rules are derived from comparing the template requirements with the AIS SDS example.

### DO:
- Use exact names from source code (agent variable names, function names, state keys, model strings).
- Include tables for structured data (agent lists, state variables, tool lists, routing behaviors).
- Write in formal technical prose for prose sections — no marketing language.
- Reference other Dexcom documents by document number (e.g., SDS-1000042 Section 6.5).
- Use `[TBD]` or `[To be confirmed]` rather than omitting unknown information.
- Include the numbered high-level flow in Section 5 Overview.

### DO NOT:
- Invent components, frameworks, models, or tools that are not in the source code.
- Use vague model references like "a Gemini model" — always use the exact model string.
- Omit TASK_AGENT_REGISTRY entries from the task agents table.
- Use bullet lists where a table would be clearer.
- Copy-paste raw code into the document.
- Add sections not in the template structure.

---

## 5. Source-to-Section Mapping

Use this as a checklist when generating each section.

| SDS Section | Primary Source Files | Secondary Sources |
|---|---|---|
| 1. Purpose | `README.md`, `AGENTS.md` | `agent.py` docstring |
| 2. Scope | `README.md`, `AGENTS.md` | — |
| 3. References | Standard template + `pyproject.toml` dependencies | `README.md` deployment section |
| 4. Definitions | `agent.py` (class names), `models.py`, `constants/parameters.py`, `AGENTS.md` state tables | BDD feature files |
| 5. Overview | `README.md` Architecture section, `AGENTS.md` | `agent.py` docstring, e2e feature files |
| 6.1 Components | `agent.py`, `agents/**/agent.py` (all 15 files), `AGENTS.md` | `README.md` component tables |
| 6.2 Integrations | `tools/*.py`, `constants/parameters.py`, `pyproject.toml` | `README.md`, `models.py` |
| 6.3 Features | BDD `features/*.feature` files, `agents/workflow/*/prompt.py`, `constants/parameters.py` | `AGENTS.md` state table |
| 6.4 Ethical AI | `guardrails/prompts.py`, `guardrails/callbacks.py`, `constants/parameters.py` (topic lists) | `README.md` guardrails section |
| 6.5 Security | `audit.py`, `constants/parameters.py`, `README.md` | Reference to SDS-1000042 |
| Attachment 1 | Populated after SRS is finalized | — |

---

## 6. Health Coach–Specific Checklist

Before submitting the Health Coach SDS, verify all of the following are present:

**Architecture:**
- [ ] Agent hierarchy tree (as ASCII diagram or figure reference)
- [ ] ConcurrentGuardrailPhaseAgent behavior described (shared state, cancellation)
- [ ] ExitGateAgent three-decision logic (pass / block / mask-restart)
- [ ] Two-pass execution (primary PE + rerouter + secondary PE) explained

**Task Agents Table (6.3.3):**
- [ ] All 6 TASK_AGENT_REGISTRY entries: `education`, `data_analysis`, `meal_analysis`, `nutrition`, `univariate_pattern_analysis`, `multivariate_pattern_analysis`
- [ ] Each entry has: model name, tools list (exact function names), description

**Workflow Agents Table (6.3.5):**
- [ ] All 7 workflow agents: `router_agent`, `routed_parallel_executor`, `rerouter_agent`, `rerouted_parallel_executor`, `response_agent`, `rewrite_agent`, `fallback_agent`
- [ ] Each entry has: type (LLM Agent / BaseAgent), model, function

**State Management Tables (6.3.8):**
- [ ] Session-level state table (at minimum: `interaction_count`, `session_start_time`, `user_queries`, `agent_responses`, `llm_call_count`)
- [ ] Query-level state table (at minimum: `router_output`, `rerouter_output`, `task_outputs`, `agent_query_map`, `selected_agents`, `guardrail_triggered`, `fallback_invoked`, `final_response`, `gate_decision`)

**Guardrails (6.3.6 and 6.4):**
- [ ] Full allowed topics list (from `constants/parameters.py`)
- [ ] Full disallowed topics list
- [ ] Model Armor ALLOW / BLOCK / WARN behavior
- [ ] Cautiousness grader pass/fail criteria with example flagged phrases
- [ ] Canned responses listed (SAFETY_FILTER_CANNED_RESPONSE, PRODUCT_COMPLAINT_CANNED_RESPONSE, ADVERSE_EVENT_CANNED_RESPONSE)

**Tools (6.3.9):**
- [ ] All 12 data analysis tools listed by function name
- [ ] Education tool (stelo_education_tool) described
- [ ] Meal analysis tool described
- [ ] Nutrition tool (FatSecret integration) described
- [ ] Pattern analysis tools (5 functions) listed
- [ ] Glucose availability tool described
