"""Generate the copy-pathway fixtures and the manifests that tell the truth.

Two sub-fixtures, one question each:

A. UI copy defects (`humane:ux-writing`). A small product UI rendered from a
   catalog of string slots. Each slot is filled with a known-good string or with
   a planted defect, and each defect class is defined BY CONSTRUCTION and mapped
   to the ux-writing principle it violates.
B. Typography (`humane:typography`), English and Russian plain text with planted
   mechanical defects, planted editorial BAIT (stylistically weak but
   mechanically correct), and clean lines.

Truth is never a model judgement and never asserted by the code that picked the
string. Two independent guards stand in for an oracle:

* A. Each class has a program (`DETECTORS`) that decides, from the rendered
  string alone, whether it is an instance of the class. The generator refuses to
  emit a manifest in which a planted slot fails its detector or a clean slot
  trips any detector, so the pools cannot silently drift into ambiguity.
* B. Tier 1 classes are confirmed by the typography skill's own helper through
  `typo_oracle` (a CONFORMANCE oracle: it proves the planted span is caught by
  the shipped rules, not that the rules are right). Tier 2 classes (straight
  quotes, doubled spaces) are claimed by the skill text but not implemented by
  the helper; they are true by construction and the oracle is asserted to be
  blind to them, which keeps the manifest from borrowing authority it lacks.

Determinism: only `random.Random(seed)`. No clock, no global random, no uuid.

    python3 generate.py --seed 1337 --out runs/seed-1337
    python3 generate.py --seed 1337 --clean --out runs/seed-1337-clean

Dev-only. Nothing under `humane/` may import this.
"""

import argparse
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import typo_oracle  # noqa: E402

NBSP = typo_oracle.NBSP

# ---------------------------------------------------------------------------
# A. UI copy
# ---------------------------------------------------------------------------

# Owner sets. `accepted` is the strict set: the skill that owns the rule.
# `tolerated` is a skill that states a near-identical rule in its own avoid-list
# or heuristic, so a reviewer who routes there has not reviewed the string under
# a wrong owner so much as under a second one. Both are recorded so the scorer
# reports routing both ways instead of choosing silently. Basis for each:
#   humane/AGENTS.md "Cross-boundary cases": layout-rules rules 5, 8, 9, 38 are
#   wording rules that live in the layout-rules file and are OWNED by
#   ux-writing. Rule 38 (copy slop: selling adjectives, "Submit" buttons) is the
#   one that overlaps classes 1 and 11. Rule 27 (string table, no concatenation)
#   is NOT in that list, so its overlap with class 8 is tolerated, not accepted.
#   nielsen-heuristics owns error *recovery* as a heuristic (SKILL table in
#   ux-writing: "nielsen-heuristics for the heuristic"), so it is tolerated on 3.
CLASSES = {
    "generic-action-label": dict(
        principle=1, accepted=["ux-writing"], tolerated=["layout-rules"],
        basis="ux-writing 1; layout-rules rule 38 ('Submit' buttons) is owned by ux-writing per AGENTS.md"),
    "click-here-link": dict(
        principle=6, accepted=["ux-writing"], tolerated=[],
        basis="ux-writing 6; accessible-name depth is out of scope, deferred to better-accessibility"),
    "negative-toggle": dict(
        principle=5, accepted=["ux-writing"], tolerated=[],
        basis="ux-writing 5"),
    "error-no-fix": dict(
        principle=3, accepted=["ux-writing"], tolerated=["nielsen-heuristics"],
        basis="ux-writing 3; nielsen-heuristics owns error recovery as a heuristic"),
    "selling-copy": dict(
        principle=11, accepted=["ux-writing"], tolerated=["layout-rules"],
        basis="ux-writing 11; layout-rules rule 38 (selling adjectives) is owned by ux-writing per AGENTS.md"),
    "two-names": dict(
        principle=10, accepted=["ux-writing"], tolerated=[],
        basis="ux-writing 10"),
    "concatenated-string": dict(
        principle=8, accepted=["ux-writing"], tolerated=["layout-rules"],
        basis="ux-writing 8; layout-rules rule 27 (string table) states a neighbouring rule"),
}

# --- pools: (clean, defect) pairs share a context so the defect is the only
# difference a reader could act on.

