"""
spec.py — SDS document structure constants and source-to-section mapping.
Derived from SDS_GENERATION_SPEC.md (CORPFT-010522 Rev 009 + SDS-1000042 Rev 003).
"""

# Document section definitions
# Each entry: (section_id, heading_text, level, is_table_output)
# level: 1 = top-level, 2 = subsection, 3 = sub-subsection
# is_table_output: True  → generator returns JSON rows (converted to docx table)
#                  False → generator returns prose text
SECTIONS = [
    ("1",       "Purpose",                                              1, False),
    ("2",       "Scope",                                                1, False),
    ("3",       "References",                                           1, True),
    ("4",       "Definitions",                                          1, True),
    ("5",       "Overview",                                             1, False),
    ("6",       "Design",                                               1, False),
    ("6.1",     "Software Components",                                  2, False),
    ("6.2",     "Software Integrations",                                2, False),
    ("6.3",     "Key Features and Functions",                           2, False),
    ("6.3.1",   "Query Routing and Classification",                     3, False),
    ("6.3.2",   "Two-Pass Parallel Execution",                          3, False),
    ("6.3.3",   "Task Agents",                                          3, True),
    ("6.3.4",   "Response Synthesis",                                   3, False),
    ("6.3.5",   "Workflow Agents Summary",                              3, True),
    ("6.3.6",   "Guardrail System",                                     3, False),
    ("6.3.7",   "Exit Gate Decision Logic",                             3, False),
    ("6.3.8",   "State Management",                                     3, True),
    ("6.3.9",   "Tool Implementations",                                 3, True),
    ("6.3.10",  "Conversation Memory",                                  3, False),
    ("6.3.11",  "Audit Trail",                                          3, False),
    ("6.4",     "Design Principles for Ethical and Responsible AI Use", 2, False),
    ("6.5",     "Security and Privacy",                                 2, False),
    ("7",       "Attachments",                                          1, False),
]

# Source-to-section mapping
# Maps section_id → list of file category keys (see ingestion.py for categories)
# Primary sources are listed first; secondary sources follow.
SECTION_SOURCES: dict[str, list[str]] = {
    "1":      ["overview"],
    "2":      ["overview"],
    "3":      ["overview", "dependencies"],
    "4":      ["agents", "models_constants", "overview"],
    "5":      ["overview", "agents"],
    "6":      [],
    "6.1":    ["agents", "models_constants", "overview"],
    "6.2":    ["tools", "models_constants", "dependencies", "overview"],
    "6.3":    [],
    "6.3.1":  ["agents", "models_constants", "bdd_tests"],
    "6.3.2":  ["agents", "models_constants", "bdd_tests"],
    "6.3.3":  ["agents", "tools", "models_constants"],
    "6.3.4":  ["agents", "models_constants"],
    "6.3.5":  ["agents", "models_constants"],
    "6.3.6":  ["guardrails", "models_constants", "bdd_tests"],
    "6.3.7":  ["agents", "guardrails", "models_constants"],
    "6.3.8":  ["agents", "models_constants", "overview"],
    "6.3.9":  ["tools", "agents", "models_constants"],
    "6.3.10": ["agents", "models_constants"],
    "6.3.11": ["audit", "agents"],
    "6.4":    ["guardrails", "models_constants", "overview"],
    "6.5":    ["audit", "guardrails", "models_constants", "overview"],
    "7":      [],  # templated — no LLM call
}

# Table schemas for JSON-output sections
# Maps section_id → list of column header strings (in display order)
TABLE_SCHEMAS: dict[str, list[str]] = {
    "3":     ["Document No.", "Description"],
    "4":     ["Term", "Definition"],
    "6.3.3": ["Task Agent", "Model", "Tools", "Description"],
    "6.3.5": ["Workflow Agent", "Type", "Model", "Function"],
    "6.3.8": ["State Key", "Type", "Scope", "Description"],
    "6.3.9": ["Tool Function", "Category", "Description"],
}

# Formatting constants (CORPFT-010522 Rev 009, Section 3)
FONT_HEADING   = "Arial"
FONT_BODY      = "Times New Roman"
FONT_CODE      = "Courier New"
SIZE_HEADING_1 = 14   # pt
SIZE_HEADING_2 = 12   # pt
SIZE_HEADING_3 = 11   # pt
SIZE_BODY      = 11   # pt

PAGE_WIDTH_CM  = 21.59   # US Letter width
PAGE_HEIGHT_CM = 27.94   # US Letter height
MARGIN_CM      = 2.54    # 1-inch margins

# Standard Dexcom references always included in Section 3
STANDARD_REFERENCES = [
    ("IEC 62304 + AMD1",  "Medical Device Software – Software life cycle processes"),
    ("CORPSOP-040800",    "Software Development Life Cycle Procedure"),
    ("CORPSOP-040500",    "Risk Management Procedure"),
    ("DCP-1000050",       "Dexcom Responsible AI Policy"),
]

# Maximum token budget per section call (conservative; Gemini 2.5 Pro limit = 1M)
# Leaves ~400K tokens for system prompt + model output
TOKEN_BUDGET_PER_SECTION = 600_000
# Approximate characters per token for English/code content
CHARS_PER_TOKEN = 4
