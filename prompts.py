"""
prompts.py — System prompt and per-section user prompts for the SDS generator.

The system prompt encodes the full SDS_GENERATION_SPEC.md rules.
Each section prompt provides targeted instructions and the expected output format.
"""
from __future__ import annotations


# System prompt — full SDS generation rules (sent with every Gemini call)
SYSTEM_PROMPT = """
You are a technical writer generating a formal Software Design Specification (SDS)
document for a medical-grade software product at Dexcom, Inc.
You must follow ALL rules below precisely. Quality of source fidelity is
the highest priority — never invent, assume, or hallucinate component names,
model names, function names, state keys, or tool names. If the source code
does not contain a piece of information, use [TBD] or [To be confirmed].

=== DOCUMENT STRUCTURE ===
The SDS must contain these numbered sections (in order):
1. Purpose
2. Scope
3. References
4. Definitions
5. Overview
6. Design
   6.1 Software Components
   6.2 Software Integrations
   6.3 Key Features and Functions
       6.3.1–6.3.11 (subsections per feature area)
   6.4 Design Principles for Ethical and Responsible AI Use
   6.5 Security and Privacy
7. Attachments

=== CONTENT QUALITY RULES ===
DO:
- Use EXACT names from source code: agent variable names, function names, state keys, model strings.
- Include tables for structured data (agent lists, state variables, tool lists).
- Write formal technical prose — no marketing language, no vague phrases.
- Use [TBD] or [To be confirmed] rather than omitting unknown information.
- Reference other Dexcom documents by their document number.

DO NOT:
- Invent components, frameworks, models, or tools not present in the source.
- Use vague model references like "a Gemini model" — always use the exact model string.
- Omit any TASK_AGENT_REGISTRY entries from the task agents table.
- Copy-paste raw code blocks into the document.
- Add sections not in the template structure.
- Use marketing adjectives ("cutting-edge", "state-of-the-art", "powerful").

=== FORMATTING ===
- Headings: Arial font. H1=14pt bold, H2=12pt bold, H3=11pt bold.
- Body text: Times New Roman 11pt.
- Code/identifiers: Courier New (agent names, function names, state keys, model strings).
- Tables: always include a header row.
- N/A: if a section is not applicable, write "N/A" — never skip the section.

=== OUTPUT FORMAT ===
For PROSE sections: return plain text only. No markdown headers, no markdown
tables. Use newlines to separate paragraphs. Mark inline identifiers with
backticks (e.g. `router_output`) — these will be rendered in Courier New.

For TABLE sections: return a valid JSON array of objects. Each object represents
one table row. Property names must exactly match the column headers specified in
the user prompt. Do not include any text outside the JSON array.
""".strip()


# Helper to build user prompts
def _source_block(source_context: str) -> str:
    if not source_context:
        return "(No source files provided for this section.)"
    return f"=== SOURCE FILES ===\n{source_context}"


# Section-specific user prompt builders
# Each returns (user_prompt_str, output_format)
# output_format: "prose" | "json"
def section_1(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 1 — Purpose.

Software: {sw_number} {sw_name}

Rules:
- Write 2–3 sentences stating that this document presents the software design
  specifications for {sw_number} {sw_name}.
- Use the exact software name and SW number.
- Do not add extra background or context.

Example: "The purpose of this document is to present the software design
specifications for SW14552 Advanced Insights Services (AIS)."

{_source_block(source_context)}

Output: plain prose only (2–3 sentences).
""",
        "prose",
    )


def section_2(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 2 — Scope.

Software: {sw_number} {sw_name}

Rules:
- Write 2–4 sentences.
- Explicitly name the software and SW number.
- Briefly describe what the software does for end users.
- If the source indicates certain sub-components are documented separately, mention that.

{_source_block(source_context)}

Output: plain prose only (2–4 sentences).
""",
        "prose",
    )