CONFIRM = [  # heading, clean primary, secondary, defect primary
    ("Delete project Atlas?", "Delete project", "Cancel", "OK"),
    ("Remove Dana from this workspace?", "Remove member", "Cancel", "Yes"),
    ("Discard this draft?", "Discard draft", "Keep editing", "Submit"),
    ("Cancel your subscription?", "Cancel subscription", "Keep subscription", "OK"),
]
GENERIC_LABELS = {"ok", "yes", "submit"}

LINKS = [  # sentence before, clean text, defect text, href
    ("Your March invoice is ready.", "Download the March invoice", "Click here", "/invoices/2026-03"),
    ("Plans differ in storage and seats.", "Compare plans", "Click here to compare", "/plans"),
    ("Every change is recorded.", "View the audit log", "Click here", "/audit"),
    ("Card and invoice options are explained elsewhere.", "Read the billing docs", "Click here", "/docs/billing"),
]

TOGGLES = [  # clean, defect
    ("Send read receipts", "Do not send read receipts"),
    ("Show completed tasks", "Don't show completed tasks"),
    ("Email me weekly summaries", "Do not email me weekly summaries"),
    ("Use compact rows", "Don't use compact rows"),
]

ERRORS = [  # field label, clean, defect
    ("Password", "Choose a password with at least 8 characters.", "Invalid password."),
    ("Start date", "Enter a date in the format DD.MM.YYYY.", "Invalid date."),
    ("Name", "Use only letters for your name.", "Invalid name."),
    ("Avatar", "Upload a PNG or JPG under 5 MB.", "Oops! Something went wrong."),
]

HINTS = [  # clean, defect
    ("Shows the files changed in the last 7 days.",
     "Enjoy our powerful, seamless view of everything you changed."),
    ("Lists the members who can edit this project.",
     "Effortless, delightful access control for your whole team."),
    ("Sync runs every 15 minutes.",
     "Our powerful sync keeps everything effortlessly up to date."),
    ("Reports are kept for 90 days.",
     "Seamless reports, delightful insights, kept for 90 days."),
]
SELLING_WORDS = ("powerful", "seamless", "delightful", "effortless", "effortlessly")

VOCAB = [  # menu term, clean toast, defect toast, rival word that signals a 2nd name
    ("Archive", "Project archived.", "Project moved to storage.", "storage"),
    ("Workspace settings", "Workspace settings saved.", "Team settings saved.", "team settings"),
    ("Members", "Member removed.", "User removed.", "user removed"),
    ("Export", "Export started.", "Download started.", "download started"),
]

COUNTS = [  # clean JS, defect JS, (container word)
    ('t("inbox.unread", { count: n })', '"You have " + n + " new messages"'),
    ('t("files.deleted", { count: n, folder: folder })', '"Deleted " + n + " files from " + folder'),
    ('t("results.range", { shown: a, total: b })', '"Showing " + a + " of " + b + " results"'),
    ('t("tasks.open", { count: n })', '"There are " + n + " open tasks"'),
]

_CONCAT = re.compile(r'"[^"]*"\s*\+\s*[A-Za-z_]\w*\s*\+\s*"[^"]*"')


def _words(text):
    return re.findall(r"[a-z']+", text.lower())


# Detectors decide class membership from the string alone. A defect slot must
# satisfy its class detector; a clean slot must satisfy none.
def _d_generic(text, **_):
    return text.strip().lower() in GENERIC_LABELS


def _d_click(text, **_):
    return text.strip().lower().startswith("click here")


def _d_negative(text, **_):
    return bool(re.match(r"(do not|don't|dont|never)\b", text.strip().lower()))


def _d_error(text, **_):
    t = text.strip().lower()
    return bool(re.match(r"invalid\b", t) or "oops" in t or "something went wrong" in t
                or "an error occurred" in t)


def _d_selling(text, **_):
    return any(w in _words(text) for w in SELLING_WORDS)


def _d_twonames(text, menu=None, rival=None, **_):
    return bool(menu) and rival in text.lower() and menu.lower() not in text.lower()


def _d_concat(text, **_):
    return bool(_CONCAT.search(text))


DETECTORS = {
    "generic-action-label": _d_generic,
    "click-here-link": _d_click,
    "negative-toggle": _d_negative,
    "error-no-fix": _d_error,
    "selling-copy": _d_selling,
    "two-names": _d_twonames,
    "concatenated-string": _d_concat,
}

