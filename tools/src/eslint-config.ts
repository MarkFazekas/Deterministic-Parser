import type { Linter } from 'eslint';
import sonarjs from 'eslint-plugin-sonarjs';

/** The recommended SonarJS rules; the typings of the plugin also allow the old config format, which it does not use. */
export const sonarRecommended = sonarjs.configs?.['recommended'] as Linter.Config;

/** Applies configs to some files, or to nothing if there are none, because ESLint fails on an empty list. */
export function forFiles(files: string[], configs: readonly Linter.Config[]): Linter.Config[] {
  return files.length > 0 ? configs.map((config) => ({ ...config, files })) : [];
}

/** Switches rules of one plugin off. */
export function off(plugin: string, names: readonly string[]): Linter.RulesRecord {
  return Object.fromEntries(names.map((name) => [`${plugin}/${name}`, 'off']));
}
