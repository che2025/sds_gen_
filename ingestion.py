"""
ingestion.py — Fetch and classify source files from a GitHub repository.

Uses the PyGitHub library to recursively traverse the repo tree and
categorise every file into one of the source categories defined in
SDS_GENERATION_SPEC.md Section 5 (Source-to-Section Mapping).
"""
from __future__ import annotations

import fnmatch
import os
from dataclasses import dataclass, field
from typing import Optional

from github import Auth, Github
from github.GithubException import RateLimitExceededException, UnknownObjectException


# Data structures
@dataclass
class FileContent:
    path: str
    content: str
    size_bytes: int


@dataclass
class RepoContents:
    """All categorised file contents fetched from the target repository."""
    overview:        list[FileContent] = field(default_factory=list)
    agents:          list[FileContent] = field(default_factory=list)
    models_constants: list[FileContent] = field(default_factory=list)
    tools:           list[FileContent] = field(default_factory=list)
    guardrails:      list[FileContent] = field(default_factory=list)
    audit:           list[FileContent] = field(default_factory=list)
    bdd_tests:       list[FileContent] = field(default_factory=list)
    dependencies:    list[FileContent] = field(default_factory=list)

    def get(self, category: str) -> list[FileContent]:
        return getattr(self, category, [])

    def all_files(self) -> list[FileContent]:
        result = []
        for cat in (
            "overview", "agents", "models_constants", "tools",
            "guardrails", "audit", "bdd_tests", "dependencies",
        ):
            result.extend(self.get(cat))
        return result


# Classification rules
# Each rule is a tuple: (category_name, list_of_glob_patterns)
# Rules are evaluated in order; first match wins.
CLASSIFICATION_RULES: list[tuple[str, list[str]]] = [
    # Exact overview documents
    ("overview",         ["README.md", "AGENTS.md", "*/README.md", "*/AGENTS.md"]),
    # BDD feature files
    ("bdd_tests",        ["features/*.feature", "*/features/*.feature",
                          "**/features/*.feature"]),
    # Dependency manifests
    ("dependencies",     ["pyproject.toml", "requirements*.txt", "setup.cfg",
                          "poetry.lock"]),
    # Audit module
    ("audit",            ["audit.py", "*/audit.py", "**/audit.py",
                          "audit/*.py", "**/audit/*.py"]),
    # Guardrails modules
    ("guardrails",       ["guardrail*.py", "guardrails/*.py",
                          "*/guardrails/*.py", "**/guardrails/*.py",
                          "guardrails/**/*.py"]),
    # Tools modules
    ("tools",            ["tools/*.py", "*/tools/*.py", "**/tools/*.py",
                          "tools/**/*.py"]),
    # Models and constants
    ("models_constants", ["models.py", "*/models.py", "**/models.py",
                          "constants/*.py", "*/constants/*.py",
                          "**/constants/*.py", "constants/**/*.py"]),
    # All agent files (catch-all for agent.py and agents/** directory)
    ("agents",           ["agent.py", "*/agent.py", "**/agent.py",
                          "agents/*.py", "agents/**/*.py",
                          "*/agents/*.py", "*/agents/**/*.py",
                          "**/agents/*.py", "**/agents/**/*.py"]),
]

# File extensions we will attempt to decode as text
TEXT_EXTENSIONS = {
    ".py", ".md", ".txt", ".toml", ".cfg", ".ini", ".yaml", ".yml",
    ".json", ".feature", ".rst",
}

# Paths to skip entirely (binary/generated/vendor)
SKIP_PATTERNS = [
    ".git/*", "*.pyc", "__pycache__/*", "*.egg-info/*",
    "dist/*", "build/*", ".venv/*", "venv/*", "node_modules/*",
    "*.png", "*.jpg", "*.jpeg", "*.gif", "*.svg", "*.ico",
    "*.pdf", "*.docx", "*.xlsx", "*.zip", "*.tar.gz",
    "*.lock",  # lock files are large and not useful for SDS
]


