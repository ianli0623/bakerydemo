import http.client
import importlib.util
import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

ROOT = Path(__file__).resolve().parents[3]


@skipUnless(
    os.name == "posix" and importlib.util.find_spec("gunicorn") is not None,
    "Gunicorn process integration tests require Linux/macOS and requirements/server.txt",
)
class GunicornServerTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.temporary = TemporaryDirectory()
        cls.addClassCleanup(cls.temporary.cleanup)
        directory = Path(cls.temporary.name)
        (directory / "server_fixture.py").write_text(
            "import json\n"
            "def application(environ, start_response):\n"
            "    length = int(environ.get('CONTENT_LENGTH') or 0)\n"
            "    result = {\n"
            "        'scheme': environ['wsgi.url_scheme'],\n"
            "        'path': environ['PATH_INFO'],\n"
            "        'script': environ.get('SCRIPT_NAME', ''),\n"
            "        'body': environ['wsgi.input'].read(length).decode(),\n"
            "    }\n"
            "    body = json.dumps(result).encode()\n"
            "    start_response('200 OK', [('Content-Type', 'application/json'),\n"
            "                               ('Content-Length', str(len(body)))])\n"
            "    return [body]\n",
            encoding="utf-8",
        )
        cls.log = (directory / "gunicorn.log").open("w+")
        cls.addClassCleanup(cls.log.close)
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            cls.port = listener.getsockname()[1]
        environment = os.environ.copy()
        for key in (
            "GUNICORN_CMD_ARGS",
            "PORT",
            "GUNICORN_BIND",
            "WEB_CONCURRENCY",
            "GUNICORN_THREADS",
            "FORWARDED_ALLOW_IPS",
        ):
            environment.pop(key, None)
        cls.process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "gunicorn",
                "--config",
                str(ROOT / "etc/gunicorn.conf.py"),
                "--chdir",
                str(directory),
                "--bind",
                f"127.0.0.1:{cls.port}",
                "server_fixture:application",
            ],
            env=environment,
            stdout=cls.log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        cls.addClassCleanup(cls.stop_server)
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            if cls.process.poll() is not None:
                cls.log.seek(0)
                raise AssertionError(cls.log.read())
            try:
                with socket.create_connection(("127.0.0.1", cls.port), timeout=0.2):
                    return
            except OSError:
                time.sleep(0.05)
        raise AssertionError("Gunicorn did not start within 20 seconds")

    @classmethod
    def stop_server(cls):
        if cls.process.poll() is None:
            cls.process.terminate()
            try:
                cls.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(cls.process.pid, signal.SIGKILL)
                cls.process.wait(timeout=5)

    def request(self, method="GET", body=None, headers=None, source="127.0.0.1"):
        connection = http.client.HTTPConnection(
            "127.0.0.1",
            self.port,
            timeout=5,
            source_address=(source, 0),
        )
        try:
            connection.request(method, "/health", body=body, headers=headers or {})
            response = connection.getresponse()
            self.assertEqual(response.status, 200)
            return json.loads(response.read())
        finally:
            connection.close()

    def test_wsgi_application_receives_requests_and_post_bodies(self):
        result = self.request("POST", body="message=hello")

        self.assertEqual(result["body"], "message=hello")
        self.assertEqual(result["path"], "/health")
        self.assertEqual(result["scheme"], "http")

    def test_local_proxy_can_report_https(self):
        result = self.request(headers={"X-Forwarded-Proto": "https"})

        self.assertEqual(result["scheme"], "https")

    def test_untrusted_peer_cannot_spoof_https(self):
        result = self.request(
            headers={"X-Forwarded-Proto": "https"}, source="127.0.0.2"
        )

        self.assertEqual(result["scheme"], "http")

    def test_headers_cannot_replace_wsgi_routing_variables(self):
        result = self.request(
            headers={"SCRIPT_NAME": "/injected", "PATH_INFO": "/injected"}
        )

        self.assertEqual(result["path"], "/health")
        self.assertEqual(result["script"], "")

    def test_ambiguous_content_lengths_are_rejected(self):
        request = (
            b"POST /health HTTP/1.1\r\nHost: localhost\r\n"
            b"Content-Length: 1\r\nContent-Length: 2\r\n"
            b"Connection: close\r\n\r\nx"
        )
        with socket.create_connection(("127.0.0.1", self.port), timeout=5) as client:
            client.sendall(request)
            response = client.recv(1024)

        self.assertIn(b" 400 ", response.split(b"\r\n", 1)[0])
