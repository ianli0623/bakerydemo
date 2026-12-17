import os

from whitenoise.compress import Compressor
from whitenoise.storage import CompressedManifestStaticFilesStorage


class PublicStaticCompressor(Compressor):
    def __init__(self, *args, file_permissions_mode=0o644, **kwargs):
        self.file_permissions_mode = file_permissions_mode
        super().__init__(*args, **kwargs)

    def write_data(self, path, data, suffix, stat_result):
        filename = super().write_data(path, data, suffix, stat_result)
        os.chmod(filename, self.file_permissions_mode)
        return filename


class PublicStaticFilesStorage(CompressedManifestStaticFilesStorage):
    """Keep public assets readable independently of private upload/build modes."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("file_permissions_mode", 0o644)
        kwargs.setdefault("directory_permissions_mode", 0o755)
        super().__init__(*args, **kwargs)

    def create_compressor(self, **kwargs):
        return PublicStaticCompressor(
            file_permissions_mode=self.file_permissions_mode, **kwargs
        )