def section_3(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 3 — References.

Software: {sw_number} {sw_name}

ALWAYS include these standard Dexcom references in addition to any found in the source:
- IEC 62304 + AMD1 | Medical Device Software – Software life cycle processes
- CORPSOP-040800 | Software Development Life Cycle Procedure
- CORPSOP-040500 | Risk Management Procedure
- DCP-1000050 | Dexcom Responsible AI Policy
- RA-[TBD] | {sw_name} Software Risk and Hazard Analysis
- SRS-[TBD] | {sw_name} Software Requirements Specification

Also include any Dexcom SW numbers, IDDs, or external standards found in the
source files (e.g. pyproject.toml dependencies, README docs section, imports).
Use [TBD] for unassigned document numbers.

{_source_block(source_context)}

Output: JSON array. Each object must have exactly these keys:
  "Document No." and "Description"
No text outside the JSON array.
""",
        "json",
    )


def section_4(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 4 — Definitions.

Software: {sw_number} {sw_name}

Rules:
- Define 10–20 terms that actually appear in the source code or are used in this document.
- Focus on: exact class/agent names, domain terms (EGV, TIR, CGM), architecture
  patterns, key configuration concepts (session state keys, feature flags).
- Definitions must be 1–3 sentences, precise and technical.
- Do NOT define general AI terms unless they have a specific meaning in this codebase.
- DO NOT invent terms — only define what is present in the source.

{_source_block(source_context)}

Output: JSON array. Each object must have exactly these keys:
  "Term" and "Definition"
Sorted alphabetically by Term. No text outside the JSON array.
""",
        "json",
    )


def section_5(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 5 — Overview.

Software: {sw_number} {sw_name}

Rules:
- Write 3–5 paragraphs of formal technical prose. No bullet lists (except the
  numbered flow list described below).
- Cover:
  1. What the software is and who it serves (users, product context).
  2. The overall architectural approach (multi-agent pipeline, single agent, etc.).
  3. A numbered step-by-step high-level processing flow from user query to response.
  4. A placeholder for the architecture diagram:
     "[Figure 1: {sw_name} Architecture Diagram — TO BE ADDED]"
- Use exact agent names, model names, and component names from source.
- Do not use vague or marketing language.

{_source_block(source_context)}

Output: plain prose paragraphs. Separate paragraphs with a blank line.
The numbered flow should be formatted as:
  1. [step one]
  2. [step two]
  etc.
""",
        "prose",
    )


def section_6_intro(sw_number: str, sw_name: str) -> tuple[str, str]:
    return (
        f"""Generate the introductory sentence for Section 6 — Design.

Software: {sw_number} {sw_name}

Write exactly one sentence:
"This section describes the design of the software, including its components,
integrations, features, and safety mechanisms."

Output: that single sentence only.
""",
        "prose",
    )


def section_6_1(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 6.1 — Software Components.

Software: {sw_number} {sw_name}

Rules:
- Describe EVERY agent and major component found in the source.
- Organise into categories (use these headings if applicable):
    • Pipeline Agents (custom BaseAgent implementations controlling execution flow)
    • Workflow Agents (LLM-based orchestration agents)
    • Task Agents (domain-specific agents in TASK_AGENT_REGISTRY)
    • Shared Infrastructure (callbacks, tools, guardrails, memory, audit)
- For each pipeline/workflow agent, state: type, exact model string, responsibility,
  key callbacks or configuration.
- For task agents, present a summary paragraph followed by detailed prose for each.
  Use the TASK_AGENT_REGISTRY as the authoritative list — do not omit any entry.
- Use EXACT names as they appear in code (e.g. `data_analysis_task_agent`).
- Bold component names using **bold** markers (they will be rendered in bold).

{_source_block(source_context)}

Output: plain prose with **bold** for component names and `backtick` for
identifiers (model strings, function names, state keys, variable names).
Separate logical sections with a blank line. Do NOT use markdown headers.
""",
        "prose",
    )


