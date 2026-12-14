"""Development-only, fixed-endpoint curl-cffi TLS comparison; never fetch geometry."""

import argparse
import ipaddress
import json
import signal
import socket
import unittest
from contextlib import closing
from datetime import datetime, timezone

HOST = "services7.arcgis.com"
URL = (
    f"https://{HOST}/n1YM8pTrFmm7L4hs/ArcGIS/rest/services/"
    "USACE_International_Boundary_WebmapNew/FeatureServer/4?f=json"
)
MAX_BYTES = 100_000


def public_addresses(answers):
    addresses = sorted({answer[4][0] for answer in answers})
    if not addresses:
        raise ValueError("DNS_EMPTY")
    for value in addresses:
        address = ipaddress.ip_address(value)
        if address.version == 6 and address.ipv4_mapped:
            address = address.ipv4_mapped
        if not address.is_global or address.is_multicast or address.is_reserved:
            raise ValueError("DESTINATION_DENIED")
    return addresses


def bounded_writer(body, chunk):
    if len(body) + len(chunk) > MAX_BYTES:
        return 0  # libcurl aborts transfer with WRITE_ERROR; never buffers excess.
    body.extend(chunk)
    return len(chunk)


def options(opt, ip, writer):
    target = f"[{ip}]" if ":" in ip else ip
    return {
        opt.URL: URL,
        opt.RESOLVE: [f"{HOST}:443:{target}"],
        opt.PROXY: "",
        opt.NOPROXY: "*",
        opt.NETRC: 0,
        opt.FOLLOWLOCATION: 0,
        opt.MAXREDIRS: 0,
        opt.PROTOCOLS_STR: "https",
        opt.REDIR_PROTOCOLS_STR: "https",
        opt.SSL_VERIFYPEER: 1,
        opt.SSL_VERIFYHOST: 2,
        opt.SSLVERSION: 6,
        opt.HTTP_VERSION: 3,  # HTTP/2 over TLS, never HTTP/3 UDP.
        opt.CONNECTTIMEOUT: 8,
        opt.TIMEOUT: 25,
        opt.MAXFILESIZE: MAX_BYTES,
        opt.WRITEFUNCTION: writer,
    }


def probe(mode, ip):
    from curl_cffi import Curl, CurlError, CurlInfo, CurlOpt

    body = bytearray()
    with closing(Curl()) as curl:
        if mode == "chrome124" and curl.impersonate("chrome124", False) != 0:
            return {"mode": mode, "error": "IMPERSONATION_UNAVAILABLE"}
        for key, value in options(
            CurlOpt, ip, lambda chunk: bounded_writer(body, chunk)
        ).items():
            curl.setopt(key, value)
        result = {"mode": mode, "tls_verification": True}
        try:
            curl.perform()
        except CurlError as error:
            result["curl_error_code"] = int(error.code)
        result.update(
            status=int(curl.getinfo(CurlInfo.RESPONSE_CODE)),
            verify_code=int(curl.getinfo(CurlInfo.SSL_VERIFYRESULT)),
            response_bytes=len(body),
        )
        try:
            data = json.loads(body)
            result["valid_layer_metadata"] = (
                result["status"] == 200
                and isinstance(data, dict)
                and "error" not in data
                and type(data.get("id")) is int
                and data["id"] == 4
                and data.get("geometryType") == "esriGeometryPolygon"
            )
        except (ValueError, UnicodeError):
            result["valid_layer_metadata"] = False
        return result


class ProbeTests(unittest.TestCase):
    def test_addresses(self):
        for value in ["127.0.0.1", "100.64.1.1", "::1", "::ffff:127.0.0.1"]:
            with self.assertRaises(ValueError):
                public_addresses([(0, 0, 0, "", (value, 443))])
        self.assertEqual(
            public_addresses([(0, 0, 0, "", ("8.8.8.8", 443))]), ["8.8.8.8"]
        )

    def test_byte_bound(self):
        body = bytearray(b"a" * MAX_BYTES)
        self.assertEqual(bounded_writer(body, b"x"), 0)
        self.assertEqual(len(body), MAX_BYTES)

    def test_transport_options(self):
        from types import SimpleNamespace

        keys = [
            "URL",
            "RESOLVE",
            "PROXY",
            "NOPROXY",
            "NETRC",
            "FOLLOWLOCATION",
            "MAXREDIRS",
            "PROTOCOLS_STR",
            "REDIR_PROTOCOLS_STR",
            "SSL_VERIFYPEER",
            "SSL_VERIFYHOST",
            "SSLVERSION",
            "HTTP_VERSION",
            "CONNECTTIMEOUT",
            "TIMEOUT",
            "MAXFILESIZE",
            "WRITEFUNCTION",
        ]
        opt = SimpleNamespace(**{key: key for key in keys})
        values = options(opt, "8.8.8.8", None)
        self.assertEqual(values["SSL_VERIFYPEER"], 1)
        self.assertEqual(values["SSL_VERIFYHOST"], 2)
        self.assertEqual(values["FOLLOWLOCATION"], 0)
        self.assertEqual(values["PROXY"], "")
        self.assertEqual(values["RESOLVE"], [f"{HOST}:443:8.8.8.8"])
        self.assertEqual(values["URL"], URL)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(ProbeTests)
        return 0 if unittest.TextTestRunner().run(suite).wasSuccessful() else 1
    try:
        import curl_cffi

        if curl_cffi.__version__ != "0.17.1":
            print(json.dumps({"error": "REQUIRES_CURL_CFFI_0_17_1"}))
            return 1

        def deadline(*unused):
            raise TimeoutError

        signal.signal(signal.SIGALRM, deadline)
        signal.alarm(10)
        addresses = public_addresses(
            socket.getaddrinfo(HOST, 443, type=socket.SOCK_STREAM)
        )
        signal.alarm(60)
        results = [probe(mode, addresses[0]) for mode in ("ordinary", "chrome124")]
        print(
            json.dumps(
                {
                    "utc": datetime.now(timezone.utc).isoformat(),
                    "package": "curl-cffi==0.17.1",
                    "results": results,
                }
            )
        )
        return 0 if all(r.get("valid_layer_metadata") for r in results) else 1
    except (ImportError, OSError, ValueError, TimeoutError) as error:
        print(json.dumps({"error_type": type(error).__name__, "details": "withheld"}))
        return 1
    finally:
        signal.alarm(0)


if __name__ == "__main__":
    raise SystemExit(main())
