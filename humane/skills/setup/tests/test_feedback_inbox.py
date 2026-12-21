import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import feedback_inbox as inbox


class InboxTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        inbox.atomic(self.root / "round-1.json", {})

    def test_receipt_is_explicit(self):
        event = inbox.post(self.root, 1)
        self.assertEqual(inbox.recent(self.root)["status"], "sent")
        self.assertEqual(inbox.pending([self.root])[0]["id"], event)
        p = self.root / event
        inbox.advance(p, "received")
        self.assertFalse(inbox.pending([self.root]))
        with self.assertRaises(ValueError):
            inbox.advance(p, "received")
        inbox.advance(p, "working")
        self.assertEqual(
            inbox.pending([self.root], include_open=True)[0]["status"], "working"
        )
        inbox.advance(p, "done")
        self.assertFalse(inbox.pending([self.root], include_open=True))

    def test_old_tab_and_voice_note(self):
        old = self.root / "earlier"
        old.mkdir()
        inbox.atomic(old / "feedback-1.json", dict(action="refine", change="quieter"))
        inbox.post(self.root, 1, "slower")
        self.assertEqual(len(inbox.pending([old, self.root])), 2)
        inbox.atomic(old / "round-2.json", {})
        self.assertEqual(inbox.recent(old)["status"], "ready")
        events = inbox.pending([old, self.root])
        self.assertEqual([x["payload"]["change"] for x in events], ["slower"])
        self.assertFalse((self.root / "feedback-1.json").exists())
        with self.assertRaises(ValueError):
            inbox.post(self.root, 4, "no round")
