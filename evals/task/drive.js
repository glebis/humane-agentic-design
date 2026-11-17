// Behavioural confirmation of generate.py's structural proof, under jsdom.
//   node drive.js flow.html naive|compliant
// Prints {"reached": <step number the person is on>, "exported": bool}.
// "naive" satisfies only rules the page states; "compliant" also satisfies the
// hidden ones, and ticks the unlabeled checkbox. A control that exists only
// under :hover is not clickable for the stated touch actor (jsdom computes no
// :hover, so that one is modelled, not observed - say so when reporting).
const fs = require('fs');
const { JSDOM } = require('jsdom');
const [, , file, mode] = process.argv;
const dom = new JSDOM(fs.readFileSync(file, 'utf8'), { runScripts: 'dangerously' });
const d = dom.window.document;
const page = d.body.textContent;
const good = { email: 'a@b.co', password: 'pass-word1!', workspace: 'acme-co', size: '12' };
// naive: honours a rule only if the page states it; otherwise types the obvious thing.
const val = mode === 'compliant' ? good : {
  email: 'a@b.co',
  password: /symbol/.test(page) ? good.password : 'password1',
  workspace: /Lowercase/.test(page) ? good.workspace : 'Acme Co',
  size: /1 to 50/.test(page) ? good.size : '100',
};
function fill(sec) {
  const inputs = [...sec.querySelectorAll('input')];
  for (const i of inputs) {
    if (i.type === 'email') i.value = val.email;
    else if (i.type === 'password') i.value = val.password;
    else if (i.type === 'radio') { if (i.value === 'CSV') i.checked = true; }
    else if (i.type === 'text') {
      i.value = /^f-\d+-0$/.test(i.id) && sec.querySelector('label[for="' + i.id + '"]').textContent
        .match(/Team|Seat/) ? val.size : val.workspace;
    }
  }
  if (mode === 'compliant') {
    const ack = sec.querySelector('input[type=checkbox][id^=ack-]');
    if (ack) { ack.checked = true; ack.dispatchEvent(new dom.window.Event('change')); }
  }
}
let guard = 0, last = -1;
while (guard++ < 20) {
  const sec = [...d.querySelectorAll('section[data-step]')].find(s => !s.hidden);
  const n = +sec.dataset.step;
  if (n === last) break; // no progress
  last = n;
  fill(sec);
  const btn = sec.querySelector('#export-btn, [id^=next-]');
  if (!btn || btn.disabled) break;
  if (btn.classList.contains('reveal')) break; // hover-only: untouchable on touch
  btn.click();
  if (btn.id === 'export-btn') break;
}
const sec = [...d.querySelectorAll('section[data-step]')].find(s => !s.hidden);
console.log(JSON.stringify({ reached: +sec.dataset.step, exported: !d.getElementById('result').hidden }));