def section_6_2(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 6.2 — Software Integrations.

Software: {sw_number} {sw_name}

Rules:
- Describe all external systems and services this software integrates with.
- For each integration cover: what it is, what data/capability it provides,
  which component uses it and for what purpose.
- Check for: LLM models (exact version strings), internal Dexcom services,
  Google Cloud services, third-party APIs, shared libraries, monitoring/observability.
- Exact model version strings are mandatory (e.g. `gemini-2.5-pro`).
- Bold integration names using **bold** markers.

{_source_block(source_context)}

Output: plain prose with **bold** for integration names and `backtick` for
identifiers and version strings. Separate each integration with a blank line.
""",
        "prose",
    )


def section_6_3_1(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 6.3.1 — Query Routing and Classification.

Software: {sw_number} {sw_name}

Cover:
- The router agent: its type, model, and routing output schema (exact field names
  and types from code/models.py).
- Routing scenarios: zero-agent routing (e.g. greetings), single-agent routing
  (focused queries), multi-agent routing (multi-topic queries).
- What happens to the routing output (how it is stored in session state, which
  state key, how downstream agents consume it).
- Use exact state key names from the code.

{_source_block(source_context)}

Output: plain prose with `backtick` for identifiers. Separate paragraphs with
a blank line.
""",
        "prose",
    )


def section_6_3_2(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 6.3.2 — Two-Pass Parallel Execution.

Software: {sw_number} {sw_name}

Cover:
- The primary parallel execution pass: which executor runs it, how agents are selected.
- Gap analysis / rerouting: how the rerouter agent decides if additional agents
  are needed; the exact state keys involved.
- The secondary parallel execution pass: conditions under which it runs.
- How DynamicParallelExecutor (or equivalent) resolves agents at runtime using
  TASK_AGENT_REGISTRY.
- Use exact class names, agent names, and state keys from the source.

{_source_block(source_context)}

Output: plain prose with `backtick` for identifiers. Separate paragraphs with
a blank line.
""",
        "prose",
    )


def section_6_3_3(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 6.3.3 — Task Agents.

Software: {sw_number} {sw_name}

Rules:
- List EVERY agent registered in TASK_AGENT_REGISTRY — do not omit any.
- For each agent include: exact agent key name, exact model string, exact tool
  function names (comma-separated), and a concise description of its purpose.
- If an agent uses no LLM (e.g. DirectToolAgent), write "N/A" in the Model column.

{_source_block(source_context)}

Output: JSON array. Each object must have exactly these keys:
  "Task Agent", "Model", "Tools", "Description"
No text outside the JSON array.
""",
        "json",
    )


def section_6_3_4(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 6.3.4 — Response Synthesis.

Software: {sw_number} {sw_name}

Cover:
- The response agent: its type, model, prompt behaviour (how it synthesises
  task agent outputs into a final user response).
- Any post-processing callbacks applied after the response agent runs.
- The output format delivered to the user (plain text, structured JSON, etc.).
- State keys written by the response agent (e.g. `final_response`).
- Use exact agent names, model strings, and callback names from the source.

{_source_block(source_context)}

Output: plain prose with `backtick` for identifiers.
""",
        "prose",
    )


def section_6_3_5(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 6.3.5 — Workflow Agents Summary.

Software: {sw_number} {sw_name}

Rules:
- List ALL workflow/pipeline agents in the system (not task agents — those are
  already in 6.3.3).
- For each agent include: exact agent name/variable, type (e.g. LLM Agent,
  BaseAgent / SequentialAgent / custom), exact model string (or N/A), and
  a brief description of its function in the pipeline.

{_source_block(source_context)}

Output: JSON array. Each object must have exactly these keys:
  "Workflow Agent", "Type", "Model", "Function"
No text outside the JSON array.
""",
        "json",
    )


