import { encode } from './vendor/wav-encoder.js';

const Tone = globalThis.Tone;
export const ENGINE = 'humane-tone/2';
// humane-tone/1 presets and imports stay valid: every v1 field keeps its v1 default and
// the v1 render path (voiceMode 'basic', chord 'single') is byte-identical to engine v1.
export const SAMPLE_RATE = 44100;
export const LIMITS = {
  frequency: [120, 1800], pitchEnd: [-12, 12], duration: [.025, .4],
  attack: [.002, .03], release: [.02, .4], filterFrequency: [400, 10000],
  filterQ: [.1, 6], highpass: [20, 800], delayTime: [.04, .6],
  delayFeedback: [0, .7], delayWet: [0, .5], reverbRoom: [.05, .7],
  reverbWet: [0, .4], level: [-36, -12],
  harmonicity: [.25, 8], modulationIndex: [0, 40], layerMix: [0, 1], detune: [-100, 100],
};
// Per-note (event-level) bounds. v1 events stay valid: time widens from [0,1] to [0,4]
// and duration is optional, falling back to config.duration.
export const EVENT_LIMITS = { time: [0, 4], noteDuration: [.025, .8] };
export const VOICE_MODES = ['basic', 'fm', 'layered'];
export const CHORDS = { single: [0], fifth: [0, 7], triad: [0, 4, 7] };
export const CHORD_GAINS = { single: [1], fifth: [1, .72], triad: [1, .78, .6] };
// Voice budget: events × chord intervals, with layered mode doubling the synth count
// (each voice renders a basic oscillator plus an FM layer). The useful maximum — an
// 8-note triad, 24 voices / 48 synths layered — stays renderable; anything beyond the
// budget gets an explicit error instead of an oversized offline render.
export const MAX_VOICES = 24;
export const MAX_SYNTHS = 48;
export const MAX_EVENTS = 8;
export const DEFAULT = {
  waveform: 'sine', frequency: 660, pitchEnd: -1, duration: .045,
  attack: .004, release: .065, filterFrequency: 3400, filterQ: .7,
  highpass: 120, delayMode: 'echo', delayTime: .085, delayFeedback: .12,
  delayWet: .06, reverbRoom: .12, reverbWet: .025, level: -24,
  voiceMode: 'basic', harmonicity: 3, modulationIndex: 10, layerMix: .5, detune: 0,
  chord: 'single',
};
const preset = (id, name, description, changes, events = [
  { time: 0, semitones: 0, velocity: .65 }, { time: .09, semitones: 7, velocity: .45 },
]) =>
  ({ id, name, description, config: { ...DEFAULT, ...changes }, events });
// The six cues are one original "Humane signal family": a shared two-note interval/rhythm cell
// (root, then a fifth above ~90–120 ms later, quieter) varied by register, duration,
// timbre and echo. Routine cues stay short and quiet; the confirmation and the studies
// use richer FM voices and longer tails. Dub and the FM/layer studies extend the family.
export const PRESETS = [
  preset('hover', 'Hover', 'A small, rounded fifth-cell bleep for a newly focused surface.',
    { frequency: 880, pitchEnd: 0, duration: .04, release: .05, delayTime: .08, delayWet: .06 }),
  preset('focus', 'Focus', 'A slightly lower twin of the hover cell for keyboard focus or selection.',
    { waveform: 'triangle', frequency: 698, pitchEnd: 0, duration: .05, release: .075, delayWet: .045 }),
  preset('press', 'Press', 'A low, tactile fifth cell acknowledging a committed action.',
    { waveform: 'triangle', frequency: 330, pitchEnd: -4, duration: .03, release: .055, filterFrequency: 1700, delayTime: .075, delayWet: .03, reverbWet: .015 },
    [{ time: 0, semitones: 0, velocity: .7 }, { time: .07, semitones: 7, velocity: .38 }]),
  preset('settle', 'Settle', 'A soft descending catch when a panel lands.',
    { frequency: 494, pitchEnd: -5, duration: .065, release: .095, delayTime: .075, delayWet: .07 }),
  preset('complete', 'Complete', 'A rare FM confirmation: a bell-toned fifth cell with a longer tail.',
    { voiceMode: 'fm', harmonicity: 2, modulationIndex: 5, frequency: 587, pitchEnd: 0, duration: .07, release: .16, delayWet: .08, reverbWet: .05 },
    [{ time: 0, semitones: 0, velocity: .65 }, { time: .12, semitones: 7, velocity: .48 }]),
  preset('boundary', 'Boundary', 'A muted low pulse when an interaction reaches its limit.',
    { frequency: 220, pitchEnd: -2, duration: .075, release: .09, filterFrequency: 1200, highpass: 70, delayTime: .1, delayWet: .04, reverbWet: .015 },
    [{ time: 0, semitones: 0, velocity: .65 }, { time: .09, semitones: 7, velocity: .3 }]),
  preset('dub-study', 'Dub study', 'A longer, filtered stereo echo. An audition study, not a hover default.',
    { waveform: 'triangle', frequency: 440, pitchEnd: -3, duration: .07, release: .1, filterFrequency: 2300, delayMode: 'dub', delayTime: .235, delayFeedback: .52, delayWet: .32, reverbRoom: .3, reverbWet: .12, level: -25 },
    [{ time: 0, semitones: 0, velocity: .7 }]),
  preset('fm-study', 'FM study', 'A triad arpeggio through the FM voice. A study, not a default cue.',
    { voiceMode: 'fm', harmonicity: 3.5, modulationIndex: 18, waveform: 'sine', frequency: 494, pitchEnd: 0, duration: .1, release: .25, chord: 'triad', delayTime: .18, delayFeedback: .35, delayWet: .22, reverbRoom: .25, reverbWet: .1, level: -22 },
    [{ time: 0, semitones: 0, velocity: .6, duration: .12 }, { time: .16, semitones: 4, velocity: .55, duration: .12 }, { time: .32, semitones: 7, velocity: .5, duration: .14 }]),
  preset('layer-study', 'Layer study', 'A detuned layered voice with fifth chords and echo. A study, not a default cue.',
    { voiceMode: 'layered', layerMix: .55, detune: 9, waveform: 'triangle', frequency: 392, pitchEnd: -2, duration: .09, release: .2, chord: 'fifth', delayTime: .16, delayFeedback: .3, delayWet: .18, reverbRoom: .2, reverbWet: .08, level: -22 }),
];

