import { PRESETS, ENGINE, validateConfig, validateEvents, renderSound, toWav, receiptFor, Auditioner } from './engine.js';
import { zipSync, strToU8 } from '../vendor/fflate.js';

const $ = id => document.getElementById(id);
const controls = [...document.querySelectorAll('[data-param]')];
const audition = new Auditioner();
const clone = value => structuredClone(value);
let selected = PRESETS[0], config = clone(selected.config), events = clone(selected.events);
let rendered = null, generation = 0, pending = null, timer, lastHover = 0, spaceRequest = 0;
const status = text => { $('status').textContent = text; };
const name = () => $('preset-name').value.trim() || 'Untitled sound';
const slug = value => value.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 70) || 'sound';
function values() {
  for (const control of controls) {
    const key = control.dataset.param;
    control.value = config[key];
    const out = document.querySelector(`[data-value="${key}"]`);
    if (!out) continue;
    const v = config[key];
    out.textContent = ['frequency', 'filterFrequency', 'highpass'].includes(key) ? `${v.toLocaleString()} Hz`
      : ['duration', 'attack', 'release', 'delayTime'].includes(key) ? `${Math.round(v * 1000)} ms`
      : ['delayFeedback', 'delayWet', 'reverbRoom', 'reverbWet'].includes(key) ? `${Number((v * 100).toFixed(1))}%`
      : key === 'level' ? `${v} dB` : key === 'pitchEnd' ? `${v > 0 ? '+' : ''}${v} st` : String(v);
    control.setAttribute('aria-valuetext', out.textContent);
  }
}
function draw() {
  const canvas = $('waveform'), rect = canvas.getBoundingClientRect();
  const ratio = devicePixelRatio || 1;
  canvas.width = Math.round(rect.width * ratio); canvas.height = Math.round(rect.height * ratio);
  const ctx = canvas.getContext('2d'); ctx.scale(ratio, ratio);
  const w = rect.width, h = rect.height;
  ctx.clearRect(0, 0, w, h); ctx.strokeStyle = '#d4e0df'; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.moveTo(0, h / 2); ctx.lineTo(w, h / 2); ctx.stroke();
  if (!rendered) return;
  const data = rendered.channelData[0], step = Math.max(1, Math.floor(data.length / w));
  ctx.strokeStyle = '#8fd9ce'; ctx.beginPath();
  for (let x = 0; x < w; x++) {
    let min = 0, max = 0;
    for (let i = Math.floor(x * data.length / w); i < Math.min(data.length, Math.floor(x * data.length / w) + step); i++) {
      min = Math.min(min, data[i]); max = Math.max(max, data[i]);
    }
    // Visually normalised only; actual peak is displayed and audio is not boosted.
    const scale = h * .37 / Math.max(rendered.peak, .0001);
    ctx.moveTo(x, h / 2 + min * scale); ctx.lineTo(x, h / 2 + max * scale);
  }
  ctx.stroke();
  $('duration-label').textContent = `${rendered.duration.toFixed(2)} s · including tail`;
  $('peak-label').textContent = `Peak ${ (20 * Math.log10(rendered.peak || .00001)).toFixed(1)} dBFS`;
}
function updatePlayback() {
  $('play').disabled = !audition.enabled || !rendered;
  $('hover-preview').disabled = !audition.enabled || !rendered;
  $('enable-audio').textContent = audition.enabled ? 'Mute audio' : 'Enable audio';
  $('enable-audio').setAttribute('aria-pressed', String(audition.enabled));
}
async function renderCurrent() {
  clearTimeout(timer);
  const ticket = ++generation;
  rendered = null; updatePlayback(); status('Rendering preview…');
  const job = renderSound(clone(config), clone(events)); pending = job;
  try {
    const result = await job;
    if (ticket !== generation) return;
    rendered = result; draw(); updatePlayback();
    status(audition.enabled ? 'Ready. Play or try the preview surface.' : 'Ready. Audio is off.');
  } catch (error) {
    if (ticket === generation) status(`Could not render: ${error.message}`);
  } finally { if (pending === job) pending = null; }
}
function choose(preset) {
  audition.stop(); selected = preset; config = clone(preset.config); events = clone(preset.events);
  $('preset-name').value = preset.name; $('preset-description').value = preset.description;
  for (const button of document.querySelectorAll('[data-preset]')) {
    const active = button.dataset.preset === preset.id;
    button.classList.toggle('is-selected', active); button.setAttribute('aria-pressed', String(active));
  }
  values(); return renderCurrent();
}
$('presets').replaceChildren(...PRESETS.map(preset => {
  const button = document.createElement('button'); button.type = 'button'; button.className = 'preset';
  button.dataset.preset = preset.id; button.setAttribute('aria-pressed', 'false');
  const title = document.createElement('span'); title.textContent = preset.name;
  const detail = document.createElement('small'); detail.textContent = preset.id === 'dub-study' ? 'Longer echo experiment' : 'Quiet interface cue';
  button.append(title, detail); button.onclick = () => choose(preset); return button;
}));
document.querySelector('.count').textContent = String(PRESETS.length);
for (const control of controls) control.addEventListener('input', () => {
  config[control.dataset.param] = control.tagName === 'SELECT' ? control.value : Number(control.value);
  ++generation; rendered = null; updatePlayback(); values(); status('Sound changed. Updating preview…');
  clearTimeout(timer); timer = setTimeout(renderCurrent, 160);
});
$('enable-audio').onclick = async () => {
  ++spaceRequest;
  try { if (audition.enabled) await audition.mute(); else await audition.enable(); updatePlayback();
    status(audition.enabled ? 'Audio enabled. Choose Play to listen.' : 'Audio is off.');
  } catch (error) { status(error.message); }
};
$('play').onclick = () => { if (rendered && audition.play(rendered)) status(`Playing ${name()}.`); };
$('stop').onclick = () => { ++spaceRequest; audition.stop(); status(audition.enabled ? 'Stopped.' : 'Audio is off.'); };
function hover() {
  if (performance.now() - lastHover < 350 || !rendered || !audition.enabled) return;
  lastHover = performance.now(); audition.play(rendered); status(`Previewing ${name()}.`);
}
$('hover-preview').addEventListener('pointerenter', event => { if (event.pointerType === 'mouse') hover(); });
$('hover-preview').addEventListener('focus', hover);
$('hover-preview').addEventListener('click', hover);
$('reset').onclick = () => choose(selected);
document.addEventListener('visibilitychange', () => { if (document.hidden) audition.stop(); });
// Space is an explicit audition gesture everywhere, including text fields.
// Capture both edges to suppress scrolling and native button/select activation.
const isSpace = event => event.code === 'Space' || event.key === ' ';
document.addEventListener('keydown', async event => {
  if (event.key === 'Escape') { ++spaceRequest; audition.stop(); status('Stopped.'); return; }
  if (!isSpace(event)) return;
  event.preventDefault(); event.stopImmediatePropagation();
  if (event.repeat) return;
  const ticket = ++spaceRequest;
  audition.stop();
  try {
    await audition.enable(); updatePlayback();
    const sound = await current();
    if (ticket === spaceRequest && audition.play(sound)) status(`Playing ${name()}.`);
  } catch (error) { if (ticket === spaceRequest) status(`Could not play: ${error.message}`); }
}, true);
document.addEventListener('keyup', event => {
  if (isSpace(event)) { event.preventDefault(); event.stopImmediatePropagation(); }
}, true);
new ResizeObserver(draw).observe($('waveform'));
function download(bytes, filename, type) {
  const url = URL.createObjectURL(new Blob([bytes], { type }));
  const link = document.createElement('a'); link.href = url; link.download = filename;
  document.body.append(link); link.click(); link.remove(); setTimeout(() => URL.revokeObjectURL(url), 2000);
}
async function current() {
  if (!rendered) await renderCurrent();
  if (!rendered) throw new Error('Render a sound before exporting.');
  return rendered;
}
$('export-wav').onclick = async () => {
  try { const sound = await current(); download(toWav(sound), `${slug(name())}.wav`, 'audio/wav'); status('WAV exported with the current settings.'); }
  catch (error) { status(`Export failed: ${error.message}`); }
};
$('export-preset').onclick = async () => {
  try { const sound = await current(); const receipt = await receiptFor(sound, name());
    download(JSON.stringify({ ...receipt, description: $('preset-description').value }, null, 2), `${slug(name())}.json`, 'application/json'); status('Preset and render receipt exported.');
  } catch (error) { status(`Export failed: ${error.message}`); }
};
$('import-preset').onchange = async event => {
  const file = event.target.files[0]; if (!file) return;
  try {
    if (file.size > 100000) throw new Error('Preset files must be smaller than 100 KB.');
    const data = JSON.parse(await file.text());
    if (data.schema !== ENGINE) throw new Error('This preset uses an unsupported format.');
    const imported = { id: 'imported', name: String(data.name || 'Imported sound').slice(0, 100),
      description: String(data.description || 'Imported preset').slice(0, 200), config: validateConfig(data.config), events: validateEvents(data.events) };
    await choose(imported);
  } catch (error) { status(`Import failed: ${error.message}`); }
  event.target.value = '';
};
$('export-pack').textContent = 'Export preset family';
$('export-pack').onclick = async () => {
  $('export-pack').disabled = true;
  try {
    const files = {};
    for (const preset of PRESETS) {
      status(`Rendering family: ${preset.name}…`);
      const sound = await renderSound(preset.config, preset.events);
      files[`${preset.id}.wav`] = new Uint8Array(toWav(sound));
      files[`${preset.id}.json`] = strToU8(JSON.stringify({ ...await receiptFor(sound, preset.name), description: preset.description }, null, 2));
    }
    files['README.txt'] = strToU8('Humane sound family. Six interface cues and a longer dub study. Factory presets; edited sounds export separately. WAV PCM16 stereo 44.1 kHz. Made locally with Tone.js 15.1.22. Enable sound explicitly, rate-limit repeated interactions, preserve mute and visual equivalents. No account or model required.');
    download(zipSync(files), 'humane-sound-family.zip', 'application/zip'); status('Preset family exported. Current edits are unchanged.');
  } catch (error) { status(`Family export failed: ${error.message}`); }
  finally { $('export-pack').disabled = false; }
};
globalThis.studio = { get rendered() { return rendered; }, get config() { return clone(config); },
  get audioEnabled() { return audition.enabled; }, get isPlaying() { return !!audition.source; }, choose, renderCurrent };
await choose(PRESETS[0]);
