"""The setup downloads the assistant once, only after a yes, and brings the person to the place where they ask."""

from __future__ import annotations

import hashlib
import io
import os
import socket
import socketserver
import sys
import threading
import unittest
import urllib.error
from http.server import BaseHTTPRequestHandler
from unittest import mock

import test_assist
from test_assist import ROOT, assist


class TestSetup(test_assist.Assistant):
    """The setup, with a small file in the place of the model."""

    def test_installs_only_the_expected_model(self) -> None:
        """A changed file is refused, leaves nothing behind and starts nothing."""
        sample = self.home / "sample.gguf"
        sample.write_bytes(b"GGUF-test")
        setup = ("setup", "--yes", "--url", sample.as_uri(), "--sha256")
        with self.assertRaisesRegex(SystemExit, "damaged or changed"):
            self.run_assist(*setup, "0" * 64)
        self.assertEqual(list(self.model.parent.iterdir()), [])
        self.assertFalse((self.home / "activation").exists())

        digest = hashlib.sha256(sample.read_bytes()).hexdigest()
        self.assertIn("complete and correct", self.run_assist(*setup, digest))
        self.assertEqual(self.model.read_bytes(), b"GGUF-test")
        self.assertEqual(
            (self.home / "activation").read_text(encoding="utf-8"),
            "--user --quiet enable --now beonux-ai.service\n",
        )

        sample.unlink()
        self.assertIn("already downloaded", self.run_assist(*setup, digest))

    def test_the_launcher_opens_when_the_download_is_finished(self) -> None:
        """A person on a MacBook read that it was ready, and did not know what to do next."""
        sample = self.home / "sample.gguf"
        sample.write_bytes(b"GGUF-test")
        setup = ("setup", "--yes", "--url", sample.as_uri(), "--sha256", hashlib.sha256(b"GGUF-test").hexdigest())
        self.desktop_says("LAUNCHER_OPEN_QUERY_SUCCESS")
        # The second time the model is there already. Nobody has to press Enter to close the window.
        for _ in range(2):
            with mock.patch.object(sys, "stdin", None):
                shown = self.run_assist(*setup, "--window")
            self.assertTrue(shown.endswith("The launcher is open: type your question.\n"), shown)
        self.assertEqual((self.home / "opened").read_text(encoding="utf-8"), "ipc call launcher openQuery ? \n" * 2)
        self.desktop_says("No running DankMaterialShell instances found")
        self.assertIn("type ? and your question", self.run_assist(*setup))
        with mock.patch.object(assist.subprocess, "run", side_effect=FileNotFoundError):
            self.assertFalse(assist.launcher_opens(), "a computer without the desktop")

    def test_downloads_only_after_a_yes(self) -> None:
        """Opening the app is no yes, and neither is silence."""
        sample = self.home / "sample.gguf"
        sample.write_bytes(b"GGUF-test")
        digest = hashlib.sha256(sample.read_bytes()).hexdigest()
        setup = ("setup", "--url", sample.as_uri(), "--sha256", digest)
        for answer in ("\n", "n\n", "what\n", ""):
            with mock.patch.object(sys, "stdin", io.StringIO(answer)):
                shown = self.run_assist(*setup)
            self.assertIn("1.12 GB", shown)
            self.assertIn("Nothing was downloaded", shown)
            self.assertFalse(self.model.exists())
            self.assertFalse((self.home / "activation").exists())
        with mock.patch.object(sys, "stdin", io.StringIO("Oui\n")), mock.patch.dict(os.environ, {"LC_ALL": "fr_FR.UTF-8"}):
            shown = self.run_assist(*setup)
        self.assertIn("\r100 %\n", shown, "how far it is")
        self.assertIn("Beonux AI est prêt.", shown)
        self.assertTrue(self.model.exists())

    def test_says_so_when_the_download_cannot_start(self) -> None:
        """Without a connection, people read what to do and not a Python error."""
        missing = (self.home / "missing.gguf").as_uri()
        with self.assertRaisesRegex(SystemExit, "Check your internet connection"):
            self.run_assist("setup", "--yes", "--url", missing)
        self.assertEqual(list(self.model.parent.iterdir()), [])

    def site(self, answers: list) -> str:
        """A server that answers each question with the next of these: a number, or some bytes and how many it promised."""
        self.wished: list[str | None] = []

        class Site(BaseHTTPRequestHandler):
            wished = self.wished

            def do_GET(self) -> None:
                self.wished.append(self.headers["Range"])
                code, promised, data = answers.pop(0)
                self.send_response(code)
                self.send_header("Content-Length", str(promised))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *_args: object) -> None:
                """Stay quiet."""

        server = socketserver.TCPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_address[1]}/model"

    def test_a_download_goes_on_after_the_connection_was_lost(self) -> None:
        """From where it was, and from the start when the server cannot do that."""
        for answers, wished in (
            ([(503, 0, b""), (200, 9, b"GGUF-"), (206, 4, b"test")], [None, None, "bytes=5-"]),
            ([(200, 9, b"GGUF-"), (200, 9, b"GGUF-test")], [None, "bytes=5-"]),
        ):
            self.model.unlink(missing_ok=True)
            url, digest = self.site(answers), hashlib.sha256(b"GGUF-test").hexdigest()
            with mock.patch.object(assist, "TRIES", (0, 0)):
                shown = self.run_assist("setup", "--yes", "--url", url, "--sha256", digest)
            self.assertIn("Trying again", shown)
            self.assertEqual((self.wished, self.model.read_bytes()), (wished, b"GGUF-test"))

    def test_a_download_ends_when_no_try_helps(self) -> None:
        """What is not there is not asked for again, and a name that is not found is said to be so."""
        url = self.site([(404, 0, b"")])
        with self.assertRaisesRegex(SystemExit, "Check your internet connection"):
            self.run_assist("setup", "--yes", "--url", url)
        self.assertEqual(len(self.wished), 1)
        unknown = urllib.error.URLError(socket.gaierror(-3, "Temporary failure in name resolution"))
        with (
            mock.patch.object(assist, "TRIES", (0, 0)),
            mock.patch.object(assist, "fetch", side_effect=unknown) as fetch,
            self.assertRaisesRegex(SystemExit, "address of the model could not be found"),
        ):
            self.run_assist("setup", "--yes")
        self.assertEqual(fetch.call_count, 3)
        self.assertEqual(list(self.model.parent.iterdir()), [])

    def test_its_window_stays_until_the_last_words_are_read(self) -> None:
        """It closed at once, whether all was well or not."""
        missing = (self.home / "missing.gguf").as_uri()
        with mock.patch.object(sys, "stdin", io.StringIO("\n")), mock.patch.dict(os.environ, {"LC_ALL": "fr_FR.UTF-8"}):
            shown = self.run_assist("setup", "--yes", "--window", "--url", missing)
        self.assertIn("Vérifiez votre connexion Internet", shown)
        self.assertTrue(shown.endswith("Appuyez sur Entrée pour fermer cette fenêtre. "), shown)
        # Both places that open it start the program itself. A command between quotes was read differently by each of them.
        entry = (ROOT / "usr/share/applications/beonux-ai-setup.desktop").read_text(encoding="utf-8")
        self.assertIn("\nExec=beonux-terminal -e beonux-assist setup --window\n", entry)
        launcher = (ROOT / "shell/PLUGINS/BeonuxAI/BeonuxAILauncher.qml").read_text(encoding="utf-8")
        self.assertIn('"exec:beonux-terminal -e beonux-assist setup --window"', launcher)

    def test_reads_a_large_model_in_parts(self) -> None:
        """The real model is 1.12 GB, so it is never read at once."""
        self.model.parent.mkdir(parents=True)
        self.model.write_bytes(b"0" * 10_000_001)
        digest = hashlib.sha256(self.model.read_bytes()).hexdigest()
        self.assertIn("already downloaded", self.run_assist("setup", "--sha256", digest))


if __name__ == "__main__":
    unittest.main()
