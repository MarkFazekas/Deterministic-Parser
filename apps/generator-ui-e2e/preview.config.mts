import { defineConfig } from 'vite';

/** Serves the built UI as GitHub Pages does: under the path of the repository, and with a 404 for a missing file. */
export default defineConfig({
  root: import.meta.dirname,
  base: '/Deterministic-Parser/',
  appType: 'mpa',
  build: { outDir: '../../dist/apps/generator-ui/browser' },
  preview: { host: '127.0.0.1', port: 4300, strictPort: true },
});
