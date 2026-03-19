"""
generator.py — Call Gemini 2.5 Pro (via Vertex AI) to generate SDS sections.

Credentials are resolved from environment variables (or a .env file):
  GOOGLE_CLOUD_PROJECT      — GCP project id (e.g. dp-experimental)
  GOOGLE_CLOUD_LOCATION     — region (e.g. us-central1)
  GOOGLE_GENAI_USE_VERTEXAI — set to "true" to use Vertex AI backend

For prose sections: returns a plain text string.
For table sections: returns a list of dicts (one per table row).
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass

from google import genai
from google.genai import types

from context_builder import build_all_contexts
from ingestion import RepoContents
from prompts import SYSTEM_PROMPT, build_prompt
from spec import SECTIONS, TABLE_SCHEMAS

# Default model; can be overridden via GEMINI_MODEL env var
_DEFAULT_MODEL = "gemini-2.5-pro"


# Data types
@dataclass
class SectionResult:
    section_id: str
    heading: str
    level: int
    is_table: bool
    prose: str | None          # set when is_table=False
    rows: list[dict] | None    # set when is_table=True
    columns: list[str] | None  # column headers, set when is_table=True


# Vertex AI client initialization
def _init_client(project: str | None, location: str | None) -> genai.Client:
    """
    Build a google-genai Client configured for Vertex AI.

    Resolution order for project / location:
      1. explicit arguments (from CLI --project / --location)
      2. GOOGLE_CLOUD_PROJECT / GOOGLE_CLOUD_LOCATION env vars
      3. defaults ("" / "us-central1")
    """
    use_vertex = os.environ.get("GOOGLE_GENAI_USE_VERTEXAI", "true").lower() == "true"
    resolved_project  = project  or os.environ.get("GOOGLE_CLOUD_PROJECT", "")
    resolved_location = location or os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")

    if not resolved_project:
        raise ValueError(
            "GCP project not set. Provide --project or set $GOOGLE_CLOUD_PROJECT."
        )

    return genai.Client(
        vertexai=use_vertex,
        project=resolved_project,
        location=resolved_location,
    )


# JSON extraction helper (handles models that wrap JSON in markdown fences)
def _extract_json(text: str) -> str:
    """Strip markdown code fences if present, returning raw JSON string."""
    text = text.strip()
    # Match ```json ... ``` or ``` ... ```
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence_match:
        return fence_match.group(1).strip()
    return text


def _parse_table_response(raw: str, section_id: str) -> list[dict]:
    """Parse a JSON array response; raise ValueError with context on failure."""
    cleaned = _extract_json(raw)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Section {section_id}: LLM returned invalid JSON.\n"
            f"Error: {exc}\nRaw output (first 500 chars):\n{raw[:500]}"
        ) from exc
    if not isinstance(data, list):
        raise ValueError(
            f"Section {section_id}: expected JSON array, got {type(data).__name__}."
        )
    return data


# Static / templated sections (no LLM call needed)
def _generate_static(
    section_id: str,
    heading: str,
    level: int,
    sw_name: str,
) -> SectionResult:
    """Return hardcoded content for sections that don't need LLM generation."""
    if section_id == "6.3":
        return SectionResult(
            section_id=section_id,
            heading=heading,
            level=level,
            is_table=False,
            prose=(
                "This section describes the key features and functions of the software, "
                "including query routing, parallel execution, task agents, response synthesis, "
                "guardrails, state management, tool implementations, conversation memory, "
                "and audit trail."
            ),
            rows=None,
            columns=None,
        )

    if section_id == "7":
        prose = (
            f"Attachment 1 — {sw_name} SRS-SDS Trace Worksheet\n\n"
            "The SRS-SDS Trace Worksheet shall contain the following columns:\n"
            "1. SRS ID\n"
            "2. Artifact Type (optional)\n"
            "3. Requirement Text\n"
            "4. Safety Critical (Yes / No / N/A)\n"
            "5. Risk ID (SHA ID and/or DFMEA ID)\n"
            "6. SDS Section\n"
            "7. Comments (optional)\n\n"
            "[TO BE COMPLETED once SRS requirements are finalized]"
        )
        return SectionResult(
            section_id=section_id,
            heading=heading,
            level=level,
            is_table=False,
            prose=prose,
            rows=None,
            columns=None,
        )

    # Generic empty-context sections (6 intro is handled via LLM with empty context)
    return SectionResult(
        section_id=section_id,
        heading=heading,
        level=level,
        is_table=False,
        prose="N/A",
        rows=None,
        columns=None,
    )


# Core generation function
_STATIC_SECTIONS = {"6.3", "7"}


def generate_section(
    section_id: str,
    heading: str,
    level: int,
    is_table: bool,
    sw_number: str,
    sw_name: str,
    source_context: str,
    client: genai.Client,
    model_name: str = _DEFAULT_MODEL,
    verbose: bool = True,
) -> SectionResult:
    """Generate content for a single SDS section."""

    if section_id in _STATIC_SECTIONS:
        return _generate_static(section_id, heading, level, sw_name)

    user_prompt, output_format = build_prompt(
        section_id, sw_number, sw_name, source_context
    )

    # Sections with no prompt builder → static N/A
    if not user_prompt:
        return _generate_static(section_id, heading, level, sw_name)

    if verbose:
        print(f"[generator] Generating section {section_id}: {heading} ...", flush=True)

    response = client.models.generate_content(
        model=model_name,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.1,
            max_output_tokens=8192,
        ),
    )
    raw = response.text

    columns = TABLE_SCHEMAS.get(section_id)

    if output_format == "json":
        rows = _parse_table_response(raw, section_id)
        if verbose:
            print(f"[generator]   → {len(rows)} table rows")
        return SectionResult(
            section_id=section_id,
            heading=heading,
            level=level,
            is_table=True,
            prose=None,
            rows=rows,
            columns=columns,
        )
    else:
        if verbose:
            print(f"[generator]   → {len(raw)} chars of prose")
        return SectionResult(
            section_id=section_id,
            heading=heading,
            level=level,
            is_table=False,
            prose=raw.strip(),
            rows=None,
            columns=None,
        )


# Full document generation
def generate_all_sections(
    sw_number: str,
    sw_name: str,
    contents: RepoContents,
    project: str | None = None,
    location: str | None = None,
    model_name: str = _DEFAULT_MODEL,
    only_section: str | None = None,
    verbose: bool = True,
) -> list[SectionResult]:
    """
    Generate all SDS sections and return them in document order.

    If `only_section` is set (e.g. "6.3.3"), generates only that section
    and returns a single-item list — useful for testing.
    """
    client = _init_client(project, location)

    # Build all source contexts upfront (one pass over contents)
    if verbose:
        print("[generator] Building source contexts ...")
    all_contexts = build_all_contexts(contents, verbose=verbose)

    results: list[SectionResult] = []

    for section_id, heading, level, is_table in SECTIONS:
        if only_section and section_id != only_section:
            continue

        source_context = all_contexts.get(section_id, "")

        result = generate_section(
            section_id=section_id,
            heading=heading,
            level=level,
            is_table=is_table,
            sw_number=sw_number,
            sw_name=sw_name,
            source_context=source_context,
            client=client,
            model_name=model_name,
            verbose=verbose,
        )
        results.append(result)

    if verbose:
        print(f"[generator] Done. Generated {len(results)} section(s).")

    return results
