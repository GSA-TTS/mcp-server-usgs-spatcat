"""Serve the dedicated public documentation directory, never development skills."""

from pathlib import Path

from fastmcp import FastMCP
from fastmcp.skills.provider import SkillsDirectoryProvider


def skills_root() -> Path:
    """Resolve the fixed source/publication root or installed package data."""
    module = Path(__file__).absolute()
    if module.parent.parent.name == "src":
        return module.parents[2] / "skills"
    return module.parent / "_skills"


def validate_publication_root(root: Path) -> None:
    """Fail closed before the provider resolves symlinks or skips missing roots.

    This publication directory is Markdown-only. All its content must be public
    and reviewed; a Markdown extension alone does not establish safe content.
    """
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Skills publication root must be a directory, not a symlink")
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("Skills publication root must not contain symlinks")
        if path.is_dir():
            if path.name.startswith("."):
                raise ValueError("Hidden directories are not allowed in public skills")
        elif not path.is_file() or path.suffix != ".md" or path.name.startswith("."):
            raise ValueError("Only non-hidden Markdown documents may be published")
    if not any(root.rglob("SKILL.md")):
        raise ValueError("Skills publication root contains no SKILL.md")


def register_skills(mcp: FastMCP) -> None:
    """Add resources and Skills-extension discovery without adding tools."""
    root = skills_root()
    validate_publication_root(root)
    mcp.add_provider(SkillsDirectoryProvider(root, reload=False))
