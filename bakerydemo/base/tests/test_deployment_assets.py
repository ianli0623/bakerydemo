import json
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest import TestCase, skipIf

from deploy.verify_static_assets import audit_release


class DeploymentAssetChecksTests(TestCase):
    def setUp(self):
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.release = Path(self.temporary.name)
        self.release.chmod(0o755)
        self.static = self.release / "bakerydemo/collect_static"
        self.static.mkdir(parents=True)
        self.css = self.static / "example.123.css"
        self.css.write_bytes(b"body { color: navy; }")
        (self.static / "staticfiles.json").write_text(
            json.dumps({"paths": {"example.css": "example.123.css"}})
        )
        for path in [self.release / "bakerydemo", self.static]:
            path.chmod(0o755)
        for path in self.static.iterdir():
            path.chmod(0o644)
        self.response_status = 200
        self.response_type = "text/css"
        self.response_body = self.css.read_bytes()
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(owner.response_status)
                self.send_header("Content-Type", owner.response_type)
                self.send_header("Content-Length", str(len(owner.response_body)))
                self.end_headers()
                self.wfile.write(owner.response_body)

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.close_server)
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def close_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def audit(self):
        return audit_release(self.release, base_url=self.base_url)

    def test_readable_assets_with_correct_response_pass(self):
        result = self.audit()

        self.assertTrue(result["passed"], result["failures"])
        self.assertEqual(result["httpChecked"], 1)

    def test_html_error_disguised_as_http_success_blocks_deployment(self):
        self.response_type = "text/html"
        self.response_body = b"<html>Forbidden</html>"

        result = self.audit()

        self.assertFalse(result["passed"])
        self.assertIn("mime", {failure["kind"] for failure in result["failures"]})

    def test_wrong_body_with_correct_mime_blocks_deployment(self):
        self.response_body = b"this is not the deployed stylesheet"

        result = self.audit()

        self.assertFalse(result["passed"])
        self.assertIn("content", {failure["kind"] for failure in result["failures"]})

    def test_forbidden_assets_block_deployment(self):
        self.response_status = 403
        self.response_type = "text/html"

        result = self.audit()

        self.assertFalse(result["passed"])
        self.assertIn(
            "http-status", {failure["kind"] for failure in result["failures"]}
        )

    def test_missing_manifest_file_blocks_deployment(self):
        self.css.unlink()

        result = self.audit()

        self.assertFalse(result["passed"])
        self.assertEqual(result["httpChecked"], 0)
        self.assertIn(
            "missing-manifest-asset",
            {failure["kind"] for failure in result["failures"]},
        )

    @skipIf(os.name == "nt", "POSIX permissions are verified by the Linux server tests")
    def test_private_directory_blocks_deployment_without_changing_permissions(self):
        self.static.chmod(0o700)

        result = self.audit()

        self.assertFalse(result["passed"])
        self.assertIn("unreadable", {failure["kind"] for failure in result["failures"]})
        self.assertEqual(self.static.stat().st_mode & 0o777, 0o700)

    def test_cli_exits_nonzero_for_broken_assets(self):
        self.response_status = 403
        script = Path(__file__).resolve().parents[3] / "deploy/verify_static_assets.py"

        response = subprocess.run(
            [
                sys.executable,
                str(script),
                "--release",
                str(self.release),
                "--base-url",
                self.base_url,
            ],
            capture_output=True,
            text=True,
        )

        self.assertEqual(response.returncode, 1)
        self.assertFalse(json.loads(response.stdout)["passed"])
