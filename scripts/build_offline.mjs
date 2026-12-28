// npm run build && node scripts/build_offline.mjs [output.html]
// Build a self-contained single-file HTML snapshot with dynamic imports inlined.
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { build as esbuild } from 'esbuild';
import { build as viteBuild } from 'vite';

const root = fileURLToPath(new URL('../', import.meta.url));
const project = JSON.parse(readFileSync(resolve(root, 'package.json'), 'utf8')).name;
const output = resolve(process.argv[2] ?? resolve(root, '.cache', project + '-offline.html'));
if (!/\.html?$/i.test(output)) throw new Error('Specify an HTML output file');

const dist = resolve(root, 'dist');
const publicDir = resolve(root, 'public');
const readAsset = name => {
  const fromDist = resolve(dist, name);
  return readFileSync(existsSync(fromDist) ? fromDist : resolve(publicDir, name), 'utf8');
};

const offlineDist = resolve(root, '.cache', 'offline-dist');
try {
  await viteBuild({
    root,
    mode: 'offline',
    logLevel: 'warn',
    build: {
      outDir: offlineDist,
      emptyOutDir: true,
      copyPublicDir: false,
    },
  });

  const readOffline = name => readFileSync(resolve(offlineDist, name), 'utf8');
  const html = readOffline('index.html');
  // Resolve only the local assets emitted by Vite, including builds with a Pages base path.
  const entries = [...html.matchAll(/<script\b[^>]*\bsrc="[^"]*?assets\/([\w.-]+\.js)"[^>]*><\/script>/gi)];
  const styles = [...html.matchAll(/<link\b[^>]*\bhref="[^"]*?assets\/([\w.-]+\.css)"[^>]*>/gi)];
  if (entries.length !== 1 || !styles.length) throw new Error('Expected a single Vite entry and styles in offline mode.');

  const bundle = await esbuild({
    entryPoints: [resolve(offlineDist, 'assets', entries[0][1])],
    bundle: true, format: 'esm', platform: 'browser', minify: true, write: false,
    supported: { 'inline-script': true },
  });
  const icon = 'data:image/svg+xml;base64,' + Buffer.from(readAsset('favicon.svg')).toString('base64');
  const js = bundle.outputFiles[0].text.replace(/(["'])\.\/favicon\.svg(?:\?[^"']*)?\1/g, JSON.stringify(icon));
  const css = styles.map(([, file]) => readOffline('assets/' + file)).join('\n');
  if (/<\/script/i.test(js) || /<\/style/i.test(css)) throw new Error('Unsafe inline resource boundary');
  if (/\bimport\s*\(/.test(js)) throw new Error('Offline bundle still contains dynamic import() calls');
  if (!js.includes('data-offline-catalog')) throw new Error('Outdated loader. Run npm run build first.');

  // A full local snapshot needs no preview request. JSON is inert, and escaping every
  // '<' keeps even third-party descriptions containing HTML inside their script node.
  const data = ['meta', 'repos', 'desc_zh', 'weekly_changelog'].map(name => {
    const json = readAsset('data/' + name + '.json').replaceAll('<', '\\u003c');
    return '<script type="application/json" id="offline-' + name + '.json">' + json + '</script>';
  }).join('\n');

  const offline = html
    .replace('<html ', '<html data-offline-catalog ')
    .replace(entries[0][0], '')
    .replace(/<link\b[^>]*>|<meta property="og:[^>]*>/gi, '')
    .replace('</head>', () => '<link rel="icon" href="' + icon + '"><style>' + css + '</style></head>')
    .replace('</body>', () => data + '\n<script type="module">' + js + '</script></body>');

  if (!offline.includes('class="distribution-notices"') || !offline.includes('Bilal Abdullah')) {
    throw new Error('Missing distribution notices. Run npm run build first.');
  }
  mkdirSync(dirname(output), { recursive: true });
  writeFileSync(output, offline);
  console.log('Offline catalog written to', output, '(' + Buffer.byteLength(offline) + ' bytes)');
} finally {
  rmSync(offlineDist, { recursive: true, force: true });
}
