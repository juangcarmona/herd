"""Executable design experiment. All identities, transport and evidence are synthetic."""

import sqlite3
import tempfile
import unittest
import uuid
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path


QUESTION = "SYNTHETIC_QUESTION What is on my agenda today?"
EVENT = "SYNTHETIC_EVENT 09:00 rehearsal"
UNAVAILABLE = "Shepherd · Local interpretation is unavailable."


@dataclass(frozen=True)
class Update:
    number: int = 72
    bot: str = "test-bot"
    sender: int = 1579427
    chat: int = 1579427
    private: bool = True
    original: bool = True
    bot_sender: bool = False
    text: str = f"/agenda {QUESTION}"


@dataclass(frozen=True)
class Projection:
    reference: str
    body: str


@dataclass(frozen=True)
class ReadResult:
    status: str
    projection: Projection | None = None


class SimulatedDomusMind:
    def __init__(self):
        self.link_current = True
        self.grant_current = True
        self.revoke_after_read = False
        self.delivery_available = True
        self.reads = 0
        self.delivery_checks = 0
        self.result = None

    def link_allows(self, update):
        return self.link_current and (update.bot, update.sender, update.chat) == (
            "test-bot", 1579427, 1579427
        )

    def scope_allows(self, update):
        return self.link_allows(update) and self.grant_current

    def admit(self, update, attempt):
        return attempt if self.scope_allows(update) else None

    def read(self, update, attempt, admission, day):
        if not self.scope_allows(update) or day not in ("today", "tomorrow"):
            return ReadResult("denied")
        self.reads += 1
        self.result = (update, attempt, Projection("synthetic-result", EVENT))
        if self.revoke_after_read:
            self.grant_current = False
        return ReadResult("ok", self.result[2])

    def delivery_allows(self, update, attempt, admission, projection):
        self.delivery_checks += 1
        if not self.delivery_available:
            raise TimeoutError
        return self.scope_allows(update) and self.result == (update, attempt, projection)


class SimulatedLocalModel:
    def __init__(self):
        self.questions = []
        self.available = True

    def interpret(self, question):
        self.questions.append(question)
        if not self.available:
            raise TimeoutError
        return "today"


class SimulatedTelegram:
    def __init__(self):
        self.sent = []
        self.acknowledges = True
        self.crashes_after_send = False

    def send(self, update, reply):
        self.sent.append((update.chat, reply))
        if self.crashes_after_send:
            raise InterruptedError
        if not self.acknowledges:
            raise TimeoutError


class PrivatePilotExperiment:
    """Single enrolled receiver, with a durable claim before either side effect."""

    def __init__(self, state, source, model, telegram):
        self.state = state
        self.source = source
        self.model = model
        self.telegram = telegram
        self.outcomes = []
        with state:
            state.execute(
                "CREATE TABLE IF NOT EXISTS updates (id INTEGER PRIMARY KEY, outcome TEXT)"
            )
            state.execute("UPDATE updates SET outcome = 'uncertain' WHERE outcome = 'sending'")
            state.execute("UPDATE updates SET outcome = 'interrupted' WHERE outcome = 'claimed'")

    def next_offset(self):
        return self.state.execute("SELECT MAX(id) + 1 FROM updates").fetchone()[0]

    def record(self, update, outcome):
        with self.state:
            self.state.execute("UPDATE updates SET outcome = ? WHERE id = ?", (outcome, update.number))
        self.outcomes.append(outcome)
        return outcome

    def receive(self, update):
        if update.bot != "test-bot":
            return "ignored"
        with self.state:
            claim = self.state.execute(
                "INSERT OR IGNORE INTO updates VALUES (?, 'claimed')", (update.number,)
            )
        if claim.rowcount == 0:
            return "duplicate"

        command, _, question = update.text.partition(" ")
        if not (update.private and update.original and not update.bot_sender and
                command == "/agenda" and 0 < len(question) <= 256):
            return self.record(update, "ignored")
        attempt = uuid.uuid4().hex
        try:
            admission = self.source.admit(update, attempt)
        except TimeoutError:
            return self.record(update, "unavailable")
        if admission is None:
            return self.record(update, "denied")

        try:
            day = self.model.interpret(question)
        except TimeoutError:
            return self.deliver(update, UNAVAILABLE, lambda: self.source.link_allows(update), "unavailable")

        if day not in ("today", "tomorrow"):
            return self.record(update, "unsupported")
        try:
            result = self.source.read(update, attempt, admission, day)
        except TimeoutError:
            return self.record(update, "unavailable")
        if result.status in ("denied", "unavailable", "incomplete"):
            return self.record(update, result.status)
        if result.status not in ("ok", "empty") or result.projection is None:
            return self.record(update, "unavailable")
        return self.deliver(
            update,
            f"Shepherd · DomusMind Agenda\n{result.projection.body}",
            lambda: self.source.delivery_allows(update, attempt, admission, result.projection),
            "empty" if result.status == "empty" else "acknowledged",
        )

    def deliver(self, update, reply, can_deliver, success):
        self.record(update, "sending")
        try:
            allowed = can_deliver()
        except TimeoutError:
            allowed = False
        if not allowed:
            return self.record(update, "withheld")
        try:
            self.telegram.send(update, reply)
        except TimeoutError:
            return self.record(update, "uncertain")
        return self.record(update, success)


class PrivateShepherdPilotTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(directory) / "pilot.sqlite"
        self.source = SimulatedDomusMind()
        self.model = SimulatedLocalModel()
        self.telegram = SimulatedTelegram()

    @contextmanager
    def open(self):
        with closing(sqlite3.connect(self.path)) as state:
            yield PrivatePilotExperiment(state, self.source, self.model, self.telegram)

    def test_one_reply_and_duplicate_after_restart(self):
        update = Update()
        with self.open() as pilot:
            self.assertEqual(pilot.receive(update), "acknowledged")
            self.assertEqual(pilot.receive(update), "duplicate")
        with self.open() as pilot:
            self.assertEqual(pilot.next_offset(), update.number + 1)
            self.assertEqual(pilot.receive(update), "duplicate")
        self.assertEqual(self.source.reads, 1)
        self.assertEqual(self.source.delivery_checks, 1)
        self.assertEqual(self.model.questions, [QUESTION])
        self.assertEqual(self.telegram.sent, [(update.chat, f"Shepherd · DomusMind Agenda\n{EVENT}")])

    def test_revocation_after_read_withholds_reply_and_replay(self):
        self.source.revoke_after_read = True
        with self.open() as pilot:
            self.assertEqual(pilot.receive(Update()), "withheld")
            self.assertEqual(pilot.receive(Update()), "duplicate")
        self.assertEqual(self.source.reads, 1)
        self.assertEqual(self.source.delivery_checks, 1)
        self.assertEqual(self.telegram.sent, [])

    def test_unavailable_disclosure_check_withholds_family_content(self):
        self.source.delivery_available = False
        with self.open() as pilot:
            self.assertEqual(pilot.receive(Update()), "withheld")
        self.assertEqual(self.source.reads, 1)
        self.assertEqual(self.telegram.sent, [])

    def test_local_model_unavailable_sends_safe_status_without_read(self):
        self.model.available = False
        with self.open() as pilot:
            self.assertEqual(pilot.receive(Update()), "unavailable")
        self.assertEqual(self.telegram.sent, [(Update().chat, UNAVAILABLE)])
        self.assertEqual(self.source.reads, 0)
        self.assertEqual(self.model.questions, [QUESTION])

    def test_acknowledgement_lost_keeps_uncertain_outcome_and_never_resends(self):
        self.telegram.acknowledges = False
        with self.open() as pilot:
            self.assertEqual(pilot.receive(Update()), "uncertain")
        with self.open() as pilot:
            self.assertEqual(pilot.receive(Update()), "duplicate")
            self.assertEqual(pilot.state.execute("SELECT outcome FROM updates").fetchone(), ("uncertain",))
        self.assertEqual(len(self.telegram.sent), 1)
        self.assertEqual(self.source.reads, 1)

    def test_restart_after_transmission_before_recording_acknowledgement(self):
        self.telegram.crashes_after_send = True
        with self.open() as pilot:
            with self.assertRaises(InterruptedError):
                pilot.receive(Update())
        with self.open() as pilot:
            self.assertEqual(pilot.receive(Update()), "duplicate")
            self.assertEqual(pilot.state.execute("SELECT outcome FROM updates").fetchone(), ("uncertain",))
        self.assertEqual(len(self.telegram.sent), 1)

    def test_ineligible_transport_or_sender_cannot_start_work(self):
        with self.open() as pilot:
            self.assertEqual(pilot.receive(Update(bot="group-bot")), "ignored")
            self.assertEqual(pilot.receive(Update(private=False)), "ignored")
            self.assertEqual(pilot.receive(Update(number=73, original=False)), "ignored")
            self.assertEqual(pilot.receive(Update(number=74, text="ordinary text")), "ignored")
            self.assertEqual(pilot.receive(Update(number=75, sender=8289661)), "denied")
            self.assertEqual(pilot.receive(Update(number=76, chat=8289661)), "denied")
        self.assertEqual(self.model.questions, [])
        self.assertEqual(self.source.reads, 0)
        self.assertEqual(self.telegram.sent, [])

    def test_only_update_number_and_outcome_in_durable_state(self):
        with self.open() as pilot:
            self.assertEqual(pilot.receive(Update()), "acknowledged")
            self.assertEqual(pilot.state.execute("SELECT * FROM updates").fetchall(), [(72, "acknowledged")])
        self.assertEqual(pilot.outcomes, ["sending", "acknowledged"])
        for value in (QUESTION, EVENT, "synthetic-result", str(Update().chat), Update().bot):
            self.assertNotIn(value.encode(), self.path.read_bytes())


if __name__ == "__main__":
    unittest.main()
