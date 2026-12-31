"""One connection to the desktop. The person's yes belongs to it and ends with it."""

from __future__ import annotations

import contextlib
import json
import os
import select
import socket
import time

from beonux_agent import picture

# Seconds: for the person's answer to the question, for the pause to end, and for the desktop itself.
PERSON, PAUSE, SOON = 60, 20, 10
# A line from the desktop is a list of windows at most.
LONGEST_LINE = 2**20

SAID_NO = "The person said no. Do not ask again. They can allow it later by starting beonux-agent again."
TOLD = {
    "off": "Agents may not see this screen. The person can allow it in System Settings, on the page Privacy & security. Tell them, and do not try again before they answer.",
    "refused": SAID_NO,
    "stopped": "The person pressed Stop. Do not go on. They can allow it later by starting beonux-agent again.",
    "asking": "The person has not answered the question on the screen yet. Tell them that it waits for them.",
    "paused": "The person is using the computer. Wait until they tell you to go on.",
    "locked": "The screen is locked. Wait until the person tells you to go on.",
    "gone": "The desktop ended the connection. The person may have signed out.",
    "none": "There is no Beonux desktop here. Start beonux-agent from a program on the desktop.",
    "silent": "The desktop did not answer.",
    "strange": "The desktop gave an answer that this version does not know.",
    "look_only": "The person lets you see the screen, but not use it. Do not try to click or type again. Tell them what to do instead.",
    "changed": "Something else is at that place now, or it moved. Nothing was done. Take a new picture first.",
    "terminal": "This window is a terminal, and the person allows each one by itself. Call use_terminal with its id first, if you need it.",
    "no_terminal": "The person said no to this terminal. Do not ask again. The rest of what they allowed still holds.",
    "off_limits": "Only a person uses this window: a password, System Settings or a part of the desktop. Tell them what to do there.",
    "touched": "The person used the computer in between. Nothing was done. Take a new picture first.",
}
# After these nobody knows whether the desktop has done it.
UNSURE = ("gone", "silent", "strange")
PERHAPS = "Perhaps it was done nevertheless. Take a new picture before you try again."
# After these the person is not asked again by this program.
FINAL = ("refused", "stopped")
# A permission, a question or a pause.
OPEN = ("asked", "working", "paused")


class Trouble(Exception):
    """Why something was not done: one word, and a sentence for the model."""

    def __init__(self, word: str, text: str = "", is_whole: bool = False):
        super().__init__(word)
        self.word, self.text = word, (text if is_whole else TOLD.get(word) or text or TOLD["strange"])


class Cancelled(Exception):
    """The agent does not wait for this any more."""


class Call:
    """One request of the agent, which can be cancelled from another thread."""

    def __init__(self, name: str = "An agent"):
        self.name, self.is_cancelled = name, False


