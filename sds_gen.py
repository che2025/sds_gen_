#!/usr/bin/env python3
"""
sds_gen.py — CLI entry point for the SDS generation tool.

Uses Google Vertex AI (via the google-genai SDK).
Credentials are resolved from a .env file or shell environment variables.

Usage:
  python sds_gen.py \\
      --repo org/repo-name \\
      --sw-number SW14552 \\
      --sw-name "Advanced Insights Services" \\
      [--output sds_output.docx] \\
      [--doc-number "SDS-XXXXXXX"] \\
      [--revision "003"] \\
      [--project dp-experimental] \\
      [--location us-central1] \\
      [--section 6.3.3] \\
      [--github-token TOKEN] \\
      [--quiet]

Environment variables (resolved from .env or shell):
  GITHUB_TOKEN              — GitHub Personal Access Token
  GOOGLE_CLOUD_PROJECT      — GCP project id (e.g. dp-experimental)
  GOOGLE_CLOUD_LOCATION     — GCP region (default: us-central1)
  GOOGLE_GENAI_USE_VERTEXAI — set to "true" to use Vertex AI (default: true)
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from urllib.parse import urlparse

# Load .env file if present (harmless if missing)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from document_builder import build_document
from generator import generate_all_sections, _DEFAULT_MODEL
from ingestion import fetch_repo_contents


# ---------------------------------------------------------------------------
# GitHub URL parser
# Handles:
#   https://github.com/org/repo
#   https://github.com/org/repo/tree/main
#   https://github.com/org/repo/tree/main/some/subdir
# ---------------------------------------------------------------------------
def parse_github_url(url: str) -> tuple[str, str, str]:
    """
    Parse a GitHub URL into (repo_slug, subdir, branch).

    Returns:
        repo_slug  — e.g. 'dexcom-inc/horizon-adk'
        subdir     — e.g. 'apps/horizon-health-coach' (empty string if none)
        branch     — e.g. 'main' (empty string = use repo default branch)
    """
    # Strip trailing slash and whitespace
    url = url.strip().rstrip("/")

    parsed = urlparse(url)
    if parsed.netloc not in ("github.com", "www.github.com"):
        raise ValueError(
            f"Not a github.com URL: {url!r}\n"
            "Expected format: https://github.com/org/repo[/tree/branch[/subdir]]"
        )

    # Path segments: ['', 'org', 'repo', 'tree', 'branch', 'sub', 'dir']
    parts = [p for p in parsed.path.split("/") if p]

    if len(parts) < 2:
        raise ValueError(f"Cannot parse org/repo from URL: {url!r}")

    org, repo_name = parts[0], parts[1]
    repo_slug = f"{org}/{repo_name}"

    branch = ""
    subdir = ""

    # /tree/<branch>[/<subdir...>]
    if len(parts) > 2 and parts[2] == "tree":
        if len(parts) > 3:
            branch = parts[3]
        if len(parts) > 4:
            subdir = "/".join(parts[4:])

    return repo_slug, subdir, branch


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="sds_gen",
        description="Generate a Software Design Specification .docx from a GitHub repo.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # Primary input: GitHub URL (preferred) OR explicit --repo + --subdir
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--url",
        metavar="GITHUB_URL",
        help=(
            "GitHub URL of the repo or subdirectory. "
            "e.g. https://github.com/org/repo/tree/main/apps/my-service"
        ),
    )
    input_group.add_argument(
        "--repo",
        metavar="ORG/REPO",
        help="GitHub repository in 'org/repo' format (use --subdir for monorepos).",
    )
    parser.add_argument(
        "--sw-number",
        required=True,
        metavar="SW_NUMBER",
        help="Software item number (e.g. SW14552).",
    )
    parser.add_argument(
        "--sw-name",
        required=True,
        metavar="NAME",
        help='Software name (e.g. "Advanced Insights Services").',
    )

    # Optional document metadata
    parser.add_argument(
        "--output",
        default="sds_output.docx",
        metavar="FILE",
        help="Output .docx file path (default: sds_output.docx).",
    )
    parser.add_argument(
        "--doc-number",
        default="[TBD]",
        metavar="DOC_NUMBER",
        help='SDS document number (e.g. "SDS-1000099"). Default: [TBD].',
    )
    parser.add_argument(
        "--revision",
        default="001",
        metavar="REV",
        help='Revision number (e.g. "001"). Default: 001.',
    )

    # Vertex AI settings
    parser.add_argument(
        "--project",
        default=None,
        metavar="PROJECT_ID",
        help="GCP project id. Falls back to $GOOGLE_CLOUD_PROJECT.",
    )
    parser.add_argument(
        "--location",
        default=None,
        metavar="REGION",
        help="GCP region (default: us-central1). Falls back to $GOOGLE_CLOUD_LOCATION.",
    )
    parser.add_argument(
        "--model",
        default=_DEFAULT_MODEL,
        metavar="MODEL",
        help=f"Gemini model name (default: {_DEFAULT_MODEL}).",
    )

    # GitHub credentials
    parser.add_argument(
        "--github-token",
        default=None,
        metavar="TOKEN",
        help="GitHub Personal Access Token. Falls back to $GITHUB_TOKEN.",
    )

    # Monorepo subdirectory (ignored when --url already contains a path)
    parser.add_argument(
        "--subdir",
        default="",
        metavar="PATH",
        help=(
            "Subdirectory within the repo to scope the fetch to "
            "(e.g. 'apps/horizon-health-coach'). Ignored when using --url with a path."
        ),
    )
    parser.add_argument(
        "--branch",
        default="",
        metavar="BRANCH",
        help="Branch to fetch from. Defaults to the repo's default branch.",
    )

    # Developer / testing
    parser.add_argument(
        "--section",
        default=None,
        metavar="SECTION_ID",
        help=(
            "Generate only one section (e.g. '6.3.3') and write a partial docx. "
            "Useful for testing prompts without regenerating the entire document."
        ),
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress verbose progress output.",
    )

    return parser.parse_args(argv)


def resolve_credentials(args: argparse.Namespace) -> tuple[str, str, str]:
    """Return (github_token, gcp_project, gcp_location), resolving from env if needed."""
    github_token = args.github_token or os.environ.get("GITHUB_TOKEN", "")
    gcp_project  = args.project      or os.environ.get("GOOGLE_CLOUD_PROJECT", "")
    gcp_location = args.location     or os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")

    # Ensure Vertex AI flag is set (default true, but allow override)
    if not os.environ.get("GOOGLE_GENAI_USE_VERTEXAI"):
        os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "true"

    errors = []
    if not github_token:
        errors.append(
            "GitHub token not found. Provide --github-token or set $GITHUB_TOKEN."
        )
    if not gcp_project:
        errors.append(
            "GCP project not found. Provide --project or set $GOOGLE_CLOUD_PROJECT."
        )

    if errors:
        for msg in errors:
            print(f"[error] {msg}", file=sys.stderr)
        sys.exit(1)

    return github_token, gcp_project, gcp_location


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    github_token, gcp_project, gcp_location = resolve_credentials(args)

    verbose = not args.quiet

    # Resolve repo / subdir / branch from URL or explicit args
    if args.url:
        try:
            repo_slug, subdir, branch = parse_github_url(args.url)
        except ValueError as exc:
            print(f"[error] {exc}", file=sys.stderr)
            sys.exit(1)
    else:
        repo_slug = args.repo
        subdir    = args.subdir
        branch    = args.branch

    # Phase 1: Fetch repo contents
    if verbose:
        print(f"\n{'='*60}")
        print(f"  SDS Generator")
        print(f"  Repo     : {repo_slug}" + (f"  ({subdir})" if subdir else ""))
        print(f"  Software : {args.sw_number} {args.sw_name}")
        print(f"  Project  : {gcp_project}  Location: {gcp_location}")
        print(f"  Model    : {args.model}")
        if args.section:
            print(f"  Section  : {args.section} only")
        print(f"  Output   : {args.output}")
        print(f"{'='*60}\n")
        print("[step 1/3] Fetching repository contents ...")

    contents = fetch_repo_contents(
        repo_slug=repo_slug,
        github_token=github_token,
        subdir=subdir,
        branch=branch,
        verbose=verbose,
    )

    # Phase 2: Generate sections via Gemini on Vertex AI
    if verbose:
        print(f"\n[step 2/3] Generating SDS sections via {args.model} (Vertex AI) ...")

    results = generate_all_sections(
        sw_number=args.sw_number,
        sw_name=args.sw_name,
        contents=contents,
        project=gcp_project,
        location=gcp_location,
        model_name=args.model,
        only_section=args.section,
        verbose=verbose,
    )

    # Phase 3: Assemble .docx
    if verbose:
        print("\n[step 3/3] Building .docx document ...")

    build_document(
        results=results,
        sw_number=args.sw_number,
        sw_name=args.sw_name,
        output_path=args.output,
        doc_number=args.doc_number,
        revision=args.revision,
    )

    if verbose:
        print(f"\n✓ Done. Output: {args.output}\n")


if __name__ == "__main__":
    main()