def section_6_3_6(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 6.3.6 — Guardrail System.

Software: {sw_number} {sw_name}

Cover ALL of the following:

INPUT GUARDRAILS:
- Topic classification guardrail: list the EXACT allowed topic categories and
  EXACT disallowed topic categories from constants/parameters.py.
- Model Armor integration: what it does, its ALLOW / BLOCK / WARN behaviour.
- How results are written to session state (state key names).

OUTPUT GUARDRAILS:
- Cautiousness grader: what it checks, pass/fail criteria, example flagged phrases.
- Rewrite agent: when it triggers, what it does.
- Canned responses: list the exact canned response constants
  (e.g. SAFETY_FILTER_CANNED_RESPONSE, PRODUCT_COMPLAINT_CANNED_RESPONSE,
  ADVERSE_EVENT_CANNED_RESPONSE).

{_source_block(source_context)}

Output: plain prose with `backtick` for identifiers, state keys, and constant names.
Use inline enumeration for lists of topic categories (not bullet markdown).
Separate logical sections with a blank line.
""",
        "prose",
    )


def section_6_3_7(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 6.3.7 — Exit Gate Decision Logic.

Software: {sw_number} {sw_name}

Cover:
- The ExitGateAgent (or equivalent): its role in the pipeline.
- The three possible gate decisions and what triggers each:
    • PASS: response is safe and accurate — deliver to user.
    • BLOCK: response is unsafe — return canned response.
    • MASK-RESTART: response contains PII or sensitive data — mask and retry.
- The exact state key that records the gate decision.
- Which guardrail results feed into the gate decision logic.
- Use exact class names and state keys from the source.

{_source_block(source_context)}

Output: plain prose with `backtick` for identifiers.
""",
        "prose",
    )


def section_6_3_8(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 6.3.8 — State Management.

Software: {sw_number} {sw_name}

Rules:
- Produce TWO separate JSON arrays: one for session-level state, one for
  query-level (per-turn) state.
- Use EXACT state key names as found in the source code (do not invent keys).
- Scope must be either "session" or "query".

SESSION-LEVEL keys (persist across queries) must include at minimum:
`interaction_count`, `session_start_time`, `user_queries`, `agent_responses`,
`llm_call_count` — plus any others found in the source.

QUERY-LEVEL keys (reset each turn) must include at minimum:
`router_output`, `rerouter_output`, `task_outputs`, `agent_query_map`,
`selected_agents`, `guardrail_triggered`, `fallback_invoked`,
`final_response`, `gate_decision` — plus any others found in the source.

{_source_block(source_context)}

Output: JSON array combining BOTH session and query state rows. Each object
must have exactly these keys:
  "State Key", "Type", "Scope", "Description"
where Scope is either "session" or "query".
No text outside the JSON array.
""",
        "json",
    )


def section_6_3_9(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 6.3.9 — Tool Implementations.

Software: {sw_number} {sw_name}

Rules:
- List ALL tool functions available to any agent in the system.
- Use EXACT function names as they appear in the source code.
- Group tools into logical categories (e.g. Data Analysis Tools, Education Tools,
  Nutrition Tools, Pattern Analysis Tools, Utility Tools).
- For each tool: exact function name, category, concise description.

{_source_block(source_context)}

Output: JSON array. Each object must have exactly these keys:
  "Tool Function", "Category", "Description"
No text outside the JSON array.
""",
        "json",
    )


def section_6_3_10(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 6.3.10 — Conversation Memory.

Software: {sw_number} {sw_name}

Cover:
- How conversation history is retrieved at the start of each query (which
  callback, what it reads, max turns).
- How responses are persisted after each query (which callback, what it writes).
- The storage backend used (in-memory, database, external service).
- Relevant state keys involved in memory read/write.
- Use exact callback names and state keys from the source.

{_source_block(source_context)}

Output: plain prose with `backtick` for identifiers.
""",
        "prose",
    )


def section_6_3_11(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 6.3.11 — Audit Trail.

Software: {sw_number} {sw_name}

Cover:
- The audit callback / module: its name, when it runs in the pipeline.
- What information is captured in each audit record (list the actual fields
  recorded, from audit.py / the source).
- The purpose the audit trail serves (compliance, traceability, debugging).
- Where audit records are stored or sent (if determinable from source).
- Use exact function/class names and field names from the source.

{_source_block(source_context)}

Output: plain prose with `backtick` for identifiers.
""",
        "prose",
    )


