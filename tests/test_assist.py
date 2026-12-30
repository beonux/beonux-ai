"""The assistant answers without a model, keeps permissions, and installs only a model it can verify."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import re
import runpy
import socket
import socketserver
import sys
import tempfile
import threading
import types
import unittest
import urllib.error
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "fuzz"))

import fuzz_policy

assist = fuzz_policy.assist
SERVICE = ROOT / "usr/lib/systemd/user/beonux-ai.service"


SHORTCUTS = "binds {\n" + "".join(
    f'    {keys} repeat=false hotkey-overlay-title="{title}" {{ act; }}\n'
    for keys, title in (
        ("Mod+Space", "Launcher"),
        ("Mod+Escape", "Lock the screen"),
        ("Mod+Ctrl+Q", "Lock the screen"),
        ("Mod+Q", "Close the window"),
        ("Ctrl+Alt+Delete", "Power menu"),
        ("Mod+Tab", "Overview"),
        ("Mod+Alt+Left", "Go to the window on the left"),
        ("Mod+Alt+Right", "Go to the window on the right"),
        ("Mod+M", "Put the window into the dock"),
        ("Mod+Alt+F", "Make the window as wide as the screen"),
        ("Mod+Ctrl+F", "Fill the screen with the window"),
        ("Mod+Alt+R", "Change the width of the window"),
        ("Mod+Alt+Ctrl+Left", "Move the window left"),
        ("Mod+Alt+Ctrl+Right", "Move the window right"),
        ("Mod+Alt+Page_Up", "Go to the workspace above"),
        ("Mod+Alt+Page_Down", "Go to the workspace below"),
        ("Mod+Alt+Ctrl+Page_Down", "Take the window to the workspace below"),
        ("Mod+Alt+D", "Show the desktop"),
        ("Print", "Take a picture of a part of the screen"),
        ("Ctrl+Print", "Take a picture of the screen"),
        ("Alt+Print", "Take a picture of the window"),
        ("Mod+Alt+V", "Clipboard"),
        ("Mod+Return", "Terminal"),
        ("Mod+Alt+E", "Files"),
        ("Mod+Alt+I", "Notifications"),
    )
)


class TestAssist(unittest.TestCase):
    """Each test has a home folder of its own, and a systemctl that only writes down what it was asked."""

    def setUp(self) -> None:
        """Make the home folder."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.model = self.home / "data/beonux/models/default.gguf"
        manager = self.home / "systemctl"
        manager.write_text('#!/bin/sh\necho "$@" >> "$HOME/activation"\n', encoding="utf-8")
        manager.chmod(0o755)
        env = {
            "HOME": str(self.home),
            "XDG_CONFIG_HOME": str(self.home / "config"),
            "XDG_DATA_HOME": str(self.home / "data"),
            "XDG_RUNTIME_DIR": str(self.home),
            "PATH": f"{self.home}{os.pathsep}{os.environ['PATH']}",
        }
        patched = mock.patch.dict(os.environ, env)
        patched.start()
        self.addCleanup(patched.stop)

    def write_policy(self, policy: dict) -> None:
        """Save a permissions file."""
        path = self.home / "config/beonux/ai-policy.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(policy), encoding="utf-8")

    def run_assist(self, *args: str) -> str:
        """Run the command and return what it prints."""
        out = io.StringIO()
        with (
            mock.patch.object(sys, "argv", ["beonux-assist", *args]),
            contextlib.redirect_stdout(out),
        ):
            self.assertEqual(assist.main(), 0)
        return out.getvalue()

    def model_that_says(self, answer: bytes, loading: float = 0) -> list[dict]:
        """Stand in for llama-server on this computer, which first refuses `loading` questions. Returns those it gets."""
        asked: list[dict] = []

        class Model(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                asked.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.send_response(503 if len(asked) <= loading else 200)
                self.end_headers()
                self.wfile.write(answer)

            def log_message(self, *_args: object) -> None:
                """Stay quiet."""

        place = assist.model_socket()
        place.parent.mkdir()
        server = socketserver.UnixStreamServer(str(place), Model)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return asked

    def test_answers_without_a_model(self) -> None:
        """The built-in list answers, and a missing search tool is not an error."""
        answer = json.loads(self.run_assist("ask", "verity", "--json"))
        self.assertEqual(answer["source"], "help")
        self.assertIn("dm-verity", answer["answer"])
        self.assertEqual(answer["related"], [])
        self.assertIn("I do not know", self.run_assist("ask", "something", "else"))
        with mock.patch.dict(os.environ, {"LC_ALL": "fr_FR.UTF-8"}):
            self.assertIn("Je ne sais pas", self.run_assist("ask", "autre", "chose"))

    def test_uses_the_model_when_there_is_one(self) -> None:
        """The model's own words come back, and only this computer is asked."""
        asked = self.model_that_says(b'{"choices": [{"message": {"content": " Hello. "}}]}')
        answer = json.loads(self.run_assist("ask", "hi", "--json"))
        self.assertEqual((answer["source"], answer["answer"]), ("local-llm", "Hello."))
        self.assertEqual(asked[0]["messages"][1]["content"], "hi")
        self.assertIn("[Beonux AI] Hello.", self.run_assist("suggest", "dis"))

    def test_answers_about_beonux_from_the_sheet(self) -> None:
        """The model invented an app drawer, a power button and an App Store. It is not even asked."""
        asked = self.model_that_says(b'{"choices": [{"message": {"content": "Tap it."}}]}')
        share = self.with_shortcuts()
        for question, answer in (
            ("How do I open an app?", "Super+Space"),
            ("How do I lock the screen?", "Super+Escape"),
            ("How do I close a window?", "Super+Q"),
            ("How do I install an app?", "Bazaar"),
            ("How do I update Beonux?", "Software Update"),
            ("Comment ouvrir une application ?", "Super+Espace"),
            ("Comment verrouiller l'écran ?", "Super+Échap"),
            ("Comment fermer une fenêtre ?", "Super+Q"),
            ("Comment installer une application ?", "Ouvrez Bazaar"),
            ("Comment mettre à jour Beonux ?", "Mise à jour logicielle"),
            ("how can I quit a program", "Super+Q"),
            ("I want to get rid of an app", "Open Bazaar"),
            ("make the text bigger", "System Settings, Appearance"),
            ("Comment quitter un logiciel ?", "Super+Q"),
            ("agrandir les caractères", "Apparence"),
            ("How do I close a window in tkinter?", "I am not sure. This is what I know: Press Super+Q"),
        ):
            with self.subTest(question=question):
                self.assertIn(answer, self.run_assist("ask", question))
        # A person changed the key, so the answer changes too.
        config = share / "niri/config.kdl"
        config.write_text(config.read_text(encoding="utf-8").replace("Mod+Q", "Mod+W"), encoding="utf-8")
        self.assertIn("Super+W", self.run_assist("ask", "close window"))
        self.assertEqual(asked, [])
        # Other questions go to the model, and one without a fact for its key too.
        config.unlink()
        for question in ("What is the capital of France?", "close window"):
            self.assertEqual(self.run_assist("ask", question), "Tap it.\n")
        self.assertIn("do not know", asked[0]["messages"][0]["content"])

    def test_knows_what_people_ask(self) -> None:
        """Questions of a person at a real image, which got "I do not know"."""
        self.with_shortcuts()
        privacy, sound, bright = "Beonux sends its makers nothing", "volume", "slider for brightness"
        for question, answer in (
            ("my screen is too bright", bright),
            ("the sound is gone", sound),
            ("make it louder", sound),
            ("where are my downloads", "open Files"),
            ("downloads folder", "open Files"),
            ("where do I find my files", "open Files"),
            ("I want it to stop at night, less blue", "Night light"),
            ("add a second person", "System Settings, Users"),
            ("open the calendar", "Click the clock"),
            ("set an alarm", "no alarm or timer yet"),
            ("install firefox", "Bazaar"),
            ("my wifi does not work", "System Settings, Wi-Fi"),
            ("switch between windows", "to see all windows"),
            ("language to french", "System Settings, General"),
            ("does beonux show ads", "no advertising of its own"),
            ("who can read what I type here", privacy),
            ("do you send my questions to the internet", privacy),
            ("le son ne marche plus", "curseur du volume"),
            ("où sont mes téléchargements", "ouvrir Fichiers"),
            ("y a-t-il de la publicité", "aucune publicité"),
            ("baisser la luminosité", "curseur de luminosité"),
            ("imprimer une page", "Paramètres système, Imprimantes"),
            ("passer en mode sombre", "Paramètres système, Apparence"),
            ("qui peut lire ce que j'écris ici", "n’envoie rien"),
        ):
            with self.subTest(question=question):
                known = assist.from_the_sheet(question)
                self.assertIsNotNone(known)
                self.assertIn(answer, known[0])
        for question in ("write an email to my boss", "17 times 23", "how do you say hello in french", "écris un poème"):
            self.assertIsNone(assist.from_the_sheet(question), question)

    def test_a_word_of_both_languages_is_in_that_of_the_computer(self) -> None:
        """"internet" on a French computer was answered in English."""
        for language, question, answer in (
            ("fr_FR.UTF-8", "internet", "Ouvrez"),
            ("fr_FR.UTF-8", "how do i connect to the internet", "Open"),
            ("C.UTF-8", "internet", "Open"),
            ("C.UTF-8", "comment connecter le wifi", "Ouvrez"),
        ):
            with self.subTest(question=question), mock.patch.dict(os.environ, {"LC_ALL": language}):
                self.assertTrue(assist.from_the_sheet(question)[0].startswith(answer))

    def test_no_model_promises_what_happens_with_data(self) -> None:
        """It said that nothing is sent. The weather, the time and new versions are asked for."""
        asked = self.model_that_says(b'{"choices": [{"message": {"content": "Nothing is sent."}}]}')
        for question in ("Does Beonux send my data to anyone?", "is there any telemetry in this thing", "Do you spy on people?"):
            self.assertIn("open-meteo.com", self.run_assist("ask", question))
        self.assertIn("quelques serveurs", self.run_assist("ask", "Est-ce que Beonux envoie mes données à quelqu'un ?"))
        self.assertEqual(asked, [])
        for question in ("What does Beonux send over the internet?", "What does this computer send?", "Which servers does Beonux contact?",
                         "Is Beonux private?", "Est-ce que Beonux me suit ?", "Qu’est-ce que Beonux envoie sur Internet ?",
                         "Quels serveurs contacte Beonux ?", "Beonux est-il privé ?"):
            self.assertIn("open-meteo.com", (assist.from_the_sheet(question) or [""])[0], question)
        for question in ("How do I send a file with Beonux?", "Comment envoyer un fichier avec Beonux ?", "Beonux a-t-il une suite pour le bureau ?"):
            self.assertNotIn("open-meteo.com", (assist.from_the_sheet(question) or [""])[0], question)

    def test_a_menu_that_only_other_computers_have_is_not_shown(self) -> None:
        """The model named System Settings > Apps and a button End Task."""
        self.model_that_says(b'{"choices": [{"message": {"content": "Open System Settings > Apps."}}]}')
        self.assertIn("I do not know", self.run_assist("ask", "How do I defragment?"))
        with mock.patch.dict(os.environ, {"LC_ALL": "fr_FR.UTF-8"}):
            self.assertIn("Je ne sais pas", self.run_assist("ask", "Comment défragmenter ?"))
        self.assertIn("Settings > Apps", self.run_assist("ask", "What did Android say?"))

    def test_every_fact_is_found_by_its_own_words(self) -> None:
        """In each language, and every key it needs is one of the desktop's."""
        self.with_shortcuts()
        facts = json.loads((ROOT / "usr/share/beonux/ai/help.json").read_text(encoding="utf-8"))
        for fact in facts:
            self.assertEqual(sorted(fact["when"]), ["en", "fr"])
            for language, start in (("en", "How do I"), ("fr", "Comment")):
                self.assertEqual(fact[language].count("{"), len(fact.get("keys", [])))
                for phrase in fact["when"][language]:
                    with self.subTest(phrase=phrase):
                        answer, whole = assist.from_the_sheet(f"{start} {phrase} ?")
                        self.assertTrue(whole)
                        self.assertTrue(answer.startswith(fact[language].split("{")[0]))

    def with_shortcuts(self) -> Path:
        """A system with the sheet and with the shortcuts of the desktop."""
        share = self.home / "share"
        (share / "niri").mkdir(parents=True)
        (share / "ai").symlink_to(ROOT / "usr/share/beonux/ai")
        (share / "niri/config.kdl").write_text(SHORTCUTS, encoding="utf-8")
        patched = mock.patch.object(assist, "SHARE", share)
        patched.start()
        self.addCleanup(patched.stop)
        return share

    def test_shows_no_signs_of_markdown(self) -> None:
        """The launcher shows text as it is."""
        words = "## Title\n**Bold** and `code`:\n```sh\nls\n```"
        self.model_that_says(json.dumps({"choices": [{"message": {"content": words}}]}).encode())
        self.assertEqual(self.run_assist("ask", "bread"), "Title\nBold and code:\nls\n")

    def test_waits_while_the_model_is_read_into_memory(self) -> None:
        """Right after a sign-in the model is there but not ready, and the question is asked again."""
        hello = b'{"choices": [{"message": {"content": "Hello."}}]}'
        asked = self.model_that_says(hello, loading=2)
        with mock.patch.object(assist, "PAUSE", 0.01):
            answer = json.loads(self.run_assist("ask", "hi", "--json"))
        self.assertEqual((answer["source"], len(asked)), ("local-llm", 3))

    def test_does_not_wait_for_ever(self) -> None:
        """A model that never gets ready is given up after the time a person has."""
        hello = b'{"choices": [{"message": {"content": "Hello."}}]}'
        asked = self.model_that_says(hello, loading=float("inf"))
        passed = [0.0]
        clock = types.SimpleNamespace(monotonic=lambda: passed[0], sleep=lambda pause: passed.__setitem__(0, passed[0] + pause))
        with mock.patch.multiple(assist, LONG=20, PAUSE=10, time=clock):
            answer = json.loads(self.run_assist("ask", "hi", "--json"))
        self.assertEqual((answer["source"], len(asked)), ("none", 2))

    def test_no_address_is_taken_from_the_permissions(self) -> None:
        """An old file, or one that somebody changed, cannot send a question away."""
        self.write_policy({"local_endpoint": "http://example.invalid/", "offline_only": False})
        self.assertEqual(json.loads(self.run_assist("ask", "bread", "--json"))["source"], "none")
        asked = self.model_that_says(b'{"choices": [{"message": {"content": "Here."}}]}')
        self.assertIn("Here.", self.run_assist("ask", "bread"))
        self.assertEqual(len(asked), 1)

    def test_an_answer_it_cannot_read_is_no_answer(self) -> None:
        """The built-in list steps in."""
        self.model_that_says(b"not json")
        self.assertEqual(json.loads(self.run_assist("ask", "bread", "--json"))["source"], "none")

    def test_shows_related_files_only_with_permission(self) -> None:
        """The search tool is asked only after a person allowed it."""
        tool = self.home / "beonux-search"
        tool.write_text(
            'print(\'{"results": [{"kind": "file", "title": "plan.md"}]}\')\n',
            encoding="utf-8",
        )
        with mock.patch.object(assist, "__file__", str(self.home / "beonux-assist")):
            self.assertNotIn("plan.md", self.run_assist("ask", "verity"))
            for allowed in (True, False, "false"):
                self.write_policy({"allow_file_read": allowed})
                shown = "[file] plan.md" in self.run_assist("ask", "verity")
                self.assertEqual(shown, allowed is True)

    def test_starts_as_a_program(self) -> None:
        """Started by itself, the file answers and ends without an error."""
        out = io.StringIO()
        with (
            mock.patch.object(sys, "argv", ["beonux-assist", "policy"]),
            contextlib.redirect_stdout(out),
            self.assertRaises(SystemExit) as end,
        ):
            runpy.run_path(assist.__file__, run_name="__main__")
        self.assertEqual(end.exception.code, 0)
        self.assertIn("allow_file_read", json.loads(out.getvalue()))

    def test_a_broken_search_tool_does_not_break_the_answer(self) -> None:
        """The answer comes without files when the search tool fails."""
        (self.home / "beonux-search").write_text("raise SystemExit(3)\n", encoding="utf-8")
        self.write_policy({"allow_file_read": True})
        with mock.patch.object(assist, "__file__", str(self.home / "beonux-assist")):
            shown = json.loads(self.run_assist("ask", "verity", "--json"))
        self.assertTrue(shown["answer"])
        self.assertNotIn("plan.md", json.dumps(shown))

    def test_no_permissions_file_allows_nothing(self) -> None:
        """A new account has no file yet."""
        self.assertFalse(json.loads(self.run_assist("policy"))["allow_file_read"])

    def test_saves_only_what_a_person_chose(self) -> None:
        """Search reads the same file: a permission nobody touched is not written."""
        self.run_assist("policy", "--exclude", "~/Private")
        saved = json.loads(assist.policy_path().read_text(encoding="utf-8"))
        self.assertIn("~/Private", saved["excluded_paths"])
        self.assertNotIn("allow_file_read", saved)

    def test_an_unreadable_permissions_file_allows_nothing(self) -> None:
        """It may have said no. It is kept, and files stay closed."""
        path = assist.policy_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('{"allow_file_read": true,}', encoding="utf-8")
        self.assertFalse(json.loads(self.run_assist("policy"))["allow_file_read"])
        self.run_assist("policy", "--allow-write", "true")
        saved = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(saved, {"allow_file_read": False, "allow_settings_write": True})
        self.assertTrue(path.with_name("ai-policy.json.unreadable").is_file())

    def test_suggests_and_can_be_told_not_to(self) -> None:
        """Suggestions stop when the person turns them off."""
        found = json.loads(self.run_assist("suggest", "distrobox", "--json"))
        self.assertTrue(any("distrobox" in item["command"] for item in found["suggestions"]))
        self.assertIn("beonux-ctl status", self.run_assist("suggest", "zzzz"))
        self.write_policy({"allow_command_suggest": False})
        self.assertEqual(self.run_assist("suggest", "distrobox", "--json"), "")

    def test_a_choice_of_permissions_is_saved(self) -> None:
        """A choice is saved and read again."""
        self.run_assist(
            "policy",
            "--allow-read",
            "false",
            "--allow-write",
            "false",
            "--exclude",
            "~/Private",
        )
        policy = json.loads(self.run_assist("policy"))
        self.assertFalse(policy["allow_file_read"])
        self.assertFalse(policy["allow_settings_write"])
        self.assertIn("~/Private", policy["excluded_paths"])
        self.assertIn("~/.ssh", policy["excluded_paths"])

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
            "--user enable --now beonux-ai.service\n",
        )

        sample.unlink()
        self.assertIn("already downloaded", self.run_assist(*setup, digest))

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

    def test_no_word_is_cut_at_the_edge_of_a_terminal(self) -> None:
        """A file gets each line whole."""
        answer = "The system files are read-only, so pacman does not install into them."
        self.assertEqual(assist.in_lines(answer), answer)
        with mock.patch.object(sys, "stdout", mock.Mock(isatty=lambda: True)), mock.patch.dict(os.environ, {"COLUMNS": "30"}):
            lines = assist.in_lines(answer + "\nNext").splitlines()
        self.assertLessEqual(max(map(len, lines)), 30)
        self.assertEqual(" ".join(lines), answer + " Next")

    def test_reads_a_large_model_in_parts(self) -> None:
        """The real model is 1.12 GB, so it is never read at once."""
        self.model.parent.mkdir(parents=True)
        self.model.write_bytes(b"0" * 10_000_001)
        digest = hashlib.sha256(self.model.read_bytes()).hexdigest()
        self.assertIn("already downloaded", self.run_assist("setup", "--sha256", digest))

    def test_any_permissions_file_gives_every_permission_a_value(self) -> None:
        """Replay the seeds of the fuzzer."""
        seeds = sorted((ROOT / "fuzz/corpus/policy").iterdir())
        self.assertGreater(len(seeds), 3)
        for seed in seeds:
            fuzz_policy.check(seed.read_bytes())


