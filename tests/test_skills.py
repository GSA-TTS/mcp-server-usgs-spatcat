"""Exercise skills through MCP, including isolation and access boundaries."""

import re
from pathlib import Path
from uuid import UUID

import pytest
from fastmcp import Client, FastMCP
from fastmcp.skills import SkillsClientExtension
from mcp.shared.exceptions import MCPError

from spatcat_mcp import documentation
from spatcat_mcp.app import mcp

URI = "skill://spatcat-data-preparation/SKILL.md"
SOURCE = Path(__file__).parents[1] / "skills/spatcat-data-preparation/SKILL.md"
COLLECTION_URI = "skill://mined-lands-assessment/SKILL.md"
REFERENCE_URI = "skill://mined-lands-assessment/references/collection.md"
COLLECTION = SOURCE.parents[1] / "mined-lands-assessment"


async def test_skill_extension_discovery_and_verified_retrieval():
    async with Client(mcp, extensions=[SkillsClientExtension()]) as client:
        entries = await client.list_skills()
        assert {str(entry.uri) for entry in entries} == {URI, COLLECTION_URI}
        skill = await client.read_skill(URI)
        assert skill.files == {"SKILL.md": SOURCE.read_bytes()}
        assert "GeoParquet" in skill.description
        assert len(await client.list_tools()) == 10
        collection = await client.read_skill(COLLECTION_URI)
        assert collection.files == {
            "SKILL.md": (COLLECTION / "SKILL.md").read_bytes(),
            "references/collection.md": (
                COLLECTION / "references/collection.md"
            ).read_bytes(),
        }
        reference = await client.read_resource(REFERENCE_URI)
        assert (
            reference[0].text == (COLLECTION / "references/collection.md").read_text()
        )


async def test_resource_discovery_and_fallback_retrieval():
    async with Client(mcp) as client:
        resources = await client.list_resources()
        skills = {str(r.uri) for r in resources if str(r.uri).startswith("skill://")}
        assert skills == {
            URI,
            "skill://spatcat-data-preparation/_manifest",
            COLLECTION_URI,
            REFERENCE_URI,
            "skill://mined-lands-assessment/_manifest",
        }
        content = await client.read_resource(URI)
        assert content[0].text == SOURCE.read_text()
        downloaded = await client.read_skill(URI)
        assert downloaded.files["SKILL.md"] == SOURCE.read_bytes()


@pytest.mark.parametrize(
    "uri",
    [
        "skill://mcp-builder/SKILL.md",
        "skill://spatcat-data-preparation/.env",
        "skill://spatcat-data-preparation/missing.md",
        "skill://spatcat-data-preparation/../.env",
        "skill://spatcat-data-preparation/%2e%2e/.env",
        "skill://spatcat-data-preparation/%2e%2e%2f.env",
        "skill://spatcat-data-preparation/../../.agents/skills/mcp-builder/SKILL.md",
    ],
)
async def test_unapproved_resource_paths_are_not_readable(uri):
    async with Client(mcp) as client:
        with pytest.raises(MCPError, match="Resource not found"):
            await client.read_resource(uri)


def source_fixture(tmp_path, monkeypatch):
    module = tmp_path / "src/spatcat_mcp/documentation.py"
    monkeypatch.setattr(documentation, "__file__", str(module))
    root = tmp_path / "skills" / "spatcat-data-preparation"
    root.mkdir(parents=True)
    (root / "SKILL.md").write_bytes(SOURCE.read_bytes())
    return root


def test_publication_boundary(tmp_path, monkeypatch):
    root = source_fixture(tmp_path, monkeypatch)
    development = tmp_path / ".agents/skills/mcp-builder"
    development.mkdir(parents=True)
    (development / "SKILL.md").write_text("not a valid skill")
    documentation.register_skills(FastMCP("isolated"))
    (root / ".env").write_text("test-marker-not-a-secret")
    with pytest.raises(ValueError, match="Markdown"):
        documentation.register_skills(FastMCP("invalid"))


@pytest.mark.parametrize("root_link", [False, True])
def test_skill_symlinks_fail_closed(tmp_path, monkeypatch, root_link):
    root = source_fixture(tmp_path, monkeypatch)
    if root_link:
        target = root.with_name("outside")
        root.rename(target)
        root.symlink_to(target, target_is_directory=True)
    else:
        (root / "linked.md").symlink_to(SOURCE.absolute())
    with pytest.raises(ValueError, match="symlink"):
        documentation.register_skills(FastMCP("invalid"))


def test_invalid_source_does_not_fall_back(tmp_path, monkeypatch):
    root = source_fixture(tmp_path, monkeypatch)
    (root / "SKILL.md").write_text("invalid frontmatter")
    with pytest.raises(ValueError, match="frontmatter"):
        documentation.register_skills(FastMCP("invalid"))


async def test_hidden_skill_is_not_discoverable():
    server = FastMCP("hidden")
    documentation.register_skills(server)
    server.disable(keys={f"resource:{URI}@"})
    async with Client(server, extensions=[SkillsClientExtension()]) as client:
        assert {str(entry.uri) for entry in await client.list_skills()} == {
            COLLECTION_URI
        }
        with pytest.raises(MCPError, match="Resource not found"):
            await client.read_resource(URI)


def test_collection_snapshot_has_37_unique_ordered_identifiers():
    text = (COLLECTION / "references/collection.md").read_text()
    rows = re.findall(r"^\| (\d+) \| (.*?) \| `([a-f0-9-]+)` \|$", text, re.M)
    assert [int(row[0]) for row in rows] == list(range(1, 38))
    ids = [str(UUID(row[2])) for row in rows]
    assert len(set(ids)) == 37
    assert ids[0] == "dd85dbc0-b9d5-4a4f-a597-a635d2ddfa83"
    assert ids[-1] == "98a67001-697d-46ad-bc5c-e6dc7d7a0aec"


def test_missing_publication_root_fails_closed(tmp_path, monkeypatch):
    monkeypatch.setattr(
        documentation, "__file__", str(tmp_path / "src/spatcat_mcp/documentation.py")
    )
    with pytest.raises(ValueError, match="publication root"):
        documentation.register_skills(FastMCP("missing"))


def test_installed_root_is_fixed_to_package(monkeypatch, tmp_path):
    monkeypatch.setattr(
        documentation,
        "__file__",
        str(tmp_path / "site-packages/spatcat_mcp/documentation.py"),
    )
    assert documentation.skills_root() == tmp_path / "site-packages/spatcat_mcp/_skills"


async def test_hidden_reference_removes_collection_from_discovery():
    server = FastMCP("hidden reference")
    documentation.register_skills(server)
    server.disable(keys={f"resource:{REFERENCE_URI}@"})
    async with Client(server, extensions=[SkillsClientExtension()]) as client:
        assert {str(entry.uri) for entry in await client.list_skills()} == {URI}
        with pytest.raises(MCPError, match="Resource not found"):
            await client.read_resource(REFERENCE_URI)


async def test_new_directory_skill_needs_no_registration_change(tmp_path, monkeypatch):
    root = source_fixture(tmp_path, monkeypatch).parent / "additional-guide"
    root.mkdir()
    (root / "SKILL.md").write_text(
        "---\nname: additional-guide\n"
        "description: Additional public guide.\n---\nGuide."
    )
    server = FastMCP("directory")
    documentation.register_skills(server)
    async with Client(server, extensions=[SkillsClientExtension()]) as client:
        assert {entry.frontmatter.name for entry in await client.list_skills()} == {
            "spatcat-data-preparation",
            "additional-guide",
        }
