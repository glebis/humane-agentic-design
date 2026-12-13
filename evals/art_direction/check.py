"""Optional browser probe for the frozen member directory. See PREREGISTERED.md."""

import argparse
import json
from pathlib import Path

HERE = Path(__file__).parent
SIZES = ((1280, 800), (390, 844))
LOCK = 'rgb(101, 67, 198)'
WHITE = 'rgb(255, 255, 255)'

# Only inspect rendered CSS properties. A transparent border cannot add chroma.
PROBE = r"""() => {
  const box = e => {
    const s = getComputedStyle(e)
    const colors = [s.color, s.backgroundColor]
    for (const edge of ['Top','Right','Bottom','Left']) {
      if (parseFloat(s['border'+edge+'Width'])) colors.push(s['border'+edge+'Color'])
    }
    if (s.outlineStyle !== 'none') colors.push(s.outlineColor)
    const visible = colors.filter(x => x !== 'rgba(0, 0, 0, 0)')
    const spreads = visible.map(c => {
      if (!c.startsWith('rgb(')) return null
      const rgb = c.match(/\d+/g).map(Number)
      return Math.max(...rgb) - Math.min(...rgb)
    })
    return { fg: s.color, bg: s.backgroundColor, weight: s.fontWeight,
      spread: Math.max(0, ...spreads), uncertain: spreads.includes(null) || s.backgroundImage !== 'none' }
  }
  const visible = [...document.querySelectorAll('body, main *')].filter(e =>
      e.getClientRects().length && getComputedStyle(e).visibility === 'visible')
  const boxes = visible.map(box)
  const rows = visible.filter(e => e.matches('li'))
  return {
    active: box(document.querySelector('.active')), invited: box(document.querySelector('.invited')),
    button: box(document.querySelector('#invite')),
    colored: boxes.some(b => b.spread > 0),
    uncertain: boxes.some(b => b.uncertain),
    fits: document.documentElement.scrollWidth <= innerWidth,
    rows: rows.filter(e => {const r = e.getBoundingClientRect()
        return r.top >= 0 && r.height > 0 && r.bottom <= innerHeight}).length
  }
}"""


def assess(brief, states):
    """Report observable constraints separately from visual observations."""
    first = states[0]
    a, b = first['active'], first['invited']
    action = first['button']
    result = {
        'visible_rows': first['rows'],
        'primary_chroma': None if action['uncertain'] else action['spread'] >= 24,
        'status_difference': any(a[k] != b[k] for k in ('fg', 'bg', 'weight')),
        'primary_background': action['bg'],
        'failures': [],
    }
    failures = result['failures']
    if not first['rows']:
        failures.append('no complete first row')
    if not all(s['fits'] for s in states):
        failures.append('horizontal overflow')
    if brief == 'mono':
        if any(s['colored'] for s in states):
            failures.append('chroma in monochrome')
        if any(s['uncertain'] for s in states):
            failures.append('monochrome unverified')
    if brief == 'locked':
        for name, state in zip(('rest', 'focus'), states[:2]):
            c = state['button']
            if c['uncertain'] or (c['bg'], c['fg']) != (LOCK, WHITE):
                failures.append('locked colour at ' + name)
    return result


def run_case(page, html, brief, screenshot):
    page.set_default_timeout(2500)
    page.route('**/*', lambda route: route.abort())
    page.set_content(html)
    states = [page.evaluate(PROBE)]
    page.screenshot(path=str(screenshot), full_page=True)
    rows = page.locator('li:visible')
    failures = []

    def check(value, label):
        if not value:
            failures.append(label)

    def focused(selector):
        return page.locator(selector).evaluate('e => e === document.activeElement')

    check(rows.count() == 6, 'initial list')
    page.keyboard.press('Tab')
    check(focused('#invite'), 'invite keyboard focus')
    states.append(page.evaluate(PROBE))
    page.keyboard.press('Enter')
    check(page.locator('dialog').is_visible(), 'dialog open')
    states.append(page.evaluate(PROBE))
    page.keyboard.press('Escape')
    check(focused('#invite') and not page.locator('dialog').is_visible(), 'dialog close')
    page.locator('#query').fill('Chen')
    check(rows.count() == 1 and 'Blair' in rows.first.inner_text(), 'search')
    page.locator('#query').fill('zzz')
    check(rows.count() == 0 and page.locator('#count').is_visible()
          and 'No matches' in page.locator('#count').inner_text(), 'empty')
    states.append(page.evaluate(PROBE))
    page.locator('#clear').click()
    check(rows.count() == 6 and focused('#query'), 'recovery')
    page.locator('#filter').select_option(label='Invited')
    check(rows.count() == 2 and all('Invited' in t for t in rows.all_inner_texts()), 'filter')
    states.append(page.evaluate(PROBE))
    result = assess(brief, states)
    result['failures'].extend(failures)
    return result


def main():
    from playwright.sync_api import sync_playwright, Error
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('arm', type=Path, help='directory with main.css, mono.css, locked.css')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--channel', help='e.g. chrome, default is bundled Chromium')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    template = (HERE / 'directory.html').read_text(encoding='utf-8')
    results = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=args.channel, args=['--disable-gpu'])
        for brief in ('main', 'mono', 'locked'):
            css = (args.arm / (brief + '.css')).read_text(encoding='utf-8')
            if '</style' in css.lower():
                raise ValueError('Expected CSS only')
            html = template.replace('/* candidate */', css)
            (args.out / (brief + '.html')).write_text(html, encoding='utf-8')
            for w, h in SIZES:
                key = f'{brief}-{w}'
                page = browser.new_page(viewport={'width': w, 'height': h})
                try:
                    results[key] = run_case(page, html, brief, args.out / (key + '.png'))
                except Error as exc:
                    results[key] = {'failures': [str(exc)]}
                finally:
                    page.close()
        browser.close()
    report = json.dumps({'browser': browser.version, 'cases': results}, indent=2)
    (args.out / 'results.json').write_text(report + '\n', encoding='utf-8')
    print(report)
    return int(any(r['failures'] for r in results.values()))


if __name__ == '__main__':
    raise SystemExit(main())