class TestFiles(unittest.TestCase):
    """What the package may and may not do."""

    def test_service_stays_on_this_computer(self) -> None:
        """No port, a folder for one person, and nothing without a model."""
        text = SERVICE.read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"--host (\S+)", text), ["%t/beonux-ai/model.sock"])
        for line in ("RestrictAddressFamilies=AF_UNIX", "RuntimeDirectory=beonux-ai", "RuntimeDirectoryMode=0700"):
            self.assertIn(line, text.splitlines())
        self.assertNotIn("--port", text)
        # The whole line is the path. With more after it the model never started (F276).
        self.assertIn("ConditionPathExists=%h/.local/share/beonux/models/default.gguf", text.splitlines())

    def test_people_see_only_the_name_beonux_ai(self) -> None:
        """People see Beonux AI, and no name of a model, a file format or a service."""
        entry = (ROOT / "usr/share/applications/beonux-ai-setup.desktop").read_text(encoding="utf-8")
        shown = re.findall(r"^(?:Name|Comment)=(.*)$", entry, re.MULTILINE)
        for path in (ROOT / "shell/PLUGINS/BeonuxAI").glob("*.qml"):
            shown += re.findall(
                r'(?:\btext: |trFor\("beonuxAI", )"([^"]+)"',
                path.read_text(encoding="utf-8"),
            )
        self.assertGreater(len(shown), 8)
        for text in shown:
            self.assertNotRegex(
                text,
                r"(?i)qwen|gguf|sha-256|offline ai|local ai|\.service|assistant|dm-verity",
            )
        self.assertIn("Set Up Beonux AI", shown)

    def test_every_text_is_french_too(self) -> None:
        """The launcher and the page of permissions, in the words that the shell looks up."""
        folder = ROOT / "shell/PLUGINS/BeonuxAI"
        french = json.loads((folder / "translations/fr.json").read_text(encoding="utf-8"))
        used = set()
        for path in folder.glob("*.qml"):
            page = path.read_text(encoding="utf-8")
            used |= set(re.findall(r'trFor\("beonuxAI", "([^"]+)"\)', page))
            bare = r'\b(?:name|comment|text|placeholderText): "([^"]+)"'
            self.assertLessEqual(set(re.findall(bare, page)), {"Beonux AI"})
        self.assertEqual(used, set(french))
        for text, translated in french.items():
            self.assertEqual(text.count("%1"), translated[text].count("%1"))
            self.assertNotEqual(text, translated[text])

    def test_the_launcher_shows_the_answer_when_it_comes(self) -> None:
        """It told a signal that nobody hears: the answer stood there only after one more letter."""
        page = (ROOT / "shell/PLUGINS/BeonuxAI/BeonuxAILauncher.qml").read_text(encoding="utf-8")
        self.assertIn('root.pluginService?.requestLauncherUpdate("beonuxAI")', page)
        self.assertNotIn("itemsChanged", page)
        self.assertIn("const ready = root.answered === q", page)
        self.assertIn("if (ready && root.aiAnswer)", page)
        # The launcher left it out unless it held the words of the question.
        self.assertIn("_preScored: 1000 - at", page)

    def test_permissions_page_starts_from_the_saved_choice(self) -> None:
        """A box that always starts ticked tells people that files are read when they are not."""
        page = (ROOT / "shell/PLUGINS/BeonuxAI/BeonuxAISettings.qml").read_text(encoding="utf-8")
        self.assertIn('command: ["beonux-assist", "policy"]', page)
        self.assertIn("root.allowFileRead = saved.allow_file_read", page)
        self.assertIn("root.allowSettingsWrite = saved.allow_settings_write", page)

    def test_text_sizes_come_from_the_theme(self) -> None:
        """A number ignores the golden steps and the text size a person chose."""
        for path in (ROOT / "shell/PLUGINS/BeonuxAI").glob("*.qml"):
            page = path.read_text(encoding="utf-8")
            self.assertNotRegex(page, r"font\.pixelSize: *\d")
            if "Theme." in page:
                self.assertIn("import qs.Common\n", page)

    def test_nothing_turns_it_on(self) -> None:
        """Off until the person says yes (D54): no preset and no package script."""
        presets = [str(path) for path in ROOT.glob("usr/lib/systemd/*-preset/*")]
        scripts = [str(path) for path in ROOT.glob("*.install")]
        self.assertEqual(presets + scripts, [])

    def test_actions_are_pinned(self) -> None:
        """Each action names a full commit."""
        for path in (ROOT / ".github/workflows").glob("*.yml"):
            for action in re.findall(r"uses:\s+(\S+)", path.read_text(encoding="utf-8")):
                self.assertRegex(action, r"@[0-9a-f]{40}$", path.name)


if __name__ == "__main__":
    unittest.main()