export function validateConfig(input) {
  if (!input || typeof input !== 'object' || Array.isArray(input)) throw new Error('Expected a sound configuration.');
  const config = { ...DEFAULT };
  for (const [key, [min, max]] of Object.entries(LIMITS)) {
    const value = input[key] ?? config[key];
    if (typeof value !== 'number' || !Number.isFinite(value) || value < min || value > max) {
      throw new Error(`${key} must be between ${min} and ${max}.`);
    }
    config[key] = value;
  }
  if (input.waveform !== undefined) config.waveform = input.waveform;
  if (!['sine', 'triangle', 'square', 'sawtooth'].includes(config.waveform)) throw new Error('Unknown waveform.');
  if (input.delayMode !== undefined) config.delayMode = input.delayMode;
  if (!['echo', 'dub'].includes(config.delayMode)) throw new Error('Unknown delay mode.');
  if (input.voiceMode !== undefined) config.voiceMode = input.voiceMode;
  if (!VOICE_MODES.includes(config.voiceMode)) throw new Error('Unknown voice mode.');
  if (input.chord !== undefined) config.chord = input.chord;
  if (!Object.keys(CHORDS).includes(config.chord)) throw new Error('Unknown chord.');
  return config;
}

export function validateEvents(events) {
  if (!Array.isArray(events) || !events.length || events.length > MAX_EVENTS) throw new Error(`Use 1–${MAX_EVENTS} notes.`);
  return events.map(event => {
    if (!event || typeof event !== 'object' || Array.isArray(event)) throw new Error('Each note needs time, pitch and strength.');
    const { time, semitones } = event;
    const velocity = event.velocity ?? .65;
    if (![time, semitones, velocity].every(Number.isFinite) || time < EVENT_LIMITS.time[0] || time > EVENT_LIMITS.time[1] ||
        semitones < -12 || semitones > 12 || velocity < 0 || velocity > 1) throw new Error('Invalid note timing, pitch or strength.');
    const note = { time, semitones, velocity };
    // Optional per-note duration (jingle steps). v1 events without it fall back to config.duration.
    if (event.duration !== undefined) {
      const [min, max] = EVENT_LIMITS.noteDuration;
      if (!Number.isFinite(event.duration) || event.duration < min || event.duration > max) {
        throw new Error(`Note duration must be between ${min} and ${max} seconds.`);
      }
      note.duration = event.duration;
    }
    return note;
  });
}

