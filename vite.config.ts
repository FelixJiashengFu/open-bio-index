import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { defineConfig, type Plugin } from 'vite';
import tailwindcss from '@tailwindcss/vite';

const pkg = JSON.parse(readFileSync(new URL('./package.json', import.meta.url), 'utf8')) as { version: string };

// Keep the preview out of public/ and Git. Both the dev route and the Pages build
// use the same quality-ordered prefix and only the translations those rows need.
function catalogPreviewPlugin(): Plugin {
  const fileName = 'data/repos_top.json';
  const data = new URL('./public/data/', import.meta.url);
  const read = (name: string) => JSON.parse(readFileSync(new URL(name, data), 'utf8'));
  function generate() {
    if (!existsSync(new URL('repos.json', data)) || !existsSync(new URL('meta.json', data))) return;
    const meta = read('meta.json');
    const raw = read('repos.json');
    if (raw.v !== meta.v || raw.rows.length !== meta.total_repos) {
      throw new Error('Catalog metadata and repository rows do not match');
    }
    const rows: unknown[][] = raw.rows.slice(0, 120);
    const translations = existsSync(new URL('desc_zh.json', data)) ? read('desc_zh.json') : {};
    const descZhMap: Record<string, string> = {};
    for (const row of rows) {
      const name = String(row[0]).toLowerCase();
      if (typeof translations[name] === 'string') descZhMap[name] = translations[name];
    }
    return JSON.stringify({ v: raw.v, generated_at: meta.generated_at, fields: raw.fields, rows, descZhMap });
  }
  return {
    name: 'catalog-preview',
    generateBundle() {
      const source = generate();
      if (source) this.emitFile({ type: 'asset', fileName, source });
    },
    configureServer(server) {
      let cached: string | undefined;
      server.watcher.on('all', (_, path) => {
        if (/[/\\](meta|repos|desc_zh)\.json$/.test(path)) cached = undefined;
      });
      server.middlewares.use(server.config.base + fileName, (_req, res) => {
        cached ??= generate();
        if (!cached) res.statusCode = 404;
        res.setHeader('Content-Type', 'application/json; charset=utf-8');
        res.end(cached);
      });
    },
  };
}

// Inject live catalog numbers into index.html (title/OG/description) at build time,
// so the static <head> never drifts from public/data/meta.json after a weekly sync.
function catalogMetaPlugin(): Plugin {
  return {
    name: 'obi-catalog-meta',
    transformIndexHtml(html) {
      let total = 0;
      let platforms = 13;
      let domains = 14;
      try {
        const meta = JSON.parse(readFileSync(new URL('./public/data/meta.json', import.meta.url), 'utf8'));
        total = Number(meta.total_repos) || 0;
        platforms = Array.isArray(meta.platforms) ? meta.platforms.filter((p: { count: number }) => p.count > 0).length : platforms;
        domains = Array.isArray(meta.domains) ? meta.domains.length : domains;
      } catch {
        // keep defaults when the catalog is missing (fresh clone without data)
      }
      const rounded = total >= 1000 ? `${(Math.floor(total / 1000) * 1000).toLocaleString('en-US')}+` : String(total);
      return html
        .replaceAll('%OBI_TOTAL%', rounded)
        .replaceAll('%OBI_PLATFORMS%', String(platforms))
        .replaceAll('%OBI_DOMAINS%', String(domains))
        .replaceAll('%OBI_VERSION%', pkg.version);
    },
  };
}

export default defineConfig({
  plugins: [tailwindcss(), catalogMetaPlugin(), catalogPreviewPlugin()],
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  define: {
    __APP_VERSION__: JSON.stringify(pkg.version),
  },
  esbuild: {
    jsx: 'automatic',
  },
  base: process.env.VITE_BASE_PATH || './',
  build: {
    outDir: 'dist',
    sourcemap: false,
    rollupOptions: {
      // UI SDK ships "use client" for RSC frameworks; in a plain SPA bundle it is meaningless.
      onwarn(warning, warn) {
        if (warning.code === 'MODULE_LEVEL_DIRECTIVE') return;
        warn(warning);
      },
      output: {
        // Keep the glass engine and React in their own long-cached chunks; app code changes weekly-ish.
        manualChunks(id) {
          if (id.includes('/components/liquid-glass/') || id.includes('node_modules/@ui-sdk/')) return 'glass';
          if (id.includes('node_modules/react') || id.includes('node_modules/scheduler')) return 'react';
          return undefined;
        },
      },
    },
  },
});