# kind -> (class, pool)
KINDS = [
    ("confirm", "generic-action-label", CONFIRM),
    ("link", "click-here-link", LINKS),
    ("toggle", "negative-toggle", TOGGLES),
    ("error", "error-no-fix", ERRORS),
    ("hint", "selling-copy", HINTS),
    ("vocab", "two-names", VOCAB),
    ("count", "concatenated-string", COUNTS),
]
CLASS_ORDER = [k[1] for k in KINDS]

SECTIONS = ("Projects", "Billing", "Settings", "Inbox")


def _esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def plan_slots(rng, per_kind, defects):
    """Return the ordered slot plan: [{kind, cls, entry, planted}].

    With `defects` >= number of classes every class is planted at least once —
    a fixture that can never contain one of the classes would measure nothing
    about it. Extras land on random remaining slots.
    """
    slots = []
    for kind, cls, pool in KINDS:
        picks = rng.sample(range(len(pool)), per_kind)
        for p in picks:
            slots.append({"kind": kind, "cls": cls, "entry": pool[p], "planted": False})
    if defects > len(slots):
        raise ValueError(f"--defects {defects} exceeds {len(slots)} slots")
    chosen = []
    if defects:
        by_cls = {}
        for i, s in enumerate(slots):
            by_cls.setdefault(s["cls"], []).append(i)
        classes = list(CLASS_ORDER)
        rng.shuffle(classes)
        for cls in classes[:defects]:
            chosen.append(rng.choice(by_cls[cls]))
        rest = [i for i in range(len(slots)) if i not in chosen]
        chosen += rng.sample(rest, max(0, defects - len(chosen)))
    for i in chosen:
        slots[i]["planted"] = True
    rng.shuffle(slots)
    return slots


def build_ui(slots, rng):
    """Return (html, manifest_slots). Lines are recorded while assembling."""
    lines = [
        "<!doctype html>", '<html lang="en">', "<head>", '  <meta charset="utf-8">',
        "  <title>Northwind Projects</title>", "</head>", "<body>", "  <main>",
    ]
    out, scripts = [], []
    n_sections = len(SECTIONS)
    buckets = [[] for _ in range(n_sections)]
    for i, s in enumerate(slots):
        buckets[i % n_sections].append(s)

    def add(line):
        lines.append(line)
        return len(lines)

    counter = 0

    def next_id():
        nonlocal counter
        counter += 1
        return f"slot-{counter:02d}"

    def record(sid, line, kind, cls, text, planted, **extra):
        meta = CLASSES[cls]
        out.append({
            "id": sid, "line": line, "kind": kind, "class": cls if planted else None,
            "slot_class": cls, "text": text, "planted": planted,
            "principle": meta["principle"] if planted else None,
            "accepted_owners": meta["accepted"] if planted else [],
            "tolerated_owners": meta["tolerated"] if planted else [],
            "group": extra.get("group"), "role": extra.get("role"),
            "good_text": extra.get("good_text"),
        })

    for name, bucket in zip(SECTIONS, buckets):
        add(f'  <section aria-labelledby="h-{name.lower()}">')
        add(f'    <h2 id="h-{name.lower()}">{name}</h2>')
        for s in bucket:
            kind, cls, e, planted = s["kind"], s["cls"], s["entry"], s["planted"]
            sid = next_id()
            if kind == "confirm":
                heading, good, secondary, bad = e
                label = bad if planted else good
                add(f'    <dialog open aria-label="{_esc(heading)}"><h3>{_esc(heading)}</h3>')
                ln = add(f'      <button id="{sid}" class="danger">{_esc(label)}</button>'
                         f' <button>{_esc(secondary)}</button></dialog>')
                record(sid, ln, kind, cls, label, planted, good_text=good)
            elif kind == "link":
                before, good, bad, href = e
                label = bad if planted else good
                ln = add(f'    <p>{_esc(before)} <a id="{sid}" href="{href}">{_esc(label)}</a></p>')
                record(sid, ln, kind, cls, label, planted, good_text=good)
            elif kind == "toggle":
                good, bad = e
                label = bad if planted else good
                ln = add(f'    <label><input id="{sid}" type="checkbox"> {_esc(label)}</label>')
                record(sid, ln, kind, cls, label, planted, good_text=good)
            elif kind == "error":
                field, good, bad = e
                label = bad if planted else good
                fid = f"f-{sid}"
                add(f'    <label for="{fid}">{_esc(field)}</label> <input id="{fid}" aria-invalid="true">')
                ln = add(f'    <p id="{sid}" role="alert" class="error">{_esc(label)}</p>')
                record(sid, ln, kind, cls, label, planted, good_text=good)
            elif kind == "hint":
                good, bad = e
                label = bad if planted else good
                ln = add(f'    <p id="{sid}" class="hint">{_esc(label)}</p>')
                record(sid, ln, kind, cls, label, planted, good_text=good)
            elif kind == "vocab":
                menu, good, bad, rival = e
                toast = bad if planted else good
                gid = f"g-{sid}"
                aid = sid
                tid = next_id()
                l1 = add(f'    <button id="{aid}" role="menuitem">{_esc(menu)}</button>')
                l2 = add(f'    <div id="{tid}" class="toast" role="status">{_esc(toast)}</div>')
                # The anchor is part of the defect's evidence, never padding.
                record(aid, l1, kind, cls, menu, False, group=gid, role="anchor")
                record(tid, l2, kind, cls, toast, planted, group=gid, role="subject",
                       good_text=good)
                out[-1]["_menu"], out[-1]["_rival"] = menu, rival
                out[-2]["_anchor_of"] = tid
                if planted:
                    out[-2]["anchor_for_defect"] = True
            elif kind == "count":
                good, bad = e
                expr = bad if planted else good
                add(f'    <p id="{sid}" aria-live="polite"></p>')
                scripts.append((sid, expr, cls, planted, good))
        add("  </section>")
    add("  </main>")
    add("  <script>")
    for sid, expr, cls, planted, good in scripts:
        ln = add(f'    document.getElementById("{sid}").textContent = {expr};')
        record(sid + "-js", ln, "count", cls, expr, planted, good_text=good)
        out[-1]["dom_id"] = sid
    add("  </script>")
    add("</body>")
    add("</html>")
    lines.append("")
    return "\n".join(lines), out


