"""Local, append-only art direction sessions. No downloads or model calls."""

import argparse
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
from urllib.parse import urlsplit
import webbrowser

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL.parent / "setup/scripts"))
from humane_setup import artifact_path  # noqa: E402
import feedback_inbox  # noqa: E402

MAX = 8 * 1024**2
ACTIONS = {
    "references": ("replace", "explore"),
    "directions": ("replace", "refine", "approve"),
}


def check(ok, message="Проверьте данные раунда"):
    if not ok:
        raise ValueError(message)


def save(path, data):
    # Publish only complete files, even if two tabs submit together.
    with tempfile.NamedTemporaryFile(dir=path.parent) as tmp:
        tmp.write(data)
        tmp.flush()
        os.link(tmp.name, path)


def picture(root, data):
    check(len(data) <= MAX, "Максимум 8 МБ на изображение")
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        ext = "png"
    elif data.startswith(b"\xff\xd8\xff"):
        ext = "jpeg"
    elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        ext = "webp"
    else:
        raise ValueError("Нужен PNG, JPEG или WebP")
    name = hashlib.sha256(data).hexdigest() + "." + ext
    try:
        save(root / name, data)
    except FileExistsError:
        pass
    return name


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, obj):
    save(path, json.dumps(obj, ensure_ascii=False, indent=2).encode())


def latest(root):
    return len(list(root.glob("round-*.json")))


def state(root, n):
    r = read(root / f"round-{n}.json")
    f = root / f"feedback-{n}.json"
    return dict(r, number=n, feedback=read(f) if f.exists() else None)


def string(value):
    check(isinstance(value, str) and len(value) <= 10000)
    return value.strip()


def position(value, items):
    # JSON booleans are not valid one-based indexes.
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and 1 <= value <= len(items)
    )


def link(value):
    url = urlsplit(string(value))
    check(
        url.scheme in ("http", "https") and url.hostname and not url.username,
        "Нужна ссылка http или https",
    )
    return value


def language(root):
    return read(root / "round-1.json").get("language", "ru")


def localize(text, lang):
    if lang == "ru":
        return text
    translations = read(SKILL / "assets/en.json")
    # Translate only bundled UI literals, never manifest or feedback content.
    if text.startswith("<!doctype html>"):
        text = text.replace('lang="ru"', 'lang="en"')
        return re.sub(
            r"""(?<=[>'"])([^'"<>\n]*[А-яёЁ][^'"<>\n]*)(?=[<"'])""",
            lambda match: translations[match[0]],
            text,
        )
    return translations.get(text, text)


def treatment(item):
    # A timing revision can have the same poster frame.
    return (item["image"], item.get("live"))


def publish(root, path):
    r = read(path)
    n = latest(root)
    lang = language(root) if n else r.get("language", "ru")
    check(
        lang in ("en", "ru") and r.get("language", lang) == lang,
        "Use one session language (en or ru)",
    )
    r["language"] = lang
    prev = state(root, n)["feedback"] if n else {"action": "replace"}
    check(
        prev and prev["action"] != "approve", "Round closed or still awaiting feedback"
    )
    stage = "references" if prev["action"] == "replace" else "directions"
    check(
        r["stage"] == stage and string(r["question"]),
        f"Expected {stage} and a question",
    )
    if n:
        check(string(r["changes"]), "Explain the changes")
    refs = r["references"]
    check(
        isinstance(refs, list) and 1 <= len(refs) <= 12, "Supply 1–12 visual references"
    )
    options = r.get("directions", [])
    check(
        isinstance(options, list)
        and (len(options) == 0 if stage == "references" else 2 <= len(options) <= 3),
        "Supply 2–3 directions only at the directions stage",
    )
    live = any("live" in d for d in options)
    if live:
        check(
            all("live" in d for d in options),
            "Supply a local live study for every direction",
        )
        duration = r.get("duration")
        check(
            type(duration) in (float, int) and 0 < duration <= 3600,
            "Set duration in seconds (up to 3600)",
        )
        for d in options:
            source = path.parent / d["live"]
            check(
                source.suffix.lower() == ".html" and source.stat().st_size <= 1024**2,
                "Use self-contained HTML up to 1 MiB",
            )
            data = source.read_bytes()
            check(data.decode("utf-8").strip(), "Empty study")
            d["live"] = hashlib.sha256(data).hexdigest() + ".html"
            try:
                save(root / d["live"], data)
            except FileExistsError:
                pass
    for i, item in enumerate(refs + options):
        for field in (
            ("title", "take", "avoid", "source")
            if i < len(refs)
            else ("title", "idea", "cost")
        ):
            check(string(item[field]), field)
        if i < len(refs):
            if item.get("url"):
                link(item["url"])
        else:
            check(
                isinstance(item["refs"], list)
                and item["refs"]
                and all(position(x, refs) for x in item["refs"]),
                "Use 1-based reference numbers",
            )
        img = path.parent / item["image"]
        check(img.stat().st_size <= MAX, "Image exceeds 8 MiB")
        item["image"] = picture(root, img.read_bytes())
    current = {item["image"] for item in refs}
    check(len(current) == len(refs), "Use distinct reference images")
    treatments = {treatment(item) for item in options}
    check(len(treatments) == len(options), "Use distinct treatments")
    pinned = set()
    for number in range(1, n + 1):
        earlier = state(root, number)
        for ref, note in zip(earlier["references"], earlier["feedback"]["references"]):
            if note["vote"] in ("exclude", "replace"):
                pinned.discard(ref["image"])
                check(
                    ref["image"] not in current,
                    "Remove rejected reference: " + ref["title"],
                )
            elif note["vote"] == "keep":
                pinned.add(ref["image"])
    check(pinned <= current, "Retain the selected references")
    for item in refs:
        item["pinned"] = item["image"] in pinned
    if prev["action"] == "refine":
        old = state(root, n)["directions"]
        check(treatments - {treatment(d) for d in old}, "Include a new revision")
        if prev.get("choice") and not any(
            note["vote"] in ("exclude", "replace") for note in prev["references"]
        ):
            check(
                treatment(old[prev["choice"] - 1]) in treatments,
                "Include the chosen baseline",
            )
    write(root / f"round-{n+1}.json", r)
    return n + 1


