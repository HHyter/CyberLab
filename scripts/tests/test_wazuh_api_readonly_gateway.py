import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "wazuh-api-readonly-gateway.py"
SPEC = importlib.util.spec_from_file_location("wazuh_api_readonly_gateway", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ReadOnlyGatewayPolicyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.bearer = {"authorization": "Bearer test-token"}

    def test_only_collector_routes_are_approved(self) -> None:
        route, _ = MODULE.authorize_request(
            "POST", "/security/user/authenticate", {"authorization": "Basic dXNlcjpwYXNz"}
        )
        self.assertEqual(route, "authenticate")
        route, _ = MODULE.authorize_request("GET", "/manager/info", self.bearer)
        self.assertEqual(route, "manager_info")
        route, _ = MODULE.authorize_request(
            "GET",
            "/agents?limit=500&offset=0&select=id%2Cname%2Cstatus%2ClastKeepAlive%2Cversion",
            self.bearer,
        )
        self.assertEqual(route, "agents")

    def test_agent_key_and_other_routes_are_denied(self) -> None:
        for path in (
            "/agents/001/key",
            "/agents/000/config/agent/agent",
            "/manager/configuration",
            "/security/users",
        ):
            with self.subTest(path=path), self.assertRaises(MODULE.GatewayRequestError) as error:
                MODULE.authorize_request("GET", path, self.bearer)
            self.assertEqual(error.exception.status, 403)

    def test_agent_query_is_allowlisted_bounded_and_unique(self) -> None:
        bad_targets = (
            "/agents?limit=501&offset=0&select=id%2Cname%2Cstatus%2ClastKeepAlive%2Cversion",
            "/agents?limit=500&offset=10000&select=id%2Cname%2Cstatus%2ClastKeepAlive%2Cversion",
            "/agents?limit=500&offset=0&select=id%2Ckey",
            "/agents?limit=500&limit=1&offset=0&select=id%2Cname%2Cstatus%2ClastKeepAlive%2Cversion",
            "/agents?limit=500&offset=0&select=id%2Cname%2Cstatus%2ClastKeepAlive%2Cversion&pretty=true",
        )
        for target in bad_targets:
            with self.subTest(target=target), self.assertRaises(MODULE.GatewayRequestError):
                MODULE.authorize_request("GET", target, self.bearer)

    def test_methods_bodies_and_authentication_are_restricted(self) -> None:
        cases = (
            ("POST", "/manager/info", self.bearer | {"content-length": "0"}),
            ("GET", "/agents?limit=1&offset=0&select=id%2Cname%2Cstatus%2ClastKeepAlive%2Cversion", self.bearer | {"content-length": "1"}),
            ("POST", "/security/user/authenticate?pretty=true", {"authorization": "Basic dXNlcjpwYXNz"}),
            ("POST", "/security/user/authenticate", {"authorization": "Bearer test-token"}),
            ("GET", "/manager/info", {"authorization": "Basic dXNlcjpwYXNz"}),
        )
        for method, target, headers in cases:
            with self.subTest(method=method, target=target), self.assertRaises(MODULE.GatewayRequestError):
                MODULE.authorize_request(method, target, headers)

    def test_duplicate_http_headers_are_rejected(self) -> None:
        with self.assertRaises(MODULE.GatewayRequestError) as error:
            MODULE.normalize_headers([("Authorization", "Bearer a"), ("authorization", "Bearer b")])
        self.assertEqual(error.exception.status, 400)

    def test_request_target_size_is_bounded(self) -> None:
        with self.assertRaises(MODULE.GatewayRequestError) as error:
            MODULE.authorize_request("GET", "/" + "a" * 2_048, self.bearer)
        self.assertEqual(error.exception.status, 414)

    def test_rate_limit_is_bounded(self) -> None:
        limiter = MODULE.RequestLimiter(limit=2)
        self.assertTrue(limiter.allow("host", now=0.0))
        self.assertTrue(limiter.allow("host", now=1.0))
        self.assertFalse(limiter.allow("host", now=2.0))
        self.assertTrue(limiter.allow("host", now=61.0))


if __name__ == "__main__":
    unittest.main()
