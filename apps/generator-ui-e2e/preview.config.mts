import { defineConfig } from 'vite';

/** Serves the built site as GitHub Pages does: under the path of the repository, and with a 404 for a missing file. */
export default defineConfig({
  root: import.meta.dirname,
  base: '/Deterministic-Parser/',
  appType: 'mpa',
  build: { outDir: '../../dist/apps/site' },
  preview: { host: '127.0.0.1', strictPort: true },
});
