"""Verify publishing commands with local fakes; never build or push an image."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "deploy/cloudgov/build-and-push.sh"


@pytest.fixture
def publishing_workspace(tmp_path):
    script = tmp_path / "deploy/cloudgov/build-and-push.sh"
    script.parent.mkdir(parents=True)
    shutil.copyfile(SCRIPT, script)
    (tmp_path / "pyproject.toml").write_text(
        '[tool.example]\nversion = "9.9.9"\n'
        '[project]\nname = "example-server"\nversion = "0.1.0"\n'
        '[build-system]\nversion = "8.8.8"\n'
    )
    binaries = tmp_path / "bin"
    binaries.mkdir()
    capture = tmp_path / "docker-arguments.json"
    docker = binaries / "docker"
    docker.write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        "from pathlib import Path\n"
        "Path(os.environ['CAPTURE']).write_text(json.dumps(sys.argv[1:]))\n"
        "sys.exit(int(os.environ.get('DOCKER_STATUS', '0')))\n"
    )
    docker.chmod(0o755)
    git = binaries / "git"
    git.write_text("#!/bin/bash\nprintf '%s\\n' test-revision\n")
    git.chmod(0o755)
    env = os.environ | {
        "PATH": f"{binaries}:{os.environ['PATH']}",
        "CAPTURE": str(capture),
    }
    return script, env, capture


@pytest.mark.parametrize("args,mode", [([], "--push"), (["--load"], "--load")])
def test_build_tags_labels_platform_and_output(publishing_workspace, args, mode):
    script, env, capture = publishing_workspace
    result = subprocess.run(
        ["bash", str(script), *args], env=env, cwd="/", capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
    argv = json.loads(capture.read_text())
    assert argv[:4] == ["buildx", "build", "--platform", "linux/amd64"]
    assert "ghcr.io/gsa-tts/mcp-server-usgs-spatcat:0.1.0" in argv
    assert "ghcr.io/gsa-tts/mcp-server-usgs-spatcat:latest" in argv
    assert "org.opencontainers.image.revision=test-revision" in argv
    assert "org.opencontainers.image.version=0.1.0" in argv
    assert mode in argv
    assert ("--load" if mode == "--push" else "--push") not in argv
    assert argv[-1] == "."
    assert (
        "Pushed" in result.stdout
        if mode == "--push"
        else "nothing was pushed" in result.stdout
    )


@pytest.mark.parametrize("failure", ["argument", "version", "docker"])
def test_failures_are_explicit(publishing_workspace, failure):
    script, env, capture = publishing_workspace
    args = ["--unknown"] if failure == "argument" else []
    if failure == "version":
        (script.parents[2] / "pyproject.toml").write_text(
            '[project]\nversion = "bad/tag"\n'
        )
    if failure == "docker":
        env["DOCKER_STATUS"] = "17"
    result = subprocess.run(
        ["bash", str(script), *args], env=env, capture_output=True, text=True
    )
    assert result.returncode != 0
    assert "Pushed" not in result.stdout
    if failure != "docker":
        assert "FATAL" in result.stderr
        assert not capture.exists()
