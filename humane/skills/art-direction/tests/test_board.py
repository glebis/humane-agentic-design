import base64
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import board


class BoardTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in "abcdef":
            (self.root / name).write_bytes(b"\x89PNG\r\n\x1a\n" + name.encode())
        self.publish("ab")

    def publish(self, refs, options=""):
        path = self.root / "input.json"
        path.write_text(
            json.dumps(
                dict(
                    stage="directions" if options else "references",
                    question="Where?",
                    changes="Timing",
                    references=[
                        dict(title=i, image=i, source=i, take="time", avoid="grid")
                        for i in refs
                    ],
                    directions=[
                        dict(title=i, image=i, refs=[1], idea="time", cost="space")
                        for i in options
                    ],
                )
            )
        )
        return board.publish(self.root, path)

    def answer(self, action, votes, choice=None, added=None):
        board.submit(
            self.root,
            dict(
                number=board.latest(self.root),
                action=action,
                choice=choice,
                references=[dict(vote=v, note="") for v in votes],
                keep="",
                change="",
                added=added or [],
            ),
        )

    def test_round_trip(self):
        self.answer("replace", ["keep", "exclude"])
        with self.assertRaises(ValueError):
            self.publish("ab")
        self.publish("ac")
        self.assertTrue(board.state(self.root, 2)["references"][0]["pinned"])
        self.answer("explore", ["open", "open"])
        with self.assertRaises(ValueError):
            self.publish("c", "de")
        self.publish("ac", "de")
        self.answer("refine", ["keep", "open"], 1)
        for pair in ("ed", "ef", "dd"):
            with self.assertRaises(ValueError):
                self.publish("ac", pair)
        self.publish("ac", "df")
        with self.assertRaises(ValueError):
            self.answer("approve", ["open", "open"])
        self.answer("approve", ["open", "open"], 2)
        with self.assertRaises(ValueError):
            self.publish("ac", "df")
        self.assertEqual(board.state(self.root, 3)["feedback"]["choice"], 1)

    def test_paste_and_duplicate_submit(self):
        data = (self.root / "c").read_bytes()
        for bad in [{"url": "javascript:alert(1)"}, {"data": "YWJj"}]:
            with self.assertRaises(ValueError):
                self.answer("explore", ["open", "open"], added=[dict(bad, note="")])
        self.answer(
            "explore",
            ["open", "open"],
            added=[dict(data=base64.b64encode(data).decode(), note="Use this")],
        )
        with self.assertRaises(ValueError):
            self.answer("replace", ["exclude", "exclude"])
        item = board.state(self.root, 1)["feedback"]["added"][0]
        self.assertEqual((self.root / item["image"]).read_bytes(), data)
        self.assertEqual(item["note"], "Use this")

    def test_language_and_live_revision(self):
        template = (board.SKILL / "assets/board.html").read_text()
        self.assertNotRegex(board.localize(template, "en"), "[А-яёЁ]")
        self.assertEqual(board.localize(template, "ru"), template)
        self.assertEqual(board.language(self.root), "ru")
        self.answer("explore", ["open", "open"])
        manifest = self.root / "input.json"
        r = board.read(manifest)
        r.update(
            stage="directions",
            duration=60,
            language="en",
            directions=[
                dict(
                    title=n,
                    image="c",
                    live=n + ".html",
                    idea="speed",
                    cost="detail",
                    refs=[1],
                )
                for n in "de"
            ],
        )
        for n in "de":
            (self.root / (n + ".html")).write_text("<p>" + n + "</p>")

        def publish():
            manifest.write_text(json.dumps(r))
            return board.publish(self.root, manifest)

        with self.assertRaisesRegex(ValueError, "language"):
            publish()
        r.pop("language")
        r["duration"] = 0
        with self.assertRaisesRegex(ValueError, "duration"):
            publish()
        r["duration"] = 60
        self.assertEqual(publish(), 2)
        original = board.state(self.root, 2)["directions"][0]
        self.assertEqual((self.root / original["live"]).read_text(), "<p>d</p>")
        self.answer("refine", ["open", "open"], 1)
        (self.root / "d.html").write_text("<p>different</p>")
        with self.assertRaisesRegex(ValueError, "baseline"):
            publish()
        r["directions"][0]["live"] = original["live"]
        (self.root / "e.html").write_text("<p>faster</p>")
        self.assertEqual(publish(), 3)
