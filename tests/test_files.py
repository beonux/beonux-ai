# SPDX-FileCopyrightText: 2026 Sebastien Rousseau and Beonux contributors
# SPDX-License-Identifier: MIT OR Apache-2.0
"""What the files of the assistant say, without starting it."""

import json
import re
import unittest
from pathlib import Path

import test_assist

ROOT = Path(__file__).resolve().parents[1]
SERVICE = test_assist.SERVICE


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
        self.assertIn("property bool allowFileRead: false", page)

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

    def test_the_answer_on_privacy_names_the_servers_of_the_privacy_text(self) -> None:
        """Both languages, and none that Beonux no longer asks."""
        facts = json.loads((ROOT / "usr/share/beonux/ai/help.json").read_text(encoding="utf-8"))
        sent = next(fact for fact in facts if "what does beonux send" in fact["when"]["en"])
        for language, off in (("en", "If you turn on the weather"), ("fr", "Si vous activez la météo")):
            with self.subTest(language):
                self.assertEqual(sorted(re.findall(r"[\w-]+\.(?:com|org|net)\b", sent[language])), ["open-meteo.com", "usebazaar.org"])
                for name in ("OpenStreetMap", "Photon", "GitHub", "Flathub", "Cloudflare", "Hugging Face", off):
                    self.assertIn(name, sent[language])

    def test_every_shortcut_of_an_answer_is_one_of_the_desktop(self) -> None:
        """An answer with an unknown one is left out. The copy above is held to the real file where that is at hand."""
        ours = set(re.findall(r'title="([^"]+)"', test_assist.SHORTCUTS))
        real = ROOT.parent / "beonux-core/mkosi.extra/usr/share/beonux/niri/config.kdl"
        if real.is_file():
            self.assertLessEqual(ours, set(re.findall(r'title="([^"]+)"', real.read_text(encoding="utf-8"))))
        for fact in json.loads((ROOT / "usr/share/beonux/ai/help.json").read_text(encoding="utf-8")):
            self.assertLessEqual(set(fact.get("keys", [])), ours)


if __name__ == "__main__":
    unittest.main()
