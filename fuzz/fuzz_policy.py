"""Fuzz target for the permissions file. Runs under ClusterFuzzLite; the tests replay its seeds."""

from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
from importlib.machinery import SourceFileLoader
from pathlib import Path

try:
    import atheris
except ImportError:
    atheris = None

HERE = Path(__file__).resolve().parent


def load_assist():
    """Load the command: the copy that the fuzzing build makes, or the file itself."""
    if atheris is not None:
        with atheris.instrument_imports():
            import beonux_assist

        return beonux_assist
    path = str(HERE.parent / "usr/bin/beonux-assist")
    loader = SourceFileLoader("beonux_assist", path)
    module = importlib.util.module_from_spec(
        importlib.util.spec_from_loader("beonux_assist", loader)
    )
    loader.exec_module(module)
    return module


assist = load_assist()


def check(data: bytes) -> None:
    """Whatever the file holds, every permission has a value afterwards."""
    with tempfile.TemporaryDirectory() as folder:
        os.environ["XDG_CONFIG_HOME"] = folder
        path = assist.policy_path()
        path.parent.mkdir(parents=True)
        path.write_bytes(data)
        policy = assist.load_policy()
    missing = {
        "offline_only",
        "allow_file_read",
        "allow_settings_write",
        "allow_command_suggest",
        "local_endpoint",
        "excluded_paths",
    } - set(policy)
    if missing:
        raise ValueError(f"no value for {missing}")


def main() -> None:
    """Run the fuzzer."""
    atheris.Setup(sys.argv, check)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
