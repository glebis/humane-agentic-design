const fs = require('node:fs');
fs.mkdirSync('vendor', { recursive: true });
for (const [source, target] of [
  ['tone/build/Tone.js', 'Tone.js'], ['tone/LICENSE.md', 'Tone.LICENSE.md'],
  ['tone/build/Tone.js.LICENSE.txt', 'Tone.js.LICENSE.txt'],
  ['fflate/esm/browser.js', 'fflate.js'], ['fflate/LICENSE', 'fflate.LICENSE'],
  ['wav-encoder/package.json', 'wav-encoder.package.json'], ['wav-encoder/README.md', 'wav-encoder.README.md'],
]) fs.copyFileSync(`node_modules/${source}`, `vendor/${target}`);
fs.writeFileSync('vendor/wav-encoder.js', '// wav-encoder 1.3.0, MIT. Unmodified CommonJS source inside an ESM wrapper.\nconst module = { exports: {} };\n' + fs.readFileSync('node_modules/wav-encoder/index.js', 'utf8') + '\nexport { encode };\n');
