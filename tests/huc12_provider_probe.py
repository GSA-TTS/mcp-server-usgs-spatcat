"""Fixed HUC12 source verification; run locally, never print features/attributes."""

import argparse
import asyncio
import ipaddress
import json
import signal
import socket
import ssl
import unittest
from datetime import datetime, timezone

SOURCE = "https://hydro.nationalmap.gov/arcgis/rest/services/wbd/MapServer"
ROI = "-106.651,35.079,-106.649,35.081"
MAX_BYTES = 5_000_000
PAGE_SIZE = 3


def classify_dns(answers):
    counts = {
        "public": 0,
        "private": 0,
        "shared": 0,
        "reserved": 0,
        "loopback": 0,
        "link_local": 0,
        "multicast": 0,
        "other_non_public": 0,
    }
    addresses = {a[4][0] for a in answers}
    for value in addresses:
        address = ipaddress.ip_address(value)
        if address.version == 6 and address.ipv4_mapped:
            address = address.ipv4_mapped
        if address.is_multicast:
            category = "multicast"
        elif address.is_loopback:
            category = "loopback"
        elif address.is_link_local:
            category = "link_local"
        elif address.version == 4 and address in ipaddress.ip_network("100.64.0.0/10"):
            category = "shared"
        elif address.is_reserved:
            category = "reserved"
        elif address.is_global:
            category = "public"
        elif address.is_private:
            category = "private"
        else:
            category = "other_non_public"
        counts[category] += 1
    return {
        "unique_addresses": len(addresses),
        "categories": counts,
        "destination_allowed": bool(addresses) and counts["public"] == len(addresses),
    }


def dns_report():
    def deadline(*unused):
        raise TimeoutError

    try:
        signal.signal(signal.SIGALRM, deadline)
        signal.alarm(10)
        answers = socket.getaddrinfo(
            "hydro.nationalmap.gov", 443, type=socket.SOCK_STREAM
        )
        return classify_dns(answers)
    except (OSError, ValueError, TimeoutError):
        return {"error": "DNS_CLASSIFICATION_UNAVAILABLE", "details": "withheld"}
    finally:
        signal.alarm(0)


def query_parameters(object_id):
    spatial = {
        "where": "1=1",
        "geometry": ROI,
        "geometryType": "esriGeometryEnvelope",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
    }
    return spatial | {"returnCountOnly": "true", "f": "json"}, spatial | {
        "returnGeometry": "true",
        "outSR": "4326",
        "outFields": object_id,
        "returnZ": "false",
        "returnM": "false",
        "resultOffset": "0",
        "resultRecordCount": str(PAGE_SIZE),
        "f": "geojson",
    }


async def fetch(client, suffix, params, cap):
    if suffix not in {"", "/6", "/6/query"}:
        raise ValueError("OPERATION_DENIED")
    async with asyncio.timeout(30):
        async with client.stream("GET", SOURCE + suffix, params=params) as response:
            if response.status_code != 200:
                return None, {"error": "HTTP_STATUS", "status": response.status_code}
            media = response.headers.get("content-type", "").split(";")[0]
            if media != "application/json" and not media.endswith("+json"):
                return None, {"error": "NON_JSON_RESPONSE"}
            body = bytearray()
            async for chunk in response.aiter_bytes():
                if len(body) + len(chunk) > cap:
                    return None, {"error": "RESPONSE_TOO_LARGE", "limit_bytes": cap}
                body.extend(chunk)
            data = json.loads(body)
            if not isinstance(data, dict) or "error" in data:
                return None, {"error": "INVALID_OR_SERVICE_ERROR"}
            return data, {"response_bytes": len(body)}