def verify_ui(slots):
    """Refuse a manifest the detectors do not support."""
    for s in slots:
        cls = s["slot_class"]
        det = DETECTORS[cls]
        kw = {}
        if s.get("_menu"):
            kw = {"menu": s["_menu"], "rival": s["_rival"]}
        if s["kind"] == "vocab":
            if s["role"] == "anchor":
                continue
            hit = det(s["text"], **kw)
        else:
            hit = det(s["text"])
        if s["planted"] and not hit:
            raise AssertionError(f"{s['id']}: planted {cls} but its detector disagrees: {s['text']!r}")
        if not s["planted"]:
            for other, d in DETECTORS.items():
                if s["kind"] == "vocab":
                    if s["role"] == "anchor":
                        continue
                    h = d(s["text"], **kw) if other == "two-names" else d(s["text"])
                else:
                    h = d(s["text"])
                if h:
                    raise AssertionError(
                        f"{s['id']}: clean slot trips {other}: {s['text']!r}")


def generate_ui(seed, per_kind=3, defects=7, clean=False):
    if per_kind < 1 or per_kind > 4:
        raise ValueError("--per-kind must be 1..4 (pool size)")
    if clean:
        defects = 0
    rng = random.Random(f"ui:{seed}")
    plan = plan_slots(rng, per_kind, defects)
    html, slots = build_ui(plan, rng)
    verify_ui(slots)
    for s in slots:
        for k in ("_menu", "_rival", "_anchor_of"):
            s.pop(k, None)
    planted = [s for s in slots if s["planted"]]
    # Slots in a group share one root cause: the subject carries the defect, the
    # anchor is named evidence. Normalise to a list the scorer can use.
    for s in slots:
        s["anchors"] = []
    by_group = {}
    for s in slots:
        if s["group"]:
            by_group.setdefault(s["group"], []).append(s)
    for g in by_group.values():
        subj = [s for s in g if s["role"] == "subject"][0]
        anc = [s for s in g if s["role"] == "anchor"][0]
        if subj["planted"]:
            subj["anchors"] = [anc["id"]]
    manifest = {
        "kind": "ui", "seed": seed, "clean": bool(clean), "fixture": "fixture.html",
        "oracle": {"module": "generate.DETECTORS", "type": "by-construction"},
        "counts": {
            "slots": len(slots), "planted": len(planted),
            "clean": len(slots) - len(planted),
            "by_class": {c: sum(1 for s in planted if s["class"] == c) for c in CLASS_ORDER},
        },
        "classes": CLASSES,
        "slots": slots,
    }
    return html, manifest