def submit(root, f):
    n = latest(root)
    check(f["number"] == n, "Раунд сменился. Обновите страницу.")
    r = state(root, n)
    check(not r["feedback"], "Ответ уже сохранён")
    action = f["action"]
    check(action in ACTIONS[r["stage"]])
    choice = f.get("choice")
    if action == "approve":
        check(
            position(choice, r["directions"]),
            "Выберите вариант",
        )
    if choice is not None:
        check(position(choice, r.get("directions", [])))
    notes = f["references"]
    check(isinstance(notes, list) and len(notes) == len(r["references"]))
    for note in notes:
        check(note["vote"] in ("open", "keep", "exclude", "replace"))
        string(note["note"])
    for field in ("keep", "change"):
        string(f[field])
    added = f["added"]
    check(isinstance(added, list) and len(added) <= 12, "Не более 12 новых примеров")
    if action == "approve":
        check(
            not added
            and not f["change"].strip()
            and all(x["vote"] not in ("exclude", "replace") for x in notes),
            "Сначала запросите доработку с учётом изменений",
        )
    if action == "explore":
        check(
            any(x["vote"] in ("open", "keep") for x in notes) or added,
            "Добавьте пример или повторите подбор",
        )
    for item in added:
        string(item["note"])
        if "url" in item:
            link(item["url"])
        else:
            item["image"] = picture(
                root, base64.b64decode(item.pop("data"), validate=True)
            )
    write(root / f"feedback-{n}.json", f)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, data, kind="application/json", status=200, study=False):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; font-src data:; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
            if study
            else "default-src 'none'; frame-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.end_headers()
        self.wfile.write(data)

    def serve(self, post):
        root = self.server.root
        host = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != host or (
            post and self.headers.get("Origin") != "http://" + host
        ):
            return self.send_error(403)
        try:
            if post and self.path == "/ping":
                check(self.headers.get("Content-Length", "0") == "0")
                name = feedback_inbox.post(root, latest(root))
                return self.reply(json.dumps(name).encode())
            if post and self.path == "/feedback":
                size = int(self.headers.get("Content-Length", "0"))
                check(
                    self.headers.get("Content-Type") == "application/json"
                    and 0 < size <= 32 * 1024**2,
                    "Сократите объём вложений до 23 МБ",
                )
                submit(root, json.loads(self.rfile.read(size)))
                return self.reply(b"{}")
            if not post:
                if self.path == "/":
                    return self.reply(
                        localize(
                            (SKILL / "assets/board.html").read_text(encoding="utf-8"),
                            language(root),
                        ).encode(),
                        "text/html; charset=utf-8",
                    )
                if re.fullmatch(r"/[0-9a-f]{64}\.html", self.path):
                    p = root / self.path[1:]
                    check(not p.is_symlink())
                    return self.reply(
                        p.read_bytes(), "text/html; charset=utf-8", study=True
                    )
                if self.path == "/latest":
                    n = latest(root)
                    return self.reply(
                        json.dumps(
                            [
                                n,
                                (root / f"feedback-{n}.json").exists(),
                                feedback_inbox.recent(root),
                                True,
                            ]
                        ).encode()
                    )
                if re.fullmatch("/round/[0-9]+", self.path):
                    return self.reply(
                        json.dumps(state(root, int(self.path[7:]))).encode()
                    )
                if re.fullmatch(r"/[0-9a-f]{64}\.(png|jpeg|webp)", self.path):
                    p = root / self.path[1:]
                    check(not p.is_symlink())
                    return self.reply(p.read_bytes(), "image/" + p.suffix[1:])
            self.send_error(404)
        except (
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
            OSError,
            RecursionError,
        ) as e:
            self.reply(
                json.dumps(
                    localize(
                        str(e)
                        if isinstance(e, ValueError)
                        else "Не удалось сохранить. Обновите страницу.",
                        language(root),
                    )
                ).encode(),
                status=400,
            )

    def do_GET(self):
        self.serve(False)

    def do_POST(self):
        self.serve(True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("name")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("publish").add_argument("manifest", type=Path)
    serve = commands.add_parser("serve")
    serve.add_argument("--open", action="store_true")
    serve.add_argument("--port", type=int, default=0)
    wait = commands.add_parser("wait")
    wait.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()
    root = artifact_path(args.name, "art-direction", project_dir=args.project.resolve())
    if args.command == "publish":
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        print(root, "round", publish(root, args.manifest))
        return
    n = latest(root)
    check(n, "Publish a round first")
    if args.command == "wait":
        until = time.monotonic() + args.timeout
        while not (root / f"feedback-{n}.json").exists():
            if time.monotonic() >= until:
                sys.exit("Pending. No decision.")
            time.sleep(0.5)
        print(root)
        print((root / f"feedback-{n}.json").read_text())
        return
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.root = root
        url = f"http://127.0.0.1:{server.server_port}/"
        print(url, flush=True)
        if args.open:
            webbrowser.open(url)
        server.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, TypeError, KeyboardInterrupt) as e:
        sys.exit(str(e))
