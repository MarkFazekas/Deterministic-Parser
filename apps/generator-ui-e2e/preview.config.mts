import { defineConfig } from 'vite';

/**
 * Serves a built UI as GitHub Pages does: under the path of the repository, and with a 404 for a missing file.
 * The mode is the name of the folder in `dist/apps`.
 */
export default defineConfig(({ mode }) => ({
  root: import.meta.dirname,
  base: '/Deterministic-Parser/',
  appType: 'mpa',
  build: { outDir: `../../dist/apps/${mode}/browser` },
  preview: { host: '127.0.0.1', strictPort: true },
}));
