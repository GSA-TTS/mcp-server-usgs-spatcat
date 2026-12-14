"""Development-only certifi versus OS trust comparison on the fixed provider."""

import argparse
import asyncio
import json
import ssl
import unittest
from datetime import datetime, timezone

URL = (
    "https://services7.arcgis.com/n1YM8pTrFmm7L4hs/ArcGIS/rest/services/"
    "USACE_International_Boundary_WebmapNew/FeatureServer/4?f=json"
)
MAX_BYTES = 100_000


def context(mode):
    if mode == "certifi":
        import certifi

        result = ssl.create_default_context(cafile=certifi.where())
    elif mode == "system":
        import truststore

        result = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    else:
        raise ValueError("Unsupported trust mode")
    result.minimum_version = ssl.TLSVersion.TLSv1_2
    if not result.check_hostname or result.verify_mode != ssl.CERT_REQUIRED:
        raise ValueError("Verified TLS context required")
    return result


def bounded_append(body, chunk):
    if len(body) + len(chunk) > MAX_BYTES:
        return False
    body.extend(chunk)
    return True


async def probe(mode, transport_factory=None):
    import httpx

    from spatcat_mcp.api import PublicNetworkBackend
    from spatcat_mcp.map_provider import certificate_verify_code, connection_cause

    result = {
        "mode": mode,
        "tls_verification": True,
        "status": 0,
        "response_bytes": 0,
        "valid_layer_metadata": False,
    }
    try:
        tls = context(mode)
        if transport_factory is None:
            transport = httpx.AsyncHTTPTransport(verify=tls, retries=0)
            transport._pool._network_backend = PublicNetworkBackend()
        else:
            transport = transport_factory(tls)
        async with asyncio.timeout(25):
            async with httpx.AsyncClient(
                transport=transport,
                trust_env=False,
                follow_redirects=False,
                timeout=httpx.Timeout(25, connect=8),
            ) as client:
                async with client.stream("GET", URL) as response:
                    result["status"] = response.status_code
                    if response.status_code != 200:
                        result["error"] = "HTTP_STATUS_NOT_200"
                        return result
                    body = bytearray()
                    async for chunk in response.aiter_bytes():
                        if not bounded_append(body, chunk):
                            result["error"] = "RESPONSE_TOO_LARGE"
                            return result
                    result["response_bytes"] = len(body)
                    data = json.loads(body)
                    result["valid_layer_metadata"] = (
                        isinstance(data, dict)
                        and "error" not in data
                        and type(data.get("id")) is int
                        and data["id"] == 4
                        and data.get("geometryType") == "esriGeometryPolygon"
                    )
    except (httpx.RequestError, OSError, TimeoutError) as error:
        result["cause"] = connection_cause(error)
        code = certificate_verify_code(error)
        if code is not None:
            result["verify_code"] = code
    except (ImportError, ValueError, NotImplementedError):
        result["error"] = "TRUST_CONTEXT_OR_RESPONSE_UNAVAILABLE"
    return result


class TrustProbeTests(unittest.IsolatedAsyncioTestCase):
    def test_contexts_verified(self):
        for mode in ("certifi", "system"):
            tls = context(mode)
            self.assertTrue(tls.check_hostname)
            self.assertEqual(tls.verify_mode, ssl.CERT_REQUIRED)
            self.assertEqual(tls.minimum_version, ssl.TLSVersion.TLSv1_2)

    def test_response_bound(self):
        body = bytearray(b"x" * MAX_BYTES)
        self.assertFalse(bounded_append(body, b"x"))
        self.assertEqual(len(body), MAX_BYTES)

    async def test_fixed_request(self):
        import httpx

        calls = []

        def handler(request):
            calls.append(request)
            self.assertEqual(str(request.url), URL)
            self.assertNotIn("authorization", request.headers)
            self.assertNotIn("cookie", request.headers)
            return httpx.Response(
                200, json={"id": 4, "geometryType": "esriGeometryPolygon"}
            )

        result = await probe("certifi", lambda tls: httpx.MockTransport(handler))
        self.assertTrue(result["valid_layer_metadata"])
        self.assertEqual(len(calls), 1)

    async def test_redirect_not_followed(self):
        import httpx

        calls = []

        def handler(request):
            calls.append(request)
            return httpx.Response(302, headers={"location": "https://unapproved.test"})

        result = await probe("certifi", lambda tls: httpx.MockTransport(handler))
        self.assertEqual(result["status"], 302)
        self.assertEqual(len(calls), 1)

    async def test_certificate_failure_redacted(self):
        import httpx

        def handler(request):
            error = ssl.SSLCertVerificationError("PRIVATE certificate path")
            error.verify_code = 20
            raise httpx.ConnectError("PRIVATE") from error

        result = await probe("certifi", lambda tls: httpx.MockTransport(handler))
        self.assertEqual(result["verify_code"], 20)
        self.assertNotIn("PRIVATE", json.dumps(result))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(TrustProbeTests)
        return 0 if unittest.TextTestRunner().run(suite).wasSuccessful() else 1

    async def run():
        results = [await probe(mode) for mode in ("certifi", "system")]
        print(
            json.dumps(
                {"utc": datetime.now(timezone.utc).isoformat(), "results": results}
            )
        )
        return 0 if all(r["valid_layer_metadata"] for r in results) else 1

    return asyncio.run(run())


if __name__ == "__main__":
    raise SystemExit(main())
