// Uses an already installed Playwright + Chrome. No browser downloads or audible playback.
const { chromium } = require('playwright');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const { zipSync, strToU8, unzipSync } = require('fflate');

(async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1050 } });
    const errors = [], external = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', request => { if (!request.url().startsWith('http://127.0.0.1:8766/') && !request.url().startsWith('blob:')) external.push(request.url()); });
    await page.goto('http://127.0.0.1:8766/');
    await page.waitForFunction(() => window.studio?.rendered, { timeout: 30000 });
    assert.equal(await page.locator('#play').isDisabled(), true);
    assert.equal(await page.evaluate(() => studio.audioEnabled || studio.isPlaying), false);
    const results = await page.evaluate(async () => {
      const E = await import('./engine.js');
      const items = [];
      for (const p of E.PRESETS) {
        const a = await E.renderSound(p.config, p.events);
        const receipt = await E.receiptFor(a, p.name);
        const b = await E.renderSound(p.config, p.events);
        const again = await E.receiptFor(b, p.name);
        if (receipt.sha256 !== again.sha256) throw new Error(`Non-repeatable export: ${p.id}`);
        if (!(a.peak > .0001 && a.peak <= .25)) throw new Error(`Peak out of bounds: ${p.id}`);
        items.push({ id: p.id, receipt: { ...receipt, description: p.description }, wav: Array.from(new Uint8Array(E.toWav(a))) });
      }
      const base = E.PRESETS[2];
      const reference = (await E.receiptFor(await E.renderSound(base.config, base.events), base.name)).sha256;
      const alternatives = { waveform: 'square', frequency: 900, pitchEnd: 8, duration: .22, attack: .025, release: .3,
        filterFrequency: 700, filterQ: 4, highpass: 600, delayMode: 'dub', delayTime: .4, delayFeedback: .6,
        delayWet: .4, reverbRoom: .65, reverbWet: .3, level: -15 };
      const controls = [];
      for (const [key, value] of Object.entries(alternatives)) {
        const a = await E.renderSound({ ...base.config, [key]: value }, base.events);
        const hash = (await E.receiptFor(a, key)).sha256;
        if (hash === reference) throw new Error(`Control does not affect export: ${key}`);
        controls.push(key);
      }
      for (const invalid of [{ level: 12 }, { delayFeedback: 1 }, { frequency: NaN }, { waveform: 'bad' }]) {
        let rejected = false; try { E.validateConfig({ ...E.DEFAULT, ...invalid }); } catch { rejected = true; }
        if (!rejected) throw new Error('Invalid config accepted');
      }
      return { items, controls };
    });
    const files = {}, summary = [];
    fs.mkdirSync('samples', { recursive: true }); fs.mkdirSync('verification', { recursive: true });
    for (const item of results.items) {
      const wav = Buffer.from(item.wav);
      assert.equal(wav.toString('ascii', 0, 4), 'RIFF'); assert.equal(wav.toString('ascii', 8, 12), 'WAVE');
      assert.equal(wav.readUInt16LE(20), 1); assert.equal(wav.readUInt16LE(22), 2);
      assert.equal(wav.readUInt32LE(24), 44100); assert.equal(wav.readUInt16LE(34), 16);
      assert.equal(wav.length, 44 + item.receipt.frames * 4);
      assert.equal(crypto.createHash('sha256').update(wav).digest('hex'), item.receipt.sha256);
      fs.writeFileSync(`samples/${item.id}.wav`, wav);
      const json = JSON.stringify(item.receipt, null, 2) + '\n'; fs.writeFileSync(`samples/${item.id}.json`, json);
      files[`${item.id}.wav`] = wav; files[`${item.id}.json`] = strToU8(json);
      summary.push({ id: item.id, duration: item.receipt.duration, peakDbFS: 20 * Math.log10(item.receipt.peak), bytes: wav.length, sha256: item.receipt.sha256 });
    }
    files['README.txt'] = strToU8('Humane sound family: six short interface cues and one longer dub study. WAV PCM16, stereo 44.1 kHz. Config and receipts accompany each file. Generated locally with Tone.js 15.1.22. No recorded samples, model or account. UI integration should be opt-in, muted by default and rate-limited.');
    fs.writeFileSync('samples/humane-sound-family.zip', zipSync(files));
    await page.locator('[data-preset="settle"]').click();
    await page.waitForFunction(() => studio.rendered?.config.frequency === 494);
    const before = await page.evaluate(() => studio.rendered.duration);
    await page.locator('[data-param="release"]').fill('0.3');
    await page.waitForFunction(() => studio.rendered?.config.release === .3);
    assert.ok(await page.evaluate(() => studio.rendered.duration) > before);
    assert.equal(await page.evaluate(() => studio.isPlaying), false);
    const downloadPromise = page.waitForEvent('download'); await page.locator('#export-wav').click();
    const download = await downloadPromise; await download.saveAs('verification/ui-export.wav');
    const uiReceipt = await page.evaluate(async () => (await import('./engine.js')).receiptFor(studio.rendered, 'test'));
    assert.equal(crypto.createHash('sha256').update(fs.readFileSync('verification/ui-export.wav')).digest('hex'), uiReceipt.sha256);
    await page.locator('#import-preset').setInputFiles('samples/hover.json');
    await page.waitForFunction(() => studio.rendered?.config.frequency === 660);
    await page.locator('#enable-audio').click();
    assert.equal(await page.evaluate(() => studio.audioEnabled), true);
    assert.equal(await page.evaluate(() => studio.isPlaying), false);
    await page.locator('#play').click(); assert.equal(await page.evaluate(() => studio.isPlaying), true);
    await page.locator('#stop').click(); assert.equal(await page.evaluate(() => studio.isPlaying), false);
    await page.locator('#enable-audio').click(); assert.equal(await page.evaluate(() => studio.audioEnabled), false);
    await page.locator('#hover-preview').dispatchEvent('pointerenter', { pointerType: 'mouse' });
    assert.equal(await page.evaluate(() => studio.isPlaying), false);
    await page.locator('#reset').click(); await page.waitForFunction(() => studio.rendered);
    await page.screenshot({ path: 'verification/desktop.png', fullPage: true });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: 'verification/mobile.png', fullPage: true });
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false);
    assert.deepEqual(errors, []); assert.deepEqual(external, []);
    const report = { browser: await browser.version(), testedAt: new Date().toISOString(), controlsAffectExport: results.controls,
      sameBrowserRepeatable: true, silentUntilEnabledAndPlayed: true, uiExportMatchesPreview: true, importRoundTrip: true,
      mobileNoOverflow: true, externalRequests: external, pageErrors: errors, samples: summary };
    fs.writeFileSync('verification/report.json', JSON.stringify(report, null, 2) + '\n');
    console.log(JSON.stringify(report, null, 2));
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
