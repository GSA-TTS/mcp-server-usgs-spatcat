---
title: Publish collection guidance from a dedicated skills directory
description: AI-assisted proposed decision for website collection snapshots and directory-based skill delivery
status: proposed
tier: 2
date: "2026-11-30"
nist_controls: ["AC-6", "CM-3", "SA-11", "SI-10"]
risk_treatment: mitigate
related_files: ["src/spatcat_mcp/documentation.py", "skills/mined-lands-assessment/SKILL.md", "skills/mined-lands-assessment/references/collection.md", "tests/test_skills.py"]
---

# Publish collection guidance from a dedicated skills directory

## Context and options

Collections are documented on the website but are not available through the
supplied API. The operator supplied a BIL mined-lands collection description and
HTML listing 37 layer IDs/names, and approved a skill plus reference snapshot.
Options: invent collection tools without API support; hardcode membership in
tool logic; or publish instructional guidance with a provenance-labeled snapshot.
Choose the third. This is not a validated scientific assessment methodology.

## Decision

Use `SkillsDirectoryProvider` from the documented FastMCP 4.2 API to publish
the dedicated `skills/` root, with packaged content under `spatcat_mcp/_skills`
for wheels. This supersedes ADR-0002's single-skill/file allowlist choice.
No development-agent directories, dynamic paths, user home folders, or caller
path parameters are scanned. App registration, transports, and tools stay unchanged.
Restart to reload; do not enable per-request reload or dynamic user-specific skills.

A preflight rejects missing roots, symlinks, hidden paths, non-regular files,
and non-Markdown files. FastMCP 4.2.5 resolves symlinked skill folders before
loading, so preflight is needed to preserve the directory boundary. Every valid
skill and every supporting Markdown file under this root is publishable: review
the whole directory, including build artifacts, for accidental disclosure.
These checks assume trusted deployment-time files, not concurrent hostile edits.

## Consequences

New documentation skills no longer require registration-code changes. Tests
cover both skills, reference retrieval, hidden-resource discovery, invalid and
symlink paths, and installed-wheel behavior. No tools or network services added.
The mined-lands IDs are supplied website identifiers, not independently verified
current API membership. The source collection URL was not provided. Snapshot
maintenance is manual; layer metadata must be checked at use time. Human review
is required before deployment; this AI-authored decision is proposed, not approval.
