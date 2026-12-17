import gzip
import json
import os
import stat
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from django.test import SimpleTestCase, override_settings
from django.utils.module_loading import import_string


class PublicStaticStorageTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "import json; from bakerydemo.settings.production import STORAGES; "
                "print(json.dumps(STORAGES['staticfiles']))",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        cls.config = json.loads(result.stdout.splitlines()[-1])

    def storage(self, location):
        return import_string(self.config["BACKEND"])(
            location=location,
            base_url="/static/",
            **self.config.get("OPTIONS", {}),
        )

    @override_settings(
        FILE_UPLOAD_PERMISSIONS=0o600,
        FILE_UPLOAD_DIRECTORY_PERMISSIONS=0o700,
    )
    def test_public_static_storage_does_not_inherit_private_upload_permissions(self):
        with TemporaryDirectory() as directory:
            public = self.storage(Path(directory) / "public")
            private = FileSystemStorage(location=Path(directory) / "private")

            self.assertEqual(public.file_permissions_mode, 0o644)
            self.assertEqual(public.directory_permissions_mode, 0o755)
            self.assertEqual(private.file_permissions_mode, 0o600)
            self.assertEqual(private.directory_permissions_mode, 0o700)

    @override_settings(
        FILE_UPLOAD_PERMISSIONS=0o600,
        FILE_UPLOAD_DIRECTORY_PERMISSIONS=0o700,
    )
    def test_collecting_under_private_umask_keeps_compressed_assets_public(self):
        with TemporaryDirectory() as directory:
            root = Path(directory) / "public"
            storage = self.storage(root)
            content = b".example { color: #123456; padding: 1rem; }\n" * 120
            previous_umask = os.umask(0o077)
            try:
                storage.save("css/example.css", ContentFile(content))
                processed = list(
                    storage.post_process(
                        {"css/example.css": (storage, "css/example.css")}
                    )
                )
            finally:
                os.umask(previous_umask)

            self.assertFalse(
                [error for _, _, error in processed if isinstance(error, Exception)]
            )
            compressed = root / "css/example.css.gz"
            self.assertTrue(compressed.exists())
            self.assertEqual(gzip.decompress(compressed.read_bytes()), content)
            manifest = json.loads((root / "staticfiles.json").read_text())
            self.assertIn("css/example.css", manifest["paths"])
            if os.name != "nt":
                for path in [root, *root.rglob("*")]:
                    with self.subTest(path=path.relative_to(root)):
                        expected = 0o755 if path.is_dir() else 0o644
                        self.assertEqual(stat.S_IMODE(path.stat().st_mode), expected)
