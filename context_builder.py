"""
context_builder.py — Assemble per-section source context strings for the LLM.

For each SDS section, selects the relevant file categories (from spec.py
SECTION_SOURCES), bundles their contents into a single formatted string,
and enforces the per-section token budget defined in spec.py.
"""
from __future__ import annotations

from spec import (
    CHARS_PER_TOKEN,
    SECTION_SOURCES,
    TOKEN_BUDGET_PER_SECTION,
)
from ingestion import FileContent, RepoContents


def _format_file(fc: FileContent) -> str:
    """Wrap a file's content in a labelled fence for LLM readability."""
    return f"### FILE: {fc.path}\n```\n{fc.content}\n```\n"


def _estimate_tokens(text: str) -> int:
    return len(text) // CHARS_PER_TOKEN


def build_section_context(
    section_id: str,
    contents: RepoContents,
    verbose: bool = True,
) -> str:
    """
    Return a single string containing all relevant source files for `section_id`.

    Files are included in priority order: Primary Source categories first,
    Secondary Source categories after. If the total estimated token count
    exceeds TOKEN_BUDGET_PER_SECTION, the largest files from lower-priority
    categories are dropped first until the budget is met.
    """
    categories = SECTION_SOURCES.get(section_id, [])
    if not categories:
        return ""

    # Gather files in priority order (category order = priority)
    # Each entry: (priority_rank, FileContent)
    ranked: list[tuple[int, FileContent]] = []
    for rank, cat in enumerate(categories):
        for fc in contents.get(cat):
            ranked.append((rank, fc))

    if not ranked:
        return ""

    # Greedily include files in priority order; drop from lowest priority when over budget
    budget_chars = TOKEN_BUDGET_PER_SECTION * CHARS_PER_TOKEN

    # Split into primary (rank 0) and the rest
    primary    = [(r, fc) for r, fc in ranked if r == 0]
    secondary  = [(r, fc) for r, fc in ranked if r > 0]
    # Sort secondary by size descending so we drop the largest non-essential files first
    secondary.sort(key=lambda x: x[1].size_bytes, reverse=True)

    selected: list[FileContent] = [fc for _, fc in primary]
    total_chars = sum(len(_format_file(fc)) for fc in selected)

    for _, fc in secondary:
        formatted = _format_file(fc)
        if total_chars + len(formatted) <= budget_chars:
            selected.append(fc)
            total_chars += len(formatted)
        else:
            if verbose:
                print(
                    f"[context_builder] Section {section_id}: budget exceeded, "
                    f"dropping secondary file {fc.path} ({fc.size_bytes:,} bytes)"
                )

    context = "\n".join(_format_file(fc) for fc in selected)

    if verbose:
        est_tokens = _estimate_tokens(context)
        print(
            f"[context_builder] Section {section_id}: "
            f"{len(selected)} files, ~{est_tokens:,} tokens"
        )

    return context


def build_all_contexts(
    contents: RepoContents,
    verbose: bool = True,
) -> dict[str, str]:
    """Build context strings for every section that has source files."""
    return {
        section_id: build_section_context(section_id, contents, verbose=verbose)
        for section_id in SECTION_SOURCES
    }
