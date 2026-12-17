"""Read-only release gate for Nginx static files and their HTTP responses."""

import argparse
import hashlib
import json
import os
import stat
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def _mime_matches(path, content_type):
    expected = {
        ".css": {"text/css"},
        ".js": {"text/javascript", "application/javascript"},
        ".mjs": {"text/javascript", "application/javascript"},
        ".svg": {"image/svg+xml"},
        ".png": {"image/png"},
        ".gif": {"image/gif"},
        ".jpg": {"image/jpeg"},
        ".jpeg": {"image/jpeg"},
        ".webp": {"image/webp"},
        ".json": {"application/json", "text/json"},
        ".pdf": {"application/pdf"},
    }.get(Path(path).suffix.lower())
    if expected is not None:
        return content_type in expected
    return content_type != "text/html" or Path(path).suffix.lower() in {".html", ".htm"}


def _probe_asset(base_url, root, relative, url_prefix="/static/"):
    path = root / relative
    url = base_url.rstrip("/") + url_prefix + quote(relative, safe="/")
    request = Request(
        url,
        headers={
            "Accept-Encoding": "identity",
            "Cache-Control": "no-cache",
            "User-Agent": "E187-Deployment-Asset-Check/1.0",
        },
    )
    try:
        with build_opener(NoRedirects()).open(request, timeout=20) as response:
            code = response.status
            mime = response.headers.get_content_type()
            digest = hashlib.file_digest(response, "sha256").hexdigest()
    except HTTPError as error:
        return {"kind": "http-status", "path": relative, "status": error.code}
    except (URLError, OSError, TimeoutError) as error:
        return {"kind": "network", "path": relative, "error": type(error).__name__}
    if code != 200:
        return {"kind": "http-status", "path": relative, "status": code}
    if not _mime_matches(relative, mime):
        return {"kind": "mime", "path": relative, "contentType": mime}
    with path.open("rb") as source:
        expected = hashlib.file_digest(source, "sha256").hexdigest()
    if digest != expected:
        return {"kind": "content", "path": relative}
    return None


def audit_tree(root, *, reader=None):
    root = Path(root)
    failures, entries, files = [], [], []
    if not root.is_dir() or root.is_symlink():
        return [], [{"kind": "invalid-root", "path": str(root)}], 0

    def walk_error(error):
        failures.append({"kind": "unreadable", "path": str(error.filename)})

    for directory, dirs, names in os.walk(root, followlinks=False, onerror=walk_error):
        parent = Path(directory)
        entries.append((parent, True))
        for name in dirs + names:
            path = parent / name
            if path.is_symlink():
                failures.append(
                    {
                        "kind": "unsafe-symlink",
                        "path": path.relative_to(root).as_posix(),
                    }
                )
        for name in names:
            path = parent / name
            if path.is_file() and not path.is_symlink():
                entries.append((path, False))
                files.append(path.relative_to(root).as_posix())
    if reader:
        helper = (
            "import json,os,sys; "
            "items=json.load(sys.stdin); "
            "print(json.dumps([p for p,d in items "
            "if not os.access(p,os.R_OK | (os.X_OK if d else 0))]))"
        )
        response = subprocess.run(
            ["runuser", "-u", reader, "--", "/usr/bin/python3", "-c", helper],
            input=json.dumps([(str(path), directory) for path, directory in entries]),
            capture_output=True,
            text=True,
        )
        if response.returncode:
            failures.append({"kind": "reader-check-failed", "reader": reader})
        else:
            for path in json.loads(response.stdout):
                failures.append(
                    {"kind": "unreadable", "path": str(Path(path).relative_to(root))}
                )
    else:
        for path, directory in [*entries, *((path, True) for path in root.parents)]:
            required = stat.S_IROTH | stat.S_IXOTH if directory else stat.S_IROTH
            if path.stat().st_mode & required != required:
                failures.append({"kind": "unreadable", "path": str(path)})
    return sorted(files), failures, sum(directory for _, directory in entries)


def audit_http(root, files, base_url, *, jobs=4, url_prefix="/static/"):
    parsed = urlsplit(base_url)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
        or (
            parsed.scheme == "http"
            and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
        )
    ):
        raise ValueError("Use a canonical HTTPS origin, or HTTP on localhost")
    with ThreadPoolExecutor(max_workers=max(1, min(jobs, 8))) as executor:
        results = executor.map(
            lambda relative: _probe_asset(base_url, Path(root), relative, url_prefix),
            files,
        )
        return [failure for failure in results if failure is not None]


def audit_release(release, *, reader=None, base_url=None, all_files=False, jobs=4):
    release = Path(release).resolve()
    root = release / "bakerydemo/collect_static"
    files, failures, directories = audit_tree(root, reader=reader)
    selected = []
    try:
        manifest = json.loads((root / "staticfiles.json").read_text(encoding="utf-8"))
        paths = manifest["paths"]
        if not isinstance(paths, dict) or not paths:
            raise ValueError("The manifest must contain asset paths")
        for value in paths.values():
            if (
                not isinstance(value, str)
                or PurePosixPath(value).is_absolute()
                or ".." in PurePosixPath(value).parts
                or "\\" in value
            ):
                failures.append({"kind": "unsafe-manifest-asset", "path": str(value)})
            elif value not in files:
                failures.append({"kind": "missing-manifest-asset", "path": value})
            else:
                selected.append(value)
    except (OSError, ValueError, KeyError) as error:
        failures.append({"kind": "manifest", "error": type(error).__name__})
    checked = 0
    if base_url and not failures:
        selected = files if all_files else sorted(set(selected))
        failures.extend(audit_http(root, selected, base_url, jobs=jobs))
        checked = len(selected)
    return {
        "passed": not failures,
        "release": str(release),
        "staticFiles": len(files),
        "staticDirectories": directories,
        "httpChecked": checked,
        "reader": reader or "public mode bits",
        "failures": failures,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, required=True)
    parser.add_argument(
        "--reader", help="Actual Nginx user; requires runuser privileges"
    )
    parser.add_argument("--base-url", help="Check public HTTP responses after cutover")
    parser.add_argument("--all-files", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args(argv)
    try:
        result = audit_release(
            args.release,
            reader=args.reader,
            base_url=args.base_url,
            all_files=args.all_files,
            jobs=args.jobs,
        )
    except (OSError, ValueError) as error:
        result = {
            "passed": False,
            "failures": [{"kind": "audit-error", "error": type(error).__name__}],
        }
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        args.report.write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