def summarize_geometry(data, count):
    from spatcat_mcp.map_diagnostics import inspect_geometry
    from spatcat_mcp.map_limits import MAX_POSITIONS

    if data.get("type") != "FeatureCollection" or data.get("crs") != {
        "type": "name",
        "properties": {"name": "EPSG:4326"},
    }:
        return {"error": "MISSING_OR_UNSUPPORTED_OUTPUT_CRS"}
    features = data.get("features")
    if not isinstance(features, list):
        return {"error": "INVALID_FEATURE_COLLECTION"}
    measurements = []
    for feature in features:
        geometry = feature.get("geometry") if isinstance(feature, dict) else None
        normalized, reason, positions, limits = inspect_geometry(geometry)
        measurements.append(
            {
                "positions": positions,
                "omission": reason,
                "secondary_limits": limits,
                "geometry_type": normalized["type"] if normalized else None,
            }
        )
    total = sum(m["positions"] for m in measurements)
    truncated = any(
        data.get(k)
        for k in ("exceededTransferLimit", "truncated", "partial", "warnings")
    )
    return {
        "output_crs": "EPSG:4326",
        "features_returned": len(features),
        "count_page_agreement": len(features) == count,
        "truncation_reported": truncated,
        "positions_total": total,
        "features": measurements,
        "sample_verified": count > 0
        and len(features) == count
        and not truncated
        and total <= MAX_POSITIONS
        and all(m["omission"] is None for m in measurements),
    }


async def run():
    import httpx
    import truststore

    from spatcat_mcp.api import PublicNetworkBackend
    from spatcat_mcp.map_provider import certificate_verify_code, connection_cause

    output = {
        "catalog_id": "7d8f23da-c2a0-4218-982d-2426343dc3ba",
        "roi": ROI,
        "tls_trust": "system",
        "sample_verified": False,
    }
    stage = "layer_metadata"
    try:
        tls = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        tls.minimum_version = ssl.TLSVersion.TLSv1_2
        if not tls.check_hostname or tls.verify_mode != ssl.CERT_REQUIRED:
            raise ValueError("VERIFIED_CONTEXT_REQUIRED")
        transport = httpx.AsyncHTTPTransport(verify=tls, retries=0)
        transport._pool._network_backend = PublicNetworkBackend()
        async with asyncio.timeout(100):
            async with httpx.AsyncClient(
                transport=transport, trust_env=False, follow_redirects=False, timeout=25
            ) as client:
                layer, metrics = await fetch(client, "/6", {"f": "json"}, 100_000)
                if layer is None:
                    return output | metrics | {"stage": stage}
                advanced = layer.get("advancedQueryCapabilities") or {}
                oid = layer.get("objectIdField")
                formats = layer.get("supportedQueryFormats")
                output["layer_metadata"] = {
                    "id": layer.get("id"),
                    "geometry_type": layer.get("geometryType"),
                    "query_formats": formats,
                    "max_record_count": layer.get("maxRecordCount"),
                    "pagination": advanced.get("supportsPagination"),
                    "ordering": advanced.get("supportsOrderBy"),
                    "source_spatial_reference": layer.get("extent", {}).get(
                        "spatialReference"
                    ),
                    "layer_credit_present": bool(layer.get("copyrightText")),
                }
                import re

                if (
                    type(layer.get("id")) is not int
                    or layer["id"] != 6
                    or layer.get("geometryType") != "esriGeometryPolygon"
                    or not isinstance(oid, str)
                    or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}", oid)
                    or not isinstance(formats, str)
                    or "geojson" not in {s.strip().lower() for s in formats.split(",")}
                ):
                    return output | {"error": "UNSUPPORTED_LAYER_QUERY_CONTRACT"}
                output["layer_metadata"]["object_id_field"] = oid
                stage = "service_metadata"
                service, metrics = await fetch(client, "", {"f": "json"}, 100_000)
                if service is None:
                    return output | metrics | {"stage": stage}
                output["service_credit_present"] = bool(service.get("copyrightText"))
                count_params, geometry_params = query_parameters(oid)
                if advanced.get("supportsOrderBy") is True:
                    geometry_params["orderByFields"] = oid + " ASC"
                stage = "feature_count"
                data, metrics = await fetch(client, "/6/query", count_params, 100_000)
                if data is None:
                    return output | metrics | {"stage": stage}
                count = data.get("count")
                if type(count) is not int or count < 0 or count > PAGE_SIZE:
                    return output | {"error": "INVALID_OR_OVER_BUDGET_COUNT"}
                output["count"] = count
                stage = "geometry"
                data, metrics = await fetch(
                    client, "/6/query", geometry_params, MAX_BYTES
                )
                if data is None:
                    return output | metrics | {"stage": stage}
                return output | metrics | summarize_geometry(data, count)
    except (httpx.RequestError, OSError, TimeoutError) as error:
        return output | {
            "stage": stage,
            "cause": connection_cause(error),
            "verify_code": certificate_verify_code(error),
        }
    except (ValueError, ImportError, NotImplementedError, TypeError, AttributeError):
        return output | {"stage": stage, "error": "INVALID_RESPONSE_OR_CONTEXT"}


