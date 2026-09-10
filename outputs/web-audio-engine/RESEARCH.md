# Browser Audio Engine Research

Checked 10 September 2026. This memo records the evidence used for the isolated browser prototype. It keeps browser synthesis and effects separate from text-to-audio or music generation.

## Decision

Use [Tone.js 15.1.22](https://tonejs.github.io/docs/15.1.22/index.html) for the prototype. Tone.js is an MIT-licensed Web Audio framework whose documented surface includes instruments, effects, signal components, scheduling, and offline rendering. The source and license are in the [official repository](https://github.com/Tonejs/Tone.js). This matches the prototype's need to expose synthesis and effect controls in one browser library.

This is a prototype decision, not evidence that Tone.js can reproduce arbitrary text-described sounds or that a particular cue will sound acceptable. Those claims require rendered listening tests.

## Smaller browser synthesizers considered

- [jsfxr](https://github.com/chr15m/jsfxr) is a JavaScript port of the sfxr procedural sound-effect generator. Its official repository describes Web Audio playback and WAV export. It is suitable for compact parameterised game-like effects, but its documented scope is narrower than the combined synthesis, effects, scheduling, and offline-rendering surface needed here.
- [ZzFX](https://github.com/KilledByAPixel/ZzFX) is an MIT-licensed, very small JavaScript sound-effect system. Its repository documents procedural sound generation and a compact parameter array/API. It is a useful size benchmark and fallback for simple effects, but it does not present the same full effects/control library surface as Tone.js.

Both remain distinct from text-to-sound generation: they synthesise from parameters rather than interpret free-text prompts.

## Product sound principle

[Miele UX Sound](https://audity.de/en/projects/miele-ux-sound) and the [Red Dot project record](https://www.red-dot.org/de/project/miele-ux-sound-design-60770) describe a uniform cross-device sound language for a product family, with product-specific timbre used to support recognition, orientation and a scalable system. That principle informs this prototype's shared fifth-cell rhythm and restrained role cues while allowing FM, layer and dub studies to remain recognisable as studies. It is a sourced design principle, not a measured claim about this prototype. The interval, rhythm, register and timbre choices here are original proposals; no Miele or Audity audio is copied.

## Generative audio findings

The researched text-to-audio models are better treated as optional asset-authoring backends than as the browser runtime for short interface cues.

- [Stable Audio Open Small](https://huggingface.co/stabilityai/stable-audio-open-small) generates up to 11 seconds of stereo 44.1 kHz audio and is documented through `stable-audio-tools`. Its Hugging Face weights are gated, and no official Hugging Face inference provider is listed on the model card. The Stability AI Community License permits limited commercial use subject to its registration and revenue conditions. The official materials do not establish a browser/WebGPU runtime or reliable 50–800 ms direct generation.
- [Stable Audio Open 1.0](https://huggingface.co/stabilityai/stable-audio-open-1.0) generates up to 47 seconds at 44.1 kHz and is exposed through `stable-audio-tools` and Diffusers. It is substantially larger and the official examples use long diffusion runs; no official evidence establishes it as an interactive browser cue engine.
- [AudioLDM2](https://github.com/haoheliu/AudioLDM2) provides CLI and Diffusers interfaces, but its repository license is CC BY-NC-SA 4.0. The official repository notes roughly 20 GB RAM for MPS and shows 200-step generation examples.
- [TangoFlux](https://github.com/declare-lab/TangoFlux) documents 1–30 second output, Python and CLI use, and about three seconds to generate 30 seconds on an A40 GPU. Its [repository license](https://github.com/declare-lab/TangoFlux/blob/main/LICENSE.md) says non-commercial research/academic use and identifies additional dataset restrictions.
- Hosted TangoFlux on [Replicate](https://replicate.com/declare-lab/tangoflux) requires a Replicate API token and returns a hosted output file. Replicate's [data-retention documentation](https://replicate.com/docs/topics/predictions/data-retention/) says API prediction inputs, outputs, files, and logs are removed after one hour by default. Price and latency are usage- and deployment-dependent, and hosting does not remove the model's license restrictions.

None of these official sources verifies reliable direct generation at the requested 0.05–0.8 second cue length. Generating a longer result and cropping, fading, or crossfading it would be adapter behaviour that must be tested, rather than a model capability asserted here.

## Separate future music backend

[ACE-Step 1.5](https://github.com/ace-step/ACE-Step-1.5) is a separate music-generation project whose repository is MIT licensed; its weights are published on the [official Hugging Face page](https://huggingface.co/ACE-Step/Ace-Step1.5). Its documented minimum generation duration is 10 seconds, so it is outside the interaction-cue runtime and could only be considered later as a separate music backend.

[MusicGen / AudioCraft](https://github.com/facebookresearch/audiocraft) also belongs in that separate music category. The repository code is MIT licensed, while the official model weights are released under CC-BY-NC 4.0. The code license therefore does not make the pretrained models suitable for commercial use.

## Interface and scope notes

The original research request proposed a provider shape like `generate(text, duration, loop, output_format) -> bytes` for 0.05–0.8 second cues. The shared provider contract currently described elsewhere uses a 0.5–30 second duration guard, does not validate `output_format`, and allows a receipt request to overwrite an earlier request. These are observed contract differences, not requirements validated by the browser-library research. They should remain explicit until the product scope decides whether the provider represents real-time browser synthesis, offline generative authoring, or both.

For the current isolated prototype, Tone.js can render browser audio without credentials or sending prompts/audio to a remote provider. This supports local privacy and avoids per-generation API cost. It does not remove the need to verify browser support, rendering behaviour, output encoding, perceptual quality, and exact cue timing in the implemented prototype.