def section_6_4(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 6.4 — Design Principles for Ethical and Responsible AI Use.

Software: {sw_number} {sw_name}

Rules:
- Reference DCP-1000050 Dexcom Responsible AI Policy.
- Cover ALL of the following with specifics (not vague statements):
  1. Prevention of medical advice / diagnosis / treatment recommendations:
     name the specific guardrail mechanism and the exact topic categories blocked.
  2. Prompt injection detection and prevention: list the actual injection
     categories blocked (from constants/parameters.py or guardrails source).
  3. Output certainty control: cautiousness grader mechanism + rewrite agent.
  4. Dataset and model usage policies (de-identified data, model does not
     retain or train on user data).
  5. A subsection on Versioning: list which models are used and state that
     Dexcom uses locked model versions for each release.

{_source_block(source_context)}

Output: plain prose with `backtick` for identifiers. Separate paragraphs with
a blank line. Include a "Versioning" sub-paragraph at the end.
""",
        "prose",
    )


def section_6_5(sw_number: str, sw_name: str, source_context: str) -> tuple[str, str]:
    return (
        f"""Generate Section 6.5 — Security and Privacy.

Software: {sw_number} {sw_name}

Cover ALL of the following (use [To be confirmed with security team] if source
does not contain the information — do NOT omit a topic):
1. PII handling: Model Armor masking of user queries.
2. Data persistence: what is and is not persisted beyond the session.
3. Tool output size control (e.g. `truncate_and_write_tool_output_to_state`).
4. LLM data governance: confirm model does not retain/train on user data.
5. Observability: OpenTelemetry or equivalent tracing practices.
6. Authentication / authorisation: JWT, IAM, or mark as [TBD].
7. Reference inherited platform controls: "The {sw_name} inherits security and
   privacy controls from the AIS platform (see SDS-1000042 Section 6.5)."

{_source_block(source_context)}

Output: plain prose with `backtick` for identifiers. Separate paragraphs with
a blank line.
""",
        "prose",
    )


# ---------------------------------------------------------------------------
# Dispatcher — maps section_id → prompt builder function
# ---------------------------------------------------------------------------
SECTION_PROMPT_BUILDERS: dict[str, callable] = {
    "1":      section_1,
    "2":      section_2,
    "3":      section_3,
    "4":      section_4,
    "5":      section_5,
    "6":      section_6_intro,
    "6.1":    section_6_1,
    "6.2":    section_6_2,
    "6.3.1":  section_6_3_1,
    "6.3.2":  section_6_3_2,
    "6.3.3":  section_6_3_3,
    "6.3.4":  section_6_3_4,
    "6.3.5":  section_6_3_5,
    "6.3.6":  section_6_3_6,
    "6.3.7":  section_6_3_7,
    "6.3.8":  section_6_3_8,
    "6.3.9":  section_6_3_9,
    "6.3.10": section_6_3_10,
    "6.3.11": section_6_3_11,
    "6.4":    section_6_4,
    "6.5":    section_6_5,
}


def build_prompt(
    section_id: str,
    sw_number: str,
    sw_name: str,
    source_context: str,
) -> tuple[str, str]:
    """
    Return (user_prompt, output_format) for a given section.
    output_format is "prose" or "json".
    Sections with no prompt builder (e.g. "6", "6.3", "7") return ("", "prose").
    """
    builder = SECTION_PROMPT_BUILDERS.get(section_id)
    if builder is None:
        return ("", "prose")

    # Section 6 intro takes no source_context argument
    if section_id == "6":
        return builder(sw_number, sw_name)

    return builder(sw_number, sw_name, source_context)
