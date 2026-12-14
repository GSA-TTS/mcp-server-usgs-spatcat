"""Presence-only regular-server stdio probe; never print map/protocol values."""

import argparse
import asyncio
import json
import os
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

TOOL = "usgs_spatcat_create_map"
ARGS = {
    "roi": {"west": -79.932, "south": 32.775, "east": -79.930, "north": 32.777},
    "layer_ids": ["e4e0f051-bc9a-4755-806a-0c07946668e9"],
    "geometry_source": "provider",
}


def kind(value):
    if value is None:
        return "absent_or_null"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    return "other"


def report(wire):
    meta = wire.get("_meta")
    payload = meta.get("spatcat/map") if isinstance(meta, dict) else None
    return {
        "response_meta": kind(meta),
        "response_map": kind(payload),
        "response_structuredContent": kind(wire.get("structuredContent")),
        "response_content": kind(wire.get("content")),
        "tool_is_error": wire.get("isError") is True,
    }


class DeliveryTests(unittest.TestCase):
    def test_presence_without_values(self):
        wire = {
            "_meta": {"spatcat/map": {"PRIVATE": [1, 2]}},
            "structuredContent": {"PRIVATE": "PRIVATE"},
            "content": [],
        }
        result = report(wire)
        self.assertEqual(result["response_map"], "object")
        self.assertNotIn("PRIVATE", json.dumps(result))

    def test_missing_and_malformed(self):
        for wire in [
            {},
            {"_meta": []},
            {"_meta": {}},
            {"_meta": {"spatcat/map": None}},
        ]:
            self.assertEqual(report(wire)["response_map"], "absent_or_null")


async def run():
    from fastmcp import Client
    from fastmcp.client.transports import StdioTransport

    root = Path(__file__).resolve().parents[1]
    # Same runtime and inherited trust choice; explicitly prevent HTTP listeners.
    env = {"MCP_TRANSPORT": "stdio", "PORT": "", "DATABRICKS_APP_PORT": ""}
    for key in ("SPATCAT_PROVIDER_TLS_TRUST", "SSL_CERT_FILE", "SSL_CERT_DIR"):
        if key in os.environ:
            env[key] = os.environ[key]
    async with asyncio.timeout(110):
        async with Client(
            StdioTransport(
                command=sys.executable,
                args=["-m", "spatcat_mcp.app"],
                cwd=str(root),
                env=env,
            )
        ) as client:
            tools = await client.list_tools()
            tool = next((t for t in tools if t.name == TOOL), None)
            if tool is None:
                return {"error": "TOOL_UNAVAILABLE"}
            # Inspect serialized SDK result before FastMCP's convenience conversion.
            result = await client.session.call_tool(TOOL, ARGS)
            wire = result.model_dump(by_alias=True, exclude_none=True)
            output = report(wire)
            meta = tool.meta if isinstance(tool.meta, dict) else {}
            ui = meta.get("ui")
            output["tool_ui_association"] = (
                isinstance(ui, dict) and ui.get("resourceUri") == "ui://spatcat/map"
            )
            structured = wire.get("structuredContent")
            layers = structured.get("layers") if isinstance(structured, dict) else None
            output["backend_loaded"] = (
                isinstance(layers, list)
                and len(layers) == 1
                and isinstance(layers[0], dict)
                and layers[0].get("status") == "loaded"
            )
            return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(DeliveryTests)
        return 0 if unittest.TextTestRunner().run(suite).wasSuccessful() else 1
    try:
        output = asyncio.run(run())
    except (ImportError, OSError, TimeoutError, RuntimeError):
        output = {"error": "PROBE_UNAVAILABLE", "details": "withheld"}
    print(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), **output}))
    return (
        0
        if output.get("backend_loaded") and output.get("response_map") == "object"
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