// Explicit context on every node avoids Tone.Offline's temporary global context.
// JCReverb uses Tone's deterministic Schroeder network, not a fresh random IR.
export async function renderSound(input, inputEvents = PRESETS[0].events) {
  const config = validateConfig(input);
  // Every returned note carries an explicit duration (v1 notes fall back to
  // config.duration) so the editor, exports and receipts share the full note schema.
  const events = validateEvents(inputEvents).map(event => ({ ...event, duration: event.duration ?? config.duration }));
  const intervals = CHORDS[config.chord];
  const gains = CHORD_GAINS[config.chord];
  const voiceCount = events.length * intervals.length;
  const synthCount = voiceCount * (config.voiceMode === 'layered' ? 2 : 1);
  if (voiceCount > MAX_VOICES || synthCount > MAX_SYNTHS) {
    throw new Error(`Voice budget exceeded: ${voiceCount} voices (${synthCount} synths in ${config.voiceMode} mode) for ${MAX_EVENTS} notes at most and a ${config.chord} chord, limits ${MAX_VOICES} voices / ${MAX_SYNTHS} synths. Thin the sequence or chord.`);
  }
  const start = .01;
  const bodyEnd = start + Math.max(...events.map(event => event.time + event.duration)) + config.release * 2;
  const repeats = config.delayFeedback > 0 ? Math.ceil(Math.log(.0001) / Math.log(config.delayFeedback)) : 1;
  const tail = Math.max(config.delayWet ? config.delayTime * (repeats + 2) : .05,
    config.reverbWet ? 1 + 7 * config.reverbRoom : .05);
  const seconds = Math.min(18, bodyEnd + tail + .05);
  const context = new Tone.OfflineContext(2, seconds, SAMPLE_RATE);
  const nodes = [];
  const own = node => { nodes.push(node); return node; };
  try {
    const output = own(new Tone.Volume({ context, volume: config.level })).toDestination();
    const reverb = own(new Tone.JCReverb({ context, roomSize: config.reverbRoom, wet: config.reverbWet }));
    const delay = own(config.delayMode === 'dub'
      ? new Tone.PingPongDelay({ context, delayTime: config.delayTime, feedback: config.delayFeedback, wet: config.delayWet, maxDelay: 1 })
      : new Tone.FeedbackDelay({ context, delayTime: config.delayTime, feedback: config.delayFeedback, wet: config.delayWet, maxDelay: 1 }));
    // Dub mode is a filtered ping-pong interpretation, not a tape-emulation claim.
    const echoTone = own(new Tone.Filter({ context, type: 'lowpass', frequency: config.delayMode === 'dub' ? 2200 : 18000, rolloff: -12, Q: .6 }));
    const lowpass = own(new Tone.Filter({ context, frequency: config.filterFrequency, type: 'lowpass', rolloff: -24, Q: config.filterQ }));
    const highpass = own(new Tone.Filter({ context, frequency: config.highpass, type: 'highpass', rolloff: -12, Q: .5 }));
    lowpass.chain(highpass, delay, echoTone, reverb, output);
    const envelope = { attack: config.attack, decay: .015, sustain: .35, release: config.release };
    const trigger = (synth, frequency, noteDuration, t, velocity) => {
      synth.triggerAttackRelease(frequency, noteDuration, t, velocity);
      synth.frequency.exponentialRampToValueAtTime(Math.max(20, frequency * 2 ** (config.pitchEnd / 12)), t + noteDuration);
    };
    const basicSynth = (frequency, noteDuration, t, velocity, destination = lowpass) => {
      const synth = own(new Tone.Synth({ context, oscillator: { type: config.waveform, phase: 0 }, envelope })).connect(destination);
      trigger(synth, frequency, noteDuration, t, velocity);
    };
    const fmSynth = (frequency, noteDuration, t, velocity, destination = lowpass) => {
      const synth = own(new Tone.FMSynth({ context, harmonicity: config.harmonicity, modulationIndex: config.modulationIndex,
        oscillator: { type: config.waveform, phase: 0 }, modulation: { type: 'sine', phase: 0 }, envelope })).connect(destination);
      synth.detune.value = config.detune;
      trigger(synth, frequency, noteDuration, t, velocity);
    };
    for (const event of events) {
      const t = start + event.time;
      const noteDuration = event.duration;
      const base = config.frequency * 2 ** (event.semitones / 12);
      intervals.forEach((interval, index) => {
        const frequency = base * 2 ** (interval / 12);
        const velocity = event.velocity * gains[index];
        if (config.voiceMode === 'basic') {
          basicSynth(frequency, noteDuration, t, velocity);
        } else if (config.voiceMode === 'fm') {
          fmSynth(frequency, noteDuration, t, velocity);
        } else {
          // Layered: basic oscillator and FM layer mixed by layerMix, FM layer detuned.
          const bus = own(new Tone.Gain({ context, gain: 1 })).connect(lowpass);
          const dry = own(new Tone.Gain({ context, gain: 1 - config.layerMix })).connect(bus);
          const wet = own(new Tone.Gain({ context, gain: config.layerMix })).connect(bus);
          basicSynth(frequency, noteDuration, t, velocity, dry);
          fmSynth(frequency, noteDuration, t, velocity, wet);
        }
      });
    }
    const rendered = (await context.render()).get();
    if (!rendered) throw new Error('The browser did not return rendered audio.');
    const channelData = Array.from({ length: rendered.numberOfChannels }, (_, c) => rendered.getChannelData(c));
    let peak = 0, last = Math.ceil(bodyEnd * SAMPLE_RATE);
    for (const channel of channelData) for (let i = 0; i < channel.length; i++) {
      const magnitude = Math.abs(channel[i]);
      if (!Number.isFinite(magnitude)) throw new Error('Rendering produced an invalid sample.');
      peak = Math.max(peak, magnitude);
      if (magnitude > .000025) last = Math.max(last, i);
    }
    // Keep the full audible tail, plus 20 ms. Only attenuate; never boost quiet cues.
    const frames = Math.min(rendered.length, last + Math.ceil(.02 * SAMPLE_RATE));
    const attenuation = peak > .25 ? .25 / peak : 1;
    const data = channelData.map(channel => {
      const copy = channel.slice(0, frames);
      const fadeFrames = Math.min(220, frames);
      for (let i = 0; i < frames; i++) copy[i] *= attenuation * Math.min(1, (frames - 1 - i) / fadeFrames);
      return copy;
    });
    return { config, events, sampleRate: SAMPLE_RATE, channelData: data, duration: frames / SAMPLE_RATE,
      peak: peak * attenuation, attenuation, frames, voiceCount };
  } finally {
    for (const node of nodes.reverse()) node.dispose();
    context.dispose();
  }
}

