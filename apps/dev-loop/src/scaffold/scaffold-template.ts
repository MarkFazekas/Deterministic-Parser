import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { format, getFileInfo, resolveConfig } from 'prettier';

import { makeSkeleton } from './skeleton.ts';
import { parseTemplateName, type TemplateName } from './template-name.ts';

const templatesFolder = 'libs/generator/templates';
const pathsFile = 'tsconfig.base.json';
const listFile = 'libs/generator/core/src/lib/templates.ts';
const listTestFile = 'libs/generator/core/src/lib/registry.spec.ts';

/**
 * Writes an empty template version and registers it everywhere, so that work starts with the design.
 * Returns the paths of all written files.
 */
export async function scaffoldTemplate(workspace: string, id: string): Promise<string[]> {
  const template = parseTemplateName(id);
  const folder = `${templatesFolder}/${id}`;
  if (existsSync(path.join(workspace, folder))) {
    throw new Error(`The template exists already: ${folder}`);
  }
  const files = Object.entries(makeSkeleton(template)).map(([file, text]) => [`${folder}/${file}`, text] as const);
  const written = [...files, ...register(workspace, template)];
  for (const [file, text] of written) {
    mkdirSync(path.dirname(path.join(workspace, file)), { recursive: true });
    writeFileSync(path.join(workspace, file), await formatFile(path.join(workspace, file), text));
  }
  return written.map(([file]) => file);
}

async function formatFile(file: string, text: string): Promise<string> {
  const { inferredParser } = await getFileInfo(file);
  return inferredParser === null ? text : format(text, { ...(await resolveConfig(file)), filepath: file });
}

function register(workspace: string, template: TemplateName): [file: string, text: string][] {
  const paths = addPath(readFileSync(path.join(workspace, pathsFile), 'utf8'), template);
  const files = paths.matchAll(/"\.\/libs\/generator\/templates\/([^/"]+\/[^/"]+\/\d{4})\/model\/src\/index\.ts"/g);
  const templates = Array.from(files, ([, id = '']) => parseTemplateName(id)).toSorted((left, right) =>
    left.id.localeCompare(right.id),
  );
  const listTest = readFileSync(path.join(workspace, listTestFile), 'utf8');
  return [
    [pathsFile, paths],
    [listFile, makeList(templates)],
    [listTestFile, listTest.replace(/(?<=toStrictEqual\(\[).*?(?=\]\))/s, () => makeRows(templates))],
  ];
}

/** Adds the import path in alphabetical order. The rest of the file keeps its form. */
function addPath(config: string, { id, project }: TemplateName): string {
  const name = `@generator/${project}`;
  const entry = `"${name}": ["./${templatesFolder}/${id}/model/src/index.ts"]`;
  const next = config.matchAll(/^ *"(@generator\/[^"]+)":/gm).find(([, other = '']) => other > name);
  return next === undefined
    ? config.replace(/\](?=\s*\}\s*\}\s*\}\s*$)/, () => `],\n${entry}`)
    : `${config.slice(0, next.index)}${entry},\n${config.slice(next.index)}`;
}

function makeList(templates: readonly TemplateName[]): string {
  const imports = [
    { from: '@generator/shared', line: "import type { Template } from '@generator/shared';" },
    ...templates.map(({ constant, project }) => {
      const from = `@generator/${project}`;
      return { from, line: `import { ${constant} } from '${from}';` };
    }),
  ];
  return [
    ...imports.toSorted((left, right) => left.from.localeCompare(right.from)).map(({ line }) => line),
    '',
    '/** Every template version the generator can fill, of any document type, in the order in which the CLI lists them. */',
    `export const templates: readonly Template[] = [${templates.map(({ constant }) => constant).join(', ')}];`,
    '',
  ].join('\n');
}

function makeRows(templates: readonly TemplateName[]): string {
  return templates
    .map(
      ({ documentType, name, version }) =>
        `{ documentType: '${documentType}', name: '${name}', version: '${version}' },`,
    )
    .join('\n');
}
