import { encode } from '../vendor/wav-encoder.js';

const Tone = globalThis.Tone;
export const ENGINE = 'humane-tone/1';
export const SAMPLE_RATE = 44100;
export const LIMITS = {
  frequency: [120, 1800], pitchEnd: [-12, 12], duration: [.025, .4],
  attack: [.002, .03], release: [.02, .4], filterFrequency: [400, 10000],
  filterQ: [.1, 6], highpass: [20, 800], delayTime: [.04, .6],
  delayFeedback: [0, .7], delayWet: [0, .5], reverbRoom: [.05, .7],
  reverbWet: [0, .4], level: [-36, -12],
};
export const DEFAULT = {
  waveform: 'sine', frequency: 660, pitchEnd: -1, duration: .045,
  attack: .004, release: .065, filterFrequency: 3400, filterQ: .7,
  highpass: 120, delayMode: 'echo', delayTime: .085, delayFeedback: .12,
  delayWet: .06, reverbRoom: .12, reverbWet: .025, level: -24,
};
const preset = (id, name, description, changes, events = [{ time: 0, semitones: 0, velocity: .7 }]) =>
  ({ id, name, description, config: { ...DEFAULT, ...changes }, events });
export const PRESETS = [
  preset('hover', 'Hover', 'A small, rounded bleep for a newly focused surface.', {}),
  preset('focus', 'Focus', 'A slightly higher tone for keyboard focus or selection.', { frequency: 740, pitchEnd: 0, duration: .055, release: .08, delayWet: .035 }),
  preset('press', 'Press', 'A lower, tactile acknowledgement of a committed action.', { waveform: 'triangle', frequency: 330, pitchEnd: -4, duration: .03, release: .055, filterFrequency: 1700, delayWet: .025, reverbWet: .015 }),
  preset('settle', 'Settle', 'A soft descending catch when a panel lands.', { frequency: 494, pitchEnd: -5, duration: .065, release: .095, delayTime: .075, delayWet: .07 }),
  preset('complete', 'Complete', 'Two restrained notes to confirm a completed action.', { frequency: 587, pitchEnd: 0, duration: .07, release: .12, delayWet: .07, reverbWet: .045 }, [{ time: 0, semitones: 0, velocity: .65 }, { time: .11, semitones: 5, velocity: .58 }]),
  preset('boundary', 'Boundary', 'A muted low pulse when an interaction reaches its limit.', { frequency: 220, pitchEnd: -2, duration: .08, release: .095, filterFrequency: 1200, highpass: 70, delayWet: 0, reverbWet: .015 }),
  preset('dub-study', 'Dub study', 'A longer, filtered stereo echo. An audition study, not a hover default.', { waveform: 'triangle', frequency: 440, pitchEnd: -3, duration: .07, release: .1, filterFrequency: 2300, delayMode: 'dub', delayTime: .235, delayFeedback: .52, delayWet: .32, reverbRoom: .3, reverbWet: .12, level: -25 }),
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
  return config;
}

export function validateEvents(events) {
  if (!Array.isArray(events) || !events.length || events.length > 8) throw new Error('Use 1–8 notes.');
  return events.map(event => {
    const { time, semitones, velocity } = event;
    if (![time, semitones, velocity].every(Number.isFinite) || time < 0 || time > 1 ||
        semitones < -12 || semitones > 12 || velocity < 0 || velocity > 1) throw new Error('Invalid note timing, pitch or strength.');
    return { time, semitones, velocity };
  });
}

// Explicit context on every node avoids Tone.Offline's temporary global context.
// JCReverb uses Tone's deterministic Schroeder network, not a fresh random IR.
export async function renderSound(input, inputEvents = PRESETS[0].events) {
  const config = validateConfig(input);
  const events = validateEvents(inputEvents);
  const start = .01;
  const bodyEnd = start + Math.max(...events.map(event => event.time)) + config.duration + config.release * 2;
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
    for (const event of events) {
      const synth = own(new Tone.Synth({ context, oscillator: { type: config.waveform, phase: 0 },
        envelope: { attack: config.attack, decay: .015, sustain: .35, release: config.release } })).connect(lowpass);
      const t = start + event.time;
      const frequency = config.frequency * 2 ** (event.semitones / 12);
      synth.triggerAttackRelease(frequency, config.duration, t, event.velocity);
      synth.frequency.exponentialRampToValueAtTime(frequency * 2 ** (config.pitchEnd / 12), t + config.duration);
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
      peak: peak * attenuation, attenuation, frames };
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
    peak: rendered.peak, attenuation: rendered.attenuation,
    sha256: Array.from(new Uint8Array(digest), n => n.toString(16).padStart(2, '0')).join(''),
    determinism: 'Fixed configuration; verified within the tested browser. Other browser engines may differ.',
  };
}

export class Auditioner {
  constructor() { this.context = null; this.source = null; this.enabled = false; }
  async enable() {
    if (!this.context) this.context = new (globalThis.AudioContext || globalThis.webkitAudioContext)();
    await this.context.resume();
    this.enabled = this.context.state === 'running';
    if (!this.enabled) throw new Error('Audio is blocked. Enable it with a click or key press.');
  }
  play(rendered) {
    if (!this.enabled || this.context?.state !== 'running') return false;
    this.stop();
    const buffer = this.context.createBuffer(rendered.channelData.length, rendered.frames, rendered.sampleRate);
    rendered.channelData.forEach((channel, i) => buffer.copyToChannel(channel, i));
    const source = this.context.createBufferSource();
    source.buffer = buffer;
    source.connect(this.context.destination);
    source.onended = () => { source.disconnect(); if (this.source === source) this.source = null; };
    source.start();
    this.source = source;
    return true;
  }
  stop() { if (this.source) { this.source.stop(); this.source.disconnect(); this.source = null; } }
  async mute() { this.stop(); this.enabled = false; if (this.context) await this.context.suspend(); }
}