class ProbeTests(unittest.IsolatedAsyncioTestCase):
    def test_dns_classification_no_addresses(self):
        values = [
            "8.8.8.8",
            "100.64.1.1",
            "10.0.0.1",
            "127.0.0.1",
            "169.254.1.1",
            "224.0.0.1",
            "240.0.0.1",
        ]
        result = classify_dns([(0, 0, 0, "", (v, 443)) for v in values])
        self.assertFalse(result["destination_allowed"])
        self.assertEqual(result["categories"]["shared"], 1)
        self.assertEqual(result["categories"]["public"], 1)
        for value in values:
            self.assertNotIn(value, json.dumps(result))
        self.assertFalse(classify_dns([])["destination_allowed"])

    def test_explicit_crs_and_fields(self):
        count, geometry = query_parameters("OBJECTID")
        self.assertEqual(count["inSR"], "4326")
        self.assertEqual(geometry["outSR"], "4326")
        self.assertEqual(geometry["outFields"], "OBJECTID")
        self.assertNotIn("maxAllowableOffset", geometry)

    def test_crs_required(self):
        self.assertIn(
            "error",
            summarize_geometry({"type": "FeatureCollection", "features": []}, 0),
        )

    def test_geometry_and_truncation(self):
        data = {
            "type": "FeatureCollection",
            "crs": {"type": "name", "properties": {"name": "EPSG:4326"}},
            "features": [
                {
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [[[0, 0], [1, 0], [0, 1], [0, 0]]],
                    },
                    "properties": {"private": "PRIVATE"},
                }
            ],
        }
        result = summarize_geometry(data, 1)
        self.assertTrue(result["sample_verified"])
        self.assertNotIn("PRIVATE", json.dumps(result))
        self.assertFalse(
            summarize_geometry(data | {"exceededTransferLimit": True}, 1)[
                "sample_verified"
            ]
        )
        self.assertFalse(summarize_geometry(data, 2)["sample_verified"])

    async def test_redirect_not_followed(self):
        import httpx

        calls = []

        def handler(request):
            calls.append(request)
            return httpx.Response(302, headers={"location": "https://unapproved.test"})

        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler), follow_redirects=False
        ) as client:
            data, metrics = await fetch(client, "/6", {}, 100_000)
        self.assertIsNone(data)
        self.assertEqual(metrics["status"], 302)
        self.assertEqual(len(calls), 1)

    async def test_bounded_fixed_response(self):
        import httpx

        calls = []

        def handler(request):
            calls.append(request)
            self.assertEqual(request.url.host, "hydro.nationalmap.gov")
            self.assertNotIn("authorization", request.headers)
            return httpx.Response(200, json={"PRIVATE": "PRIVATE"})

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            data, metrics = await fetch(client, "/6", {}, 1)
        self.assertIsNone(data)
        self.assertEqual(metrics["error"], "RESPONSE_TOO_LARGE")
        self.assertNotIn("PRIVATE", json.dumps(metrics))
        self.assertEqual(len(calls), 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--dns-only", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(ProbeTests)
        return 0 if unittest.TextTestRunner().run(suite).wasSuccessful() else 1
    if args.dns_only:
        output = dns_report()
        print(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), **output}))
        return 0 if "error" not in output else 1
    output = asyncio.run(run())
    print(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), **output}))
    return 0 if output.get("sample_verified") else 1


if __name__ == "__main__":
    raise SystemExit(main())