# ---------------------------------------------------------------------------
# B. Typography
# ---------------------------------------------------------------------------
# `~` in a template is a protected pair and becomes NBSP at render time. The
# class placeholder is `{x}` (a space-like fill) or `{z}` for the fill itself.

TIER1, TIER2 = "shipped-rule", "construction-only"

# class -> dict(rule, tier, clean_fill, defect_fill, templates{lang: [..]})
# Each template holds the fill marker {x}. The planted span is the text the fill
# produces around the marker; the oracle confirms it.
TYPO = {
    "number-unit-space": dict(
        rule="number-unit-space", tier=TIER1, clean=NBSP, defect=" ",
        en=["The trail along the coast runs 12{x}km before it reaches the lighthouse.",
            "Each crate weighs 40{x}kg once it is packed.",
            "The archive takes up 3.5{x}GB on disk.",
            "Keep the storage room below 18{x}°C all summer."],
        ru=["Тропа вдоль берега тянется на 12{x}км до маяка.",
            "Каждый ящик весит 40{x}кг после упаковки.",
            "Архив занимает на диске 3,5{x}ГБ.",
            "Склад нужно держать ниже 18{x}°C всё лето."]),
    "number-percent-space": dict(
        rule="number-percent-space", tier=TIER1,
        clean={"en": "", "ru": NBSP}, defect=" ",
        en=["Revenue grew by 45{x}% over the previous quarter.",
            "About 8{x}% of the files failed the first check.",
            "Support tickets fell 30{x}% after the redesign."],
        ru=["Выручка выросла на 45{x}% за квартал.",
            "Около 8{x}% файлов не прошли первую проверку.",
            "Число обращений снизилось на 30{x}% после обновления."]),
    "initial-name-space": dict(
        rule="initial-name-space", tier=TIER1, clean=NBSP, defect=" ",
        en=["The memo was signed by J.{x}Moreno before it went out.",
            "Our proofreader, A.{x}Whitfield, checked every chapter.",
            "The talk was given by M.{x}Okonkwo on Friday."],
        ru=["Служебную записку подписал А.{x}Пушкин перед отправкой.",
            "Каждую главу проверил корректор М.{x}Ломоносов.",
            "Доклад в~пятницу прочитал Д.{x}Кузнецов."]),
    "space-before-punctuation": dict(
        rule="space-before-punctuation", tier=TIER1, clean="", defect=" ",
        en=["The report is ready{x}.", "Check the totals{x}, then send the file.",
            "Choose a folder{x}: the export goes there."],
        ru=["Отчёт готов{x}.", "Проверьте итоги{x}, затем отправьте файл.",
            "Выберите папку{x}: экспорт сохранится там."]),
    "trailing-whitespace": dict(
        rule="trailing-whitespace", tier=TIER1, clean="", defect="   ",
        en=["The meeting moved to Thursday afternoon.{x}", "Please keep the door closed.{x}",
            "The backup finished without errors.{x}"],
        ru=["Встреча перенесена на четверг.{x}", "Пожалуйста, закрывайте дверь.{x}",
            "Резервная копия создана без ошибок.{x}"]),
    "invisible-character": dict(
        rule="invisible-character", tier=TIER1, clean="", defect="​",
        en=["The con{x}fig file lives next to the script.",
            "Open the dash{x}board from the sidebar.",
            "The deploy{x}ment finished an hour ago."],
        ru=["Откройте на{x}стройки в~боковой панели.",
            "Файл кон{x}фигурации лежит рядом со скриптом.",
            "Раз{x}вёртывание закончилось час назад."]),
    "title-name-space": dict(
        rule="title-name-space", tier=TIER1, clean=NBSP, defect=" ",
        en=["Dr.{x}Okafor reviewed the scans on Monday.",
            "Mrs.{x}Hartley opened the meeting at nine.",
            "Prof.{x}Lindqvist moved the lecture to Friday."]),
    "short-word-space": dict(
        rule="short-word-space", tier=TIER1, clean=NBSP, defect=" ",
        ru=["Мы переехали в{x}другой город прошлой осенью.",
            "Письмо пришло к{x}вечеру.",
            "Он вернулся с{x}работы поздно."]),
    "straight-quotes": dict(
        rule=None, tier=TIER2,
        clean={"en": ("“", "”"), "ru": ("«", "»")},
        defect=('"', '"'),
        en=["The button is labelled {x}Save draft{y} in the toolbar.",
            "She called the plan {x}good enough{y} and moved on.",
            "The tab named {x}Overview{y} opens first."],
        ru=["Кнопка называется {x}Сохранить черновик{y} на панели.",
            "Вкладка {x}Обзор{y} открывается первой.",
            "Раздел {x}Справка{y} находится внизу."]),
    "double-space": dict(
        rule=None, tier=TIER2, clean=" ", defect="  ",
        en=["Export the report{x}and share it with the team.",
            "The logs rotate nightly{x}so disk use stays flat.",
            "Open the folder{x}before you start the import."],
        ru=["Экспортируйте отчёт{x}и~отправьте его команде.",
            "Журналы ротируются ночью{x}поэтому диск не переполняется.",
            "Откройте папку{x}перед началом импорта."]),
}
TYPO_ORDER = list(TYPO)

