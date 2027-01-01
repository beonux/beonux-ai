"""Tests for "Open Files" in the launcher: which app a person means."""
import json
import subprocess
import unittest
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[1] / "shell/PLUGINS/BeonuxAI"
APPS = [
    {"id": "org.gnome.Nautilus", "name": "Files", "genericName": ""},
    {"id": "org.beonux.Video", "name": "Video Player", "genericName": "Films"},
    {"id": "org.beonux.Music", "name": "Audio Player", "genericName": ""},
    {"id": "org.beonux.Terminal", "name": "Terminal", "genericName": "Terminal"},
    {"id": "org.gnome.FileRoller", "name": "File Roller", "genericName": ""},
    {"id": "hidden", "name": "Files", "noDisplay": True},
    {"id": "org.beonux.Settings", "name": "Paramètres système", "genericName": "Settings"},
]


def run(ending: str, *values: object) -> list:
    """What the code of the launcher gives back, with these values in `given`."""
    code = (FOLDER / "Opening.js").read_text(encoding="utf-8").replace(".pragma library", "")
    code += f"const given = JSON.parse(process.argv[1]); console.log(JSON.stringify({ending}));"
    said = subprocess.run(["node", "-e", code, "--", json.dumps(values)], capture_output=True, text=True, check=True)
    return json.loads(said.stdout)


def opened(*questions: str) -> list[list[str]]:
    """What the code of the launcher offers for each question."""
    return run("given[1].map(q => apps(q, given[0]).map(app => app.id))", APPS, questions)


class OpeningTests(unittest.TestCase):
    """Installed apps by their names, and nothing else."""

    def test_an_app_is_found_however_a_person_asks(self) -> None:
        """In English and in French, with and without a kind word."""
        asked = ("open Files", "Please open the Files app.", "launch  FILES!", "ouvre Files", "Ouvrir l’application Files, s’il vous plaît")
        self.assertEqual(opened(*asked), [["org.gnome.Nautilus"]] * len(asked))
        self.assertEqual(opened("démarre les paramètres système", "open settings", "start films"),
                         [["org.beonux.Settings"], ["org.beonux.Settings"], ["org.beonux.Video"]])

    def test_a_part_of_a_name_offers_the_choice(self) -> None:
        """The person decides, and hidden entries never show."""
        self.assertEqual(opened("open player", "open file"),
                         [["org.beonux.Music", "org.beonux.Video"], ["org.gnome.FileRoller", "org.gnome.Nautilus"]])

    def test_no_command_and_no_question_opens_anything(self) -> None:
        """Neither a program by its path nor a question about opening."""
        asked = ("open /usr/bin/true", "run rm -rf ~", "open $(reboot)", "open", "open f", "How do I open an app?", "files", "open .*", "")
        self.assertEqual(opened(*asked), [[]] * len(asked))

    def test_no_answer_is_not_told_above_the_right_app(self) -> None:
        """"I do not know" stood above "Open Calculator", which was the answer."""
        cases = [["I do not know.", "none", ["app"]], ["I do not know.", "none", []], ["Press Enter.", "help", ["app"]], ["Bread.", "local-llm", []]]
        self.assertEqual(run("given.map(one => told(...one))", *cases), ["", "I do not know.", "Press Enter.", "Bread."])
        page = (FOLDER / "BeonuxAILauncher.qml").read_text(encoding="utf-8")
        self.assertIn('root.source = parsed.source || ""', page)
        self.assertIn("Opening.told(aiAnswer, source, appsFor(answered))", page)
        # The row that copies holds what is told, so it goes with it.
        self.assertIn('action: "copy:" + root.answer,', page)

    def test_the_launcher_starts_only_what_is_installed(self) -> None:
        """It looks the app up again when the person chooses it, and hands no text to a shell."""
        page = (FOLDER / "BeonuxAILauncher.qml").read_text(encoding="utf-8")
        start = page.split('startsWith("open:")')[1].split("} else if")[0]
        self.assertIn("DesktopEntries.applications.values.find(", start)
        self.assertIn("SessionService.launchDesktopEntry(app)", start)
        self.assertNotIn("execDetached", start)


if __name__ == "__main__":
    unittest.main()