class Desktop:
    """What the desktop said last, and the way to ask it."""

    def __init__(self) -> None:
        self.link: socket.socket | None = None
        self.rest, self.state, self.final = b"", "", ""
        # Whether the last question was about using the screen too, and whether the person allowed only looking.
        self.asked_use = self.only_looks = False
        # A question is on its way. What is told before its answer is about the permission before it.
        self.is_asking = False
        # The person has touched something since the last picture.
        self.was_touched = False
        # Answers come in the order of the requests: so many were sent, so many came back.
        self.sent = self.back = self.wanted = 0
        self.answer: object = None
        self.ear, self.bell = os.pipe()
        os.set_blocking(self.ear, False)
        os.set_blocking(self.bell, False)

    def ring(self) -> None:
        """Wake the thread that waits, so that it looks whether its call was cancelled."""
        with contextlib.suppress(BlockingIOError):  # It is full of rings already.
            os.write(self.bell, b"!")

    def connect(self) -> None:
        """Use the connection there is, or make one. A new one has no permission yet."""
        if self.link:
            return
        link = socket.socket(socket.AF_UNIX)
        link.settimeout(SOON)
        try:
            link.connect(os.environ.get("NIRI_SOCKET") or "/nowhere")
        except OSError as fault:
            link.close()
            raise Trouble("none") from fault
        self.link, self.rest, self.state, self.sent, self.back = link, b"", "", 0, 0

    def disconnect(self) -> None:
        """End the connection, and the permission with it."""
        if self.link:
            self.link.close()
        self.link, self.state = None, ""

    def send(self, message: object) -> None:
        """Send one request."""
        try:
            self.link.sendall(json.dumps({"BeonuxAgent": message}).encode() + b"\n")
        except OSError as fault:
            self.disconnect()
            raise Trouble("gone") from fault
        self.sent += 1

    def hear(self, call: Call, seconds: float) -> bool:
        """Read what is there, or wait for it. Say whether something came."""
        ready, _, _ = select.select([self.link, self.ear], [], [], max(seconds, 0))
        if self.ear in ready:
            os.read(self.ear, 4096)
        if call.is_cancelled:
            raise Cancelled
        if self.link in ready:
            self.read()
        return bool(ready)

    def read(self) -> None:
        """Take the lines that have come."""
        try:
            data = self.link.recv(65536)
        except OSError:
            data = b""
        *lines, self.rest = (self.rest + data).split(b"\n")
        if not data or len(self.rest) > LONGEST_LINE:
            self.disconnect()
            raise Trouble("gone")
        for line in lines:
            self.take(line)

    def take(self, line: bytes) -> None:
        """Keep the news, or the answer that is waited for."""
        try:
            message = json.loads(line)
        except (ValueError, RecursionError):
            message = None
        if isinstance(message, dict) and isinstance(news := message.get("BeonuxAgentState"), dict):
            self.state = str(news.get("state"))
            if self.state == "ended":
                self.state = str(news.get("why") or "gone")
            self.was_touched |= self.state == "paused"
            return
        self.back += 1
        if self.back == self.wanted:
            self.answer = message
            # At once: the news that the pause is over can be in the next line.
            before = "" if self.is_asking else self.state
            self.state = {"paused": "paused", "not_granted": "", "asking": "asked"}.get(error_word(message), before)
            self.was_touched |= self.state == "paused"
        else:
            forget_picture(message)

    def ask(self, call: Call, message: object) -> object:
        """Send one request and wait for its answer."""
        self.send(message)
        self.wanted = self.sent
        end = time.monotonic() + SOON
        try:
            while self.back < self.wanted:
                if not self.hear(call, end - time.monotonic()):
                    raise Trouble("silent")
        finally:
            self.wanted = 0
        try:
            return right_answer(self.answer)
        except Trouble as trouble:
            self.remember(trouble.word)
            raise

    def wait(self, call: Call, seconds: float, word: str) -> None:
        """Wait until the desktop says that the agent may work, or why not."""
        end = time.monotonic() + seconds
        while self.state in ("asked", "paused"):
            if not self.hear(call, end - time.monotonic()):
                raise Trouble(word)
        if self.state != "working":
            word, self.state = self.state, ""
            self.remember(word)
            raise Trouble(word)

    def remember(self, word: str) -> None:
        """A no holds until the person starts this program again."""
        if word in FINAL:
            self.final = word
        self.only_looks |= word == "look_only"

    def news(self, call: Call) -> None:
        """Hear what happened since the last call."""
        try:
            while self.link and self.hear(call, 0):
                pass
        except Trouble:
            pass
        self.remember(self.state)

    def allow(self, call: Call, use: bool = False) -> None:
        """Go on only with the person's yes, for looking or for using the screen too. Ask for it once."""
        self.news(call)
        if self.final or use and self.only_looks:
            raise Trouble(self.final or "look_only")
        self.connect()
        if use and not self.asked_use and self.state in OPEN:
            # The person said yes to looking only. Using is a new question.
            self.withdraw()
        if self.state not in OPEN:
            self.question(call, use)
        try:
            self.wait(call, PAUSE if self.state == "paused" else PERSON, "paused" if self.state == "paused" else "asking")
        except Cancelled:
            if self.state == "asked":
                self.withdraw()
            raise

    def question(self, call: Call, use: bool) -> None:
        """Have the desktop ask the person."""
        self.state, self.asked_use, self.is_asking = "", use, True
        try:
            self.ask(call, {"Ask": {"name": call.name, "use": use}})
        except Cancelled:
            # The desktop has the question, although it has not said so yet.
            self.withdraw()
            raise
        finally:
            self.is_asking = False
        self.state = self.state or "asked"

    def withdraw(self) -> None:
        """Take the question from the screen. What the desktop still says about it comes before the answer to this."""
        try:
            self.ask(Call(), "End")
        except Trouble:
            self.disconnect()  # This ends the question too.
        self.state = ""

    def look(self, call: Call, message: object) -> object:
        """Ask for something to see. Looking again after a pause does no harm, so it is tried once more."""
        for try_left in (1, 0):
            self.allow(call)
            touched = self.was_touched
            # A new picture shows what the person has done. A list of windows does not.
            self.was_touched = touched and message == "Windows"
            try:
                return self.ask(call, message)
            except Trouble as trouble:
                self.was_touched |= touched
                if trouble.word not in ("paused", "not_granted") or not try_left:
                    raise

    def wait_a_moment(self, call: Call, seconds: float) -> None:
        """Let some time pass, and hear at once when the person touches something or the call is cancelled."""
        end = time.monotonic() + seconds
        while (left := end - time.monotonic()) > 0:
            self.hear(call, left)

    def act(self, call: Call, message: object) -> None:
        """Do something on the screen, once. What the person did in between is never overrun."""
        self.allow(call, True)
        if self.was_touched:
            raise Trouble("touched")
        try:
            self.ask(call, message)
        except Trouble as trouble:
            if trouble.word in UNSURE:
                raise Trouble(trouble.word, f"{trouble.text} {PERHAPS}", is_whole=True) from trouble
            raise

    def open_terminal(self, call: Call, window: int) -> None:
        """Have the person asked for this one terminal, and wait for their answer."""
        self.allow(call)
        touched = self.was_touched
        try:
            if self.has_terminal(call, window):
                return
            end = time.monotonic() + PERSON
            while self.state == "asked":
                if not self.hear(call, end - time.monotonic()):
                    raise Trouble("asking")
        except Cancelled:
            # The desktop may have the question, although it has not said so yet.
            self.withdraw()
            raise
        # The desktop knows the answer. After a yes it has the word for it, and the hand that gave it did no harm. What the
        # person touched before the question still needs a new picture.
        self.ask(call, {"Terminal": {"window": window}})
        self.was_touched = touched

    def has_terminal(self, call: Call, window: int) -> bool:
        """Say whether this terminal has its yes already. If not, the person sees the question now."""
        try:
            self.ask(call, {"Terminal": {"window": window}})
        except Trouble as trouble:
            if trouble.word != "asking":
                raise
            return False
        return True

    def end(self, call: Call) -> bool:
        """Give the permission back. Say whether there was one, or a question."""
        self.news(call)
        if self.state not in OPEN:
            return False
        self.ask(call, "End")
        self.state = ""
        return True


def error_word(message: object) -> str:
    """The first word of an answer that says no."""
    text = message.get("Err") if isinstance(message, dict) else None
    return text.partition(": ")[0] if isinstance(text, str) else ""


def right_answer(message: object) -> object:
    """What is in an answer, or the trouble that it tells."""
    if isinstance(message, dict) and "Ok" in message:
        return message["Ok"]
    if word := error_word(message):
        raise Trouble(word, message["Err"].partition(": ")[2])
    raise Trouble("strange")


def forget_picture(message: object) -> None:
    """Nobody waits for this answer. If it is a picture, it must not stay on the disk."""
    try:
        picture.forget(message["Ok"]["Picture"]["path"])
    except (KeyError, TypeError):
        pass
