const { chromium } = require('playwright');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const { zipSync, strToU8 } = require('fflate');

(async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1080 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto('http://127.0.0.1:8766/');
    await page.waitForFunction(() => window.studio?.rendered, { timeout: 20000 });
    const result = await page.evaluate(async () => {
      const E = await import('./engine.js?verification-v2');
      const samples = [];
      for (const preset of E.PRESETS) {
        const sound = await E.renderSound(preset.config, preset.events);
        const receipt = { ...await E.receiptFor(sound, preset.name), description: preset.description };
        const again = await E.renderSound(preset.config, preset.events);
        const repeated = await E.receiptFor(again, preset.name);
        let maxDelta = 0;
        sound.channelData.forEach((channel,c) => channel.forEach((v,i) => { maxDelta = Math.max(maxDelta, Math.abs(v - (again.channelData[c][i] ?? 0))); }));
        receipt.repeatCheck = { identical: receipt.sha256 === repeated.sha256, maxDelta, sameFrames: sound.frames === again.frames };
        if (maxDelta > 1e-6 || sound.frames !== again.frames) throw new Error(`Material repeat difference: ${preset.id} ${maxDelta}`);
        if (!(sound.peak > .0001 && sound.peak <= .25)) throw new Error(`Peak: ${preset.id}`);
        samples.push({ id: preset.id, receipt, bytes: Array.from(new Uint8Array(E.toWav(sound))) });
      }
      const simple = { ...E.DEFAULT, voiceMode: 'fm', chord: 'single' };
      const note = [{ time: 0, semitones: 0, velocity: .6, duration: .12 }];
      const hash = async (config, events = note) => (await E.receiptFor(await E.renderSound(config, events), 'check')).sha256;
      const fmHash = await hash(simple);
      if (await hash({ ...simple, modulationIndex: 2 }) === fmHash) throw new Error('FM index ineffective');
      if (await hash({ ...simple, harmonicity: 1 }) === fmHash) throw new Error('FM ratio ineffective');
      if (await hash({ ...simple, chord: 'triad' }) === fmHash) throw new Error('Chord ineffective');
      const layered = { ...simple, voiceMode: 'layered', layerMix: .6, detune: 9 };
      if (await hash(layered) === await hash({ ...layered, layerMix: .1 })) throw new Error('Layer mix ineffective');
      if (await hash(simple, [{ ...note[0], velocity: .2 }]) === fmHash) throw new Error('Note velocity ineffective');
      const old = await fetch('./comparison-v1/samples/hover.json').then(r => r.json());
      const legacy = await E.renderSound(old.config, old.events);
      const migrated = E.validateEvents([{ time: 0, semitones: 0 }]);
      if (!Number.isFinite(migrated[0].velocity)) throw new Error('Missing velocity migration');
      return { samples, legacyPlayable: legacy.peak > 0, migratedVelocity: migrated[0].velocity };
    });
    const pack = {}, summaries = [];
    for (const sample of result.samples) {
      const bytes = Buffer.from(sample.bytes);
      assert.equal(bytes.toString('ascii', 0, 4), 'RIFF');
      assert.equal(bytes.readUInt16LE(22), 2); assert.equal(bytes.readUInt32LE(24), 44100);
      assert.equal(bytes.readUInt16LE(34), 16);
      assert.equal(bytes.length, 44 + sample.receipt.frames * 4);
      fs.writeFileSync(`samples/${sample.id}.wav`, bytes);
      const receipt = JSON.stringify(sample.receipt, null, 2) + '\n';
      fs.writeFileSync(`samples/${sample.id}.json`, receipt);
      pack[`${sample.id}.wav`] = bytes; pack[`${sample.id}.json`] = strToU8(receipt);
      summaries.push({ id: sample.id, duration: sample.receipt.duration, peak: sample.receipt.peak, sha256: sample.receipt.sha256, repeatCheck: sample.receipt.repeatCheck });
    }
    pack['README.txt'] = strToU8('Humane signal family: six role cues and three studies. Original library synthesis with Tone.js. PCM16 stereo 44.1 kHz. Config/sequence receipts included. Earlier family retained in comparison-v1.');
    fs.writeFileSync('samples/humane-sound-family.zip', zipSync(pack));
    assert.deepEqual(errors, []);
    await page.screenshot({ path: 'verification/desktop-v2.png', fullPage: true });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: 'verification/mobile-v2.png', fullPage: true });
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
    const report = { browser: await browser.version(), checkedAt: new Date().toISOString(), repeatChecks: summaries.map(s => ({id:s.id, ...s.repeatCheck})),
      fmRatioAndIndex: true, polyphonicChord: true, layerMix: true, perNoteVolume: true,
      legacyPlayable: result.legacyPlayable, defaultVelocity: result.migratedVelocity,
      pageErrors: errors, mobileNoOverflow: true, samples: summaries };
    fs.writeFileSync('verification/audio-v2.json', JSON.stringify(report, null, 2) + '\n');
    console.log(JSON.stringify(report, null, 2));
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