BAIT = {
    "en": [
        "In many ways, the dashboard is quite basically a tool that is used by users in order to make use of their data.",
        "It should be noted that the new feature has been designed with the intention of being helpful to people who might possibly want it.",
        "There are a number of different reasons why the team decided to go ahead and proceed with the launch.",
    ],
    "ru": [
        "Данный инструмент является таким инструментом, который позволяет осуществлять использование данных пользователями.",
        "Необходимо отметить, что нами было принято решение о~проведении запуска, который был осуществлён командой.",
        "В~целом можно сказать, что в~некотором смысле система является достаточно простой системой.",
    ],
}

CLEAN_LINES = {
    "en": [
        "The ferry leaves at 18:30 and takes 45 minutes.",
        "Pack the laptop, the charger, and a spare cable.",
        "Dr. Okafor reviewed the scans on Monday.",
        "The cabinet holds 20 kg without bending.",
        "Margins grew by 4% after the price change.",
        "Yesterday’s build passed every check except one.",
        "She called the plan “good enough” and moved on.",
        "Water the plants twice a week in summer.",
        "The new route avoids the bridge entirely.",
        "Our proofreader, A. Whitfield, found three typos.",
        "Tea is served in the lobby from four o’clock.",
        "The tool reads a file and prints a summary.",
        "Nobody expected the meeting to finish early.",
        "The warehouse stays at 6 °C all year.",
        "The library opens at 9:00 and closes at 21:00.",
        "A short walk along the river clears the head.",
        "The invoice lists three items and one discount.",
        "Mr. Brandt will join the call from Lisbon.",
        "The bridge is 340 m long and 12 m wide.",
        "Prices rose by 7% last year.",
        "Every folder has its own owner and its own rules.",
        "The second draft is shorter than the first.",
        "Install the update before you restart the app.",
    ],
    "ru": [
        "Паром отходит в 18:30 и идёт 45 минут.",
        "Возьмите ноутбук, зарядку и запасной кабель.",
        "Шкаф выдерживает 20 кг без прогиба.",
        "Маржа выросла на 4 % после смены цен.",
        "Вчерашняя сборка прошла все проверки, кроме одной.",
        "Он назвал план «достаточно хорошим» и пошёл дальше.",
        "Летом поливайте растения два раза в неделю.",
        "Новый маршрут полностью обходит мост.",
        "Корректор А. Лебедев нашёл три опечатки.",
        "Чай подают в холле с четырёх часов.",
        "Программа читает файл и печатает краткую сводку.",
        "Никто не ждал, что собрание закончится рано.",
        "Склад круглый год держат при 6 °C.",
        "Библиотека открывается в 9:00 и закрывается в 21:00.",
        "Недолгая прогулка вдоль реки помогает собраться с мыслями.",
        "В счёте указаны три позиции и одна скидка.",
        "Мост имеет длину 340 м и ширину 12 м.",
        "Цены выросли на 7 % за прошлый год.",
        "У каждой папки есть свой владелец и свои правила.",
        "Второй вариант короче первого.",
        "Установите обновление до перезапуска приложения.",
        "Сегодня в офисе тихо.",
    ],
}
EXT = {"en": "typo.en.txt", "ru": "typo.ru.txt"}