def _classify(path: str) -> Optional[str]:
    """
    Return the category name for a file path (relative to the subdir root),
    or None to skip.
    """
    # Skip binary / generated / irrelevant paths
    for pat in SKIP_PATTERNS:
        if fnmatch.fnmatch(path, pat) or fnmatch.fnmatch(path.lower(), pat):
            return None

    # Only process recognised text extensions
    ext = os.path.splitext(path)[1].lower()
    if ext not in TEXT_EXTENSIONS:
        return None

    # Apply classification rules in order
    for category, patterns in CLASSIFICATION_RULES:
        for pat in patterns:
            if fnmatch.fnmatch(path, pat) or fnmatch.fnmatch(
                os.path.basename(path), pat
            ):
                return category

    return None  # unrecognised — skip


def fetch_repo_contents(
    repo_slug: str,
    github_token: str,
    subdir: str = "",
    branch: str = "",
    verbose: bool = True,
) -> RepoContents:
    """
    Fetch and categorise all relevant files from `repo_slug` (e.g. 'org/repo').

    `subdir` — optional subdirectory path within the repo to scope the fetch to
    (e.g. 'apps/horizon-health-coach'). Files outside this prefix are ignored.
    Classification patterns are matched against paths *relative* to `subdir`
    so that rules like 'README.md', 'agents/**/*.py' work regardless of where
    the app lives in the monorepo.

    `branch` — branch to fetch from. Empty string = use the repo's default branch.

    Returns a RepoContents instance with files grouped by category.
    Raises ValueError for invalid repo slugs; re-raises GitHub API errors.
    """
    if "/" not in repo_slug:
        raise ValueError(
            f"repo_slug must be in 'org/repo' format, got: {repo_slug!r}"
        )

    # Normalise subdir: strip leading/trailing slashes, ensure trailing slash
    # for prefix-matching (empty string = whole repo).
    subdir_prefix = subdir.strip("/")
    subdir_prefix_slash = subdir_prefix + "/" if subdir_prefix else ""

    auth = Auth.Token(github_token)
    gh = Github(auth=auth)

    try:
        repo = gh.get_repo(repo_slug)
    except UnknownObjectException:
        raise ValueError(f"Repository not found or not accessible: {repo_slug!r}")

    resolved_branch = branch.strip() if branch else repo.default_branch

    if verbose:
        scope = f" (subdir: {subdir_prefix})" if subdir_prefix else ""
        print(f"[ingestion] Connected to repo: {repo.full_name} "
              f"(branch: {resolved_branch}){scope}")

    # Recursively fetch the full git tree (recursive=True avoids page-limited calls)
    tree = repo.get_git_tree(resolved_branch, recursive=True)

    contents = RepoContents()
    fetched = skipped = 0

    for item in tree.tree:
        if item.type != "blob":
            continue  # skip sub-trees

        # Subdir filtering
        if subdir_prefix_slash:
            if not item.path.startswith(subdir_prefix_slash):
                skipped += 1
                continue
            # Path relative to the subdir root (used for classification)
            rel_path = item.path[len(subdir_prefix_slash):]
        else:
            rel_path = item.path

        category = _classify(rel_path)
        if category is None:
            skipped += 1
            continue

        # Fetch raw content (always use the full repo path for the API call)
        try:
            file_obj = repo.get_contents(item.path)
            # get_contents may return a list for large blobs (shouldn't happen
            # for text files, but guard anyway)
            if isinstance(file_obj, list):
                file_obj = file_obj[0]

            raw = file_obj.decoded_content
            text = raw.decode("utf-8", errors="replace")
        except RateLimitExceededException:
            raise
        except Exception as exc:
            if verbose:
                print(f"[ingestion] Warning: could not fetch {item.path}: {exc}")
            skipped += 1
            continue

        # Store the relative path so LLM context looks like a standalone repo
        fc = FileContent(
            path=rel_path,
            content=text,
            size_bytes=len(raw),
        )
        getattr(contents, category).append(fc)
        fetched += 1

        if verbose:
            print(f"[ingestion]   [{category:16s}] {rel_path} ({fc.size_bytes:,} bytes)")

    if verbose:
        print(f"[ingestion] Done. Fetched {fetched} files, skipped {skipped}.")

    gh.close()
    return contents
