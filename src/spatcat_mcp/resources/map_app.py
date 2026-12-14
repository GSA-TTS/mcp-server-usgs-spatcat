"""Packaged MCP App with one opt-in, fixed USGS tile origin."""

from importlib.resources import files

from fastmcp import FastMCP


def register(mcp: FastMCP):
    @mcp.resource(
        "ui://spatcat/map",
        name="spatcat_polygon_map",
        mime_type="text/html;profile=mcp-app",
        app={
            "csp": {
                "connectDomains": [],
                "resourceDomains": ["https://basemap.nationalmap.gov"],
                "frameDomains": [],
            },
            "prefersBorder": True,
        },
    )
    def map_app() -> str:
        return files("spatcat_mcp").joinpath("ui/map.html").read_text(encoding="utf-8")