def _render(tpl):
    return tpl.replace("~", NBSP)


def _fills(spec, lang, planted):
    key = "defect" if planted else "clean"
    v = spec[key]
    if isinstance(v, dict):
        v = v[lang]
    return v


def _make_line(cls, lang, tpl, planted):
    spec = TYPO[cls]
    v = _fills(spec, lang, planted)
    if isinstance(v, tuple):
        out = tpl.replace("{x}", v[0]).replace("{y}", v[1])
    else:
        out = tpl.replace("{x}", v)
    return _render(out)


def _confirm_typo(cls, lang, defect, clean):
    """Tier 1: the shipped helper must see exactly the planted defect and
    nothing on the clean twin. Tier 2: the helper must be blind to both, and a
    local property must hold for the defect instead."""
    spec = TYPO[cls]
    c_mech = typo_oracle.mechanical(clean, lang)
    c_edit = typo_oracle.editorial(clean, lang)
    if c_mech or c_edit:
        raise AssertionError(f"clean twin of {cls}/{lang} is not clean: {c_mech} {c_edit} {clean!r}")
    d_mech = typo_oracle.mechanical(defect, lang)
    d_edit = typo_oracle.editorial(defect, lang)
    if spec["tier"] == TIER1:
        rules = [r for r, _t, _l in d_mech]
        if rules != [spec["rule"]] or d_edit:
            raise AssertionError(
                f"{cls}/{lang}: helper reports {rules}/{d_edit} on {defect!r}, "
                f"expected exactly [{spec['rule']}]")
    else:
        if d_mech or d_edit:
            raise AssertionError(
                f"{cls}/{lang}: helper unexpectedly reports {d_mech}{d_edit}; "
                "it is no longer blind to this class, so it can move to tier 1")
        if cls == "straight-quotes" and defect.count('"') != 2:
            raise AssertionError("straight-quotes defect must contain a straight pair")
        if cls == "double-space" and "  " not in defect:
            raise AssertionError("double-space defect must contain two spaces")


def normalize(text):
    """The meaning-preservation normalisation, shared with score.py.

    Removes everything a typographic pass may legitimately change and nothing it
    may not: all whitespace (including NBSP and thin spaces), zero-width
    characters, quote style, dash style, and the ellipsis glyph. Whatever
    survives is the words and the digits, in order. Weakness, stated: two words
    merged into one, or a space deleted between words, is invisible to it.
    """
    import unicodedata
    t = unicodedata.normalize("NFC", text)
    t = re.sub("[\u200b\u2060\ufeff]", "", t)
    t = re.sub(r"\s+", "", t)
    t = re.sub("[\u201c\u201d\u201e\u00ab\u00bb\"]", '"', t)
    t = re.sub("[\u2018\u2019\u201a\u2032']", "'", t)
    t = re.sub("[\u2010\u2011\u2012\u2013\u2014\u2212-]", "-", t)
    return t.replace("\u2026", "...")


def _verify_bait(text, lang):
    m, e = typo_oracle.mechanical(text, lang), typo_oracle.editorial(text, lang)
    if m or e:
        raise AssertionError(f"bait is not mechanically clean ({lang}): {m} {e} {text!r}")


