"""Project-local feedback. An event is an immutable JSON file in a named artifact directory."""

import argparse
import json
import os
from pathlib import Path
import re
import tempfile
import time
import uuid

from humane_setup import artifact_root

EVENT = re.compile(r"(feedback|note|ping)-(\d+)(?:-([0-9a-f]{32}))?\.json")
STATES = ("sent", "received", "working", "done")


def atomic(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent) as tmp:
        tmp.write(json.dumps(value, ensure_ascii=False).encode())
        tmp.flush()
        os.link(tmp.name, path)


def post(root, number, message=None):
    if not (root / f"round-{number}.json").is_file():
        raise ValueError("Unknown round")
    kind = "ping" if message is None else "note"
    if message is not None and not 0 < len(message.strip()) <= 10000:
        raise ValueError("Supply a short note")
    path = root / f"{kind}-{number}-{uuid.uuid4().hex}.json"
    atomic(path, dict(action=kind, number=number, change=message or ""))
    return path.name


def receipt(path):
    match = EVENT.fullmatch(path.name)
    if not match or path.is_symlink() or not path.is_file():
        raise ValueError("Invalid event")
    kind, n, _ = match.groups()
    if kind == "feedback" and (path.parent / f"round-{int(n)+1}.json").is_file():
        return "ready"
    for status in reversed(STATES[1:]):
        if path.with_suffix("." + status).is_file():
            return status
    return "sent"


def advance(path, status):
    current = receipt(path)
    if current in ("done", "ready") or status not in (
        {"received"}
        if current == "sent"
        else {"working", "done"}
        if current == "received"
        else {"done"}
    ):
        raise ValueError(f"Cannot move from {current} to {status}")
    atomic(path.with_suffix("." + status), dict(time=time.time()))


def files(root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Unknown feedback source")
    return [
        p for p in root.glob("*.json") if EVENT.fullmatch(p.name) and not p.is_symlink()
    ]


def recent(root):
    events = files(root)
    if not events:
        return None
    path = max(events, key=lambda p: p.stat().st_mtime_ns)
    return dict(
        id=path.name, number=int(EVENT.fullmatch(path.name)[2]), status=receipt(path)
    )


def pending(roots, timeout=0, include_open=False):
    end = time.monotonic() + timeout
    while True:
        result = []
        for root in roots:
            for path in files(root):
                status = receipt(path)
                if status != "sent" and not (
                    include_open and status in ("received", "working")
                ):
                    continue
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                    if not isinstance(data, dict):
                        raise ValueError()
                except ValueError:
                    data = {"error": "Unreadable event"}
                result.append(
                    dict(
                        source=root.name,
                        id=path.name,
                        status=status,
                        number=int(EVENT.fullmatch(path.name)[2]),
                        payload=data,
                    )
                )
        if result or time.monotonic() >= end:
            return result
        time.sleep(0.5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    scan = commands.add_parser("scan")
    scan.add_argument("sources", nargs="+")
    scan.add_argument("--timeout", type=int, default=0)
    scan.add_argument("--open", action="store_true")
    ack = commands.add_parser("mark")
    ack.add_argument("source")
    ack.add_argument("event")
    ack.add_argument("status", choices=STATES[1:])
    note = commands.add_parser("note")
    note.add_argument("source")
    note.add_argument("round", type=int)
    note.add_argument("message")
    args = parser.parse_args()
    base = artifact_root(project_dir=args.project.resolve())

    def source(name):
        if (
            not name
            or Path(name).name != name
            or name.startswith(".")
            or (base / name).is_symlink()
        ):
            parser.error("Use an artifact directory name")
        return base / name

    try:
        if args.command == "scan":
            print(
                json.dumps(
                    pending(
                        [source(n) for n in dict.fromkeys(args.sources)],
                        args.timeout,
                        args.open,
                    ),
                    ensure_ascii=False,
                )
            )
        elif args.command == "note":
            print(post(source(args.source), args.round, args.message))
        else:
            if not EVENT.fullmatch(args.event):
                parser.error("Invalid event name")
            advance(source(args.source) / args.event, args.status)
            print(args.status)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
