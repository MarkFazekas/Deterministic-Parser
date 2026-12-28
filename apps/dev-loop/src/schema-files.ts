import { templateFolderOf } from './template-folder.ts';

/** Where the parser keeps the PDFs and the expected results of its schemas. */
export const casesFolder = 'libs/parser/tests/cases/shipped';
const testFolder = 'libs/parser/tests/';

/** Finds the schemas that a file of the parser belongs to, such as `invoice/acme-web`. Shared code has none. */
export type FindSchemas = (file: string) => readonly string[];

/**
 * Learns the schemas from the folders of the parser. The folder of a schema and that of its cases name it. A test
 * belongs to the schemas whose name is in its path, as in `test_acme_web_totals.py`. A module that makes test data, such
 * as `made_orders.py`, belongs to the schema whose test module, `acme_web.py`, is the only one of these to import it. `readText` gives an
 * empty text for a file that does not exist.
 */
export function learnSchemas(files: readonly string[], readText: (file: string) => string): FindSchemas {
  const names = [...new Set(files.flatMap((file) => (versionOf(file) === undefined ? [] : (nameOf(file) ?? []))))];
  const importers = findImporters([...new Set(names.map((name) => wordsOf(name)))], readText);
  return (file) => {
    const own = nameOf(file);
    if (own !== undefined) {
      return [own];
    }
    // The schemas in `tiny_schemas` are invented for the tests of the engine.
    if (!file.startsWith(testFolder) || file.startsWith(`${testFolder}tiny_schemas/`)) {
      return [];
    }
    const path = ` ${file.replaceAll(/[^a-z\d]+/g, ' ')} `;
    const named = names.filter((name) => path.includes(` ${wordsOf(name)} `));
    return named.length > 0 ? named : names.filter((name) => wordsOf(name) === importers.get(file));
  };
}

/** The versions, such as `invoice/acme-web/0001`, of the schemas without a template of the same name. */
export function listSchemasAlone(
  touched: readonly string[],
  allFiles: readonly string[],
  findSchemas: FindSchemas,
): string[] {
  const files = [...allFiles, ...touched];
  const withTemplate = new Set(files.flatMap((file) => templateFolderOf(file)?.split('/').slice(3, 5).join('/') ?? []));
  const versions = files.flatMap((file) => ({ name: nameOf(file), version: versionOf(file) }));
  const ids = touched.flatMap((file) => {
    const alone = new Set(findSchemas(file).filter((name) => !withTemplate.has(name)));
    const own = versionOf(file);
    return versions
      .filter(({ name, version }) => name !== undefined && alone.has(name) && version !== undefined)
      .filter(({ version }) => own === undefined || version === own)
      .map(({ name, version }) => `${String(name)}/${String(version)}`);
  });
  return [...new Set(ids)].toSorted((left, right) => left.localeCompare(right));
}

/** The name in the path of a schema or of a test case, as in `schemas/invoice/acme_web/`. */
function nameOf(file: string): string | undefined {
  const folders = /^libs\/parser\/(?:src\/deterministic_parser\/schemas|tests\/cases\/shipped)\/([^/]+\/[^/]+)\//;
  return folders.exec(file)?.[1]?.replaceAll('_', '-');
}

/** The version in the same path: `v0001` of a schema, `0001` of a case. */
function versionOf(file: string): string | undefined {
  return nameOf(file) === undefined ? undefined : /^(?:[^/]+\/){7}v?(\d{4})\//.exec(file)?.[1];
}

/** The words of `acme-web` in `invoice/acme-web`. */
function wordsOf(name: string): string {
  return name.slice(name.indexOf('/') + 1).replaceAll('-', ' ');
}

/** The words of the only schema whose test module imports a module of the tests. */
function findImporters(schemas: readonly string[], readText: (file: string) => string): ReadonlyMap<string, string> {
  const imports = schemas.flatMap((words) => {
    const module = `${testFolder}${words.replaceAll(' ', '_')}.py`;
    const found = readText(module).matchAll(/^(?:from|import) (\w+)/gm);
    return Array.from(found, ([, name = '']) => ({ words, file: `${testFolder}${name}.py` }));
  });
  const groups = Map.groupBy(imports, ({ file }) => file);
  return new Map(
    groups
      .entries()
      .flatMap(([file, [first, ...others]]) =>
        first !== undefined && others.every(({ words }) => words === first.words) ? [[file, first.words]] : [],
      ),
  );
}
