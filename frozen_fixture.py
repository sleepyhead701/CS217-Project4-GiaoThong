"""Verify historical fixtures without authorizing the frozen live runner."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import run_it100_v11 as it


def frozen_dataset():
    with TemporaryDirectory() as folder:
        root = Path(folder)
        for name in it.read(it.FREEZE):
            original = it.ROOT/"review_v1"/"frozen_sources"/(name+".txt")
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            source = original if original.is_file() else it.ROOT/name
            path.write_bytes(source.read_bytes())
        # Only the manifest check uses this isolated tree. The actual dataset,
        # changes and blind file still come from their original paths.
        with patch.object(it, "ROOT", root):
            return it.verify()
