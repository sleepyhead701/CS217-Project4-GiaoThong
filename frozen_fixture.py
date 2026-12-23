"""Verify historical fixtures without authorizing the frozen live runner."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import os
import subprocess

import run_it100_v11 as it


# Source-only historical fixtures. Never patch the live runner or its manifest.
V2_COMMIT = "c61c4da7cb9559910309050dbbf09f024e2c91b5"


# On Windows, patch.dict(os.environ, ...) drops empty values on restore.
# Preserve inherited empty Git settings without saving any credentials.
_EMPTY_SETTINGS = {k: "" for k, v in os.environ.items() if k.startswith("GIT_CONFIG_VALUE_") and not v}


def original_source(name):
    env = {**_EMPTY_SETTINGS, **os.environ, "GIT_NO_LAZY_FETCH": "1"}
    return subprocess.check_output(["git", "cat-file", "blob", f"{V2_COMMIT}:{name}"], cwd=it.ROOT, env=env)


def frozen_dataset():
    with TemporaryDirectory() as folder:
        root = Path(folder)
        for name in it.read(it.FREEZE):
            original = it.ROOT/"review_v1"/"frozen_sources"/(name+".txt")
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            source = original if original.is_file() else it.ROOT/name
            # The v1.1 and v2 manifests pin the same llm.py.
            path.write_bytes(original_source(name) if name == "llm.py" else source.read_bytes())
        # Only the manifest check uses this isolated tree. The actual dataset,
        # changes and blind file still come from their original paths.
        with patch.object(it, "ROOT", root):
            return it.verify()
