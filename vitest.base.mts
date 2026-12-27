import { readFileSync } from 'node:fs';
import path from 'node:path';

import { defineConfig, type Plugin } from 'vitest/config';

const assetPrefix = '\0asset:';

function exportFile(file: string, encoding: 'base64' | 'utf8'): string {
  return `export default ${JSON.stringify(readFileSync(file, encoding))};`;
}

/** Loads the assets of a template as `libs/generator/shared/src/assets.d.ts` declares them. */
const templateAssets: Plugin = {
  name: 'template-assets',
  enforce: 'pre',
  resolveId(source, importer) {
    // The added extension keeps Vite from handling the file as a style sheet of a web page.
    return importer !== undefined && /\.(?:liquid|css|woff2)$/.test(source)
      ? `${assetPrefix}${path.resolve(path.dirname(importer), source)}.js`
      : undefined;
  },
  load(id) {
    if (id.endsWith('.svg')) {
      return exportFile(id, 'base64');
    }
    if (!id.startsWith(assetPrefix)) {
      return;
    }
    const file = id.slice(assetPrefix.length, -'.js'.length);
    return exportFile(file, file.endsWith('.woff2') ? 'base64' : 'utf8');
  },
};

/** Test settings shared by every project; each project merges them into its own `vitest.config.mts`. */
export default defineConfig({
  plugins: [templateAssets],
  resolve: { tsconfigPaths: true },
  test: {
    include: ['src/**/*.spec.ts'],
    coverage: {
      enabled: true,
      provider: 'v8',
      include: ['src/**/*.ts'],
      exclude: ['src/**/*.spec.ts', 'src/**/*.d.ts'],
      thresholds: { statements: 95, branches: 95, functions: 95, lines: 95 },
    },
  },
});