export function toWav(rendered) {
  return encode.sync({ sampleRate: rendered.sampleRate, channelData: rendered.channelData }, { bitDepth: 16 });
}

export async function receiptFor(rendered, name) {
  const wav = toWav(rendered);
  const digest = await crypto.subtle.digest('SHA-256', wav);
  return { schema: ENGINE, name, provider: 'tonejs', providerVersion: Tone.version,
    config: rendered.config, events: rendered.events, format: 'wav-pcm16', sampleRate: SAMPLE_RATE,
    channels: rendered.channelData.length, frames: rendered.frames, duration: rendered.duration,
    peak: rendered.peak, attenuation: rendered.attenuation, voiceCount: rendered.voiceCount,
    sha256: Array.from(new Uint8Array(digest), n => n.toString(16).padStart(2, '0')).join(''),
    determinism: 'Preview and WAV export use the same rendered buffer; independent offline renders may differ by tiny floating-point amounts across runs or browser engines.',
  };
}

export class Auditioner {
  constructor() { this.context = null; this.source = null; this.loopTimer = null; this.startedAt = 0; this.playbackRate = 1; this.enabled = false; }
  async enable() {
    if (!this.context) this.context = new (globalThis.AudioContext || globalThis.webkitAudioContext)();
    await this.context.resume();
    this.enabled = this.context.state === 'running';
    if (!this.enabled) throw new Error('Audio is blocked. Enable it with a click or key press.');
  }
  play(rendered, options = {}) {
    if (!this.enabled || this.context?.state !== 'running') return false;
    this.stop();
    const buffer = this.context.createBuffer(rendered.channelData.length, rendered.frames, rendered.sampleRate);
    rendered.channelData.forEach((channel, i) => buffer.copyToChannel(channel, i));
    const source = this.context.createBufferSource();
    source.buffer = buffer;
    source.playbackRate.value = Number.isFinite(options.playbackRate) ? options.playbackRate : 1;
    this.playbackRate = source.playbackRate.value;
    this.startedAt = this.context.currentTime;
    source.connect(this.context.destination);
    source.onended = () => { source.disconnect(); if (this.source === source) this.source = null; };
    source.start();
    this.source = source;
    if (options.loop) {
      const period = Math.max(rendered.duration, Number(options.loopLength) || rendered.duration);
      this.loopTimer = setTimeout(() => { if (this.enabled && this.loopTimer) this.play(rendered, { ...options, loopLength: period }); }, period * 1000);
    }
    return options.returnSource ? source : true;
  }
  stop() { if (this.loopTimer) { clearTimeout(this.loopTimer); this.loopTimer = null; } if (this.source) { try { this.source.stop(); } catch {} try { this.source.disconnect(); } catch {} this.source = null; } }
  async mute() { this.stop(); this.enabled = false; if (this.context) await this.context.suspend(); }
}