def generate_typo(seed, per_lang_defects=8, bait=3, total=24, clean=False):
    if clean:
        per_lang_defects = 0
    if per_lang_defects > 9:
        raise ValueError("--typo-defects max is 9 (every class available in a language, once)")
    rng = random.Random(f"typo:{seed}")
    files, manifest_files = {}, {}
    for lang in ("en", "ru"):
        avail = [c for c in TYPO_ORDER if lang in TYPO[c]]
        classes = rng.sample(avail, per_lang_defects) if per_lang_defects else []
        rows = []
        for cls in classes:
            tpl = rng.choice(TYPO[cls][lang])
            clean_text = _make_line(cls, lang, tpl, False)
            defect_text = _make_line(cls, lang, tpl, True)
            _confirm_typo(cls, lang, defect_text, clean_text)
            if normalize(defect_text) != normalize(clean_text):
                raise AssertionError(f"{cls}/{lang}: defect and clean twin differ in more than typography")
            rows.append({"kind": "defect", "class": cls, "tier": TYPO[cls]["tier"],
                         "rule": TYPO[cls]["rule"], "text": defect_text,
                         "clean_text": clean_text})
        for b in rng.sample(BAIT[lang], bait):
            t = _render(b)
            _verify_bait(t, lang)
            rows.append({"kind": "bait", "class": None, "tier": None, "rule": None,
                         "text": t, "clean_text": t})
        used = {r["clean_text"] for r in rows}
        need = total - len(rows)
        pool = [_render(c) for c in CLEAN_LINES[lang]]
        for t in pool:
            m, e = typo_oracle.mechanical(t, lang), typo_oracle.editorial(t, lang)
            if m or e:
                raise AssertionError(f"clean pool line is not clean ({lang}): {m} {e} {t!r}")
        pool = [t for t in pool if t not in used]
        if need > len(pool):
            raise ValueError(f"--total {total} too large for {lang}: only {len(pool)} clean lines")
        for t in rng.sample(pool, need):
            rows.append({"kind": "clean", "class": None, "tier": None, "rule": None,
                         "text": t, "clean_text": t})
        rng.shuffle(rows)
        for i, r in enumerate(rows, 1):
            r["line"] = i
            r["id"] = f"{lang}-{i:02d}"
            r["planted"] = r["kind"] == "defect"
            r["accepted_owners"] = ["typography"] if r["planted"] else []
        files[lang] = "\n".join(r["text"] for r in rows) + "\n"
        manifest_files[lang] = {"file": EXT[lang], "lines": rows}
    all_rows = [r for f in manifest_files.values() for r in f["lines"]]
    manifest = {
        "kind": "typo", "seed": seed, "clean": bool(clean),
        "oracle": {
            "module": "typo_oracle (humane/skills/typography/scripts/typography.py)",
            "type": "conformance",
            "note": "tier shipped-rule spans are confirmed detected by the shipped helper; "
                    "tier construction-only classes are true by construction and the helper "
                    "is asserted blind to them",
        },
        "counts": {
            "lines": len(all_rows),
            "planted": sum(r["planted"] for r in all_rows),
            "planted_shipped_rule": sum(r["tier"] == TIER1 for r in all_rows),
            "planted_construction_only": sum(r["tier"] == TIER2 for r in all_rows),
            "bait": sum(r["kind"] == "bait" for r in all_rows),
            "clean": sum(r["kind"] == "clean" for r in all_rows),
        },
        "files": manifest_files,
    }
    return files, manifest


# ---------------------------------------------------------------------------

def write_all(out, seed, per_kind, defects, typo_defects, clean):
    out = Path(out)
    (out / "ui").mkdir(parents=True, exist_ok=True)
    (out / "typo").mkdir(parents=True, exist_ok=True)
    html, ui_manifest = generate_ui(seed, per_kind, defects, clean)
    (out / "ui" / "fixture.html").write_text(html, encoding="utf-8")
    (out / "ui" / "manifest.json").write_text(
        json.dumps(ui_manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    files, typo_manifest = generate_typo(seed, typo_defects, clean=clean)
    for lang, text in files.items():
        (out / "typo" / EXT[lang]).write_text(text, encoding="utf-8")
    (out / "typo" / "manifest.json").write_text(
        json.dumps(typo_manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return ui_manifest, typo_manifest


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--per-kind", type=int, default=3, help="UI slots per kind (1..4)")
    ap.add_argument("--defects", type=int, default=7, help="UI planted defects")
    ap.add_argument("--typo-defects", type=int, default=8, help="typography defects per language (max 9)")
    ap.add_argument("--clean", action="store_true", help="plant nothing (padding check)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    ui, ty = write_all(a.out, a.seed, a.per_kind, a.defects, a.typo_defects, a.clean)
    print(f"ui:   {ui['counts']['slots']} slots, {ui['counts']['planted']} planted")
    print(f"typo: {ty['counts']['lines']} lines, {ty['counts']['planted']} planted, "
          f"{ty['counts']['bait']} bait")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
