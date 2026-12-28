import type { TemplateName } from './template-name.ts';

const rootPath = '../../../../../../..';

/** The files of an empty model that passes every check, by their path in the folder of the template version. */
export function makeSkeleton(template: TemplateName): Record<string, string> {
  return {
    ...makeProjectFiles(template),
    'model/src/index.ts': `export { ${template.constant} } from './lib/template';\n`,
    'model/src/body.liquid': '<main>\n  <h1>{{ heading }}</h1>\n</main>\n',
    'model/src/styles.css': styles,
    'model/src/lib/input.ts': makeInput(template),
    'model/src/lib/presentation.ts': presentation,
    'model/src/lib/template.ts': makeTemplate(template),
    'model/src/lib/template.spec.ts': makeSpec(template),
    'samples/required-only/input.json': toJson({ template: template.id, heading: 'Document' }),
  };
}

function makeProjectFiles({ id, project }: TemplateName): Record<string, string> {
  const base = { extends: `${rootPath}/tsconfig.base.json` };
  return {
    'model/project.json': toJson({
      name: project,
      $schema: `${rootPath}/node_modules/nx/schemas/project-schema.json`,
      sourceRoot: `libs/generator/templates/${id}/model/src`,
      projectType: 'library',
      tags: ['type:model', `template:${id}`],
      targets: {
        typecheck: {
          executor: 'nx:run-commands',
          options: {
            commands: ['tsc -p {projectRoot}/tsconfig.lib.json', 'tsc -p {projectRoot}/tsconfig.spec.json'],
          },
        },
      },
    }),
    'model/tsconfig.json': toJson({
      ...base,
      files: [],
      references: [{ path: './tsconfig.lib.json' }, { path: './tsconfig.spec.json' }],
    }),
    'model/tsconfig.lib.json': toJson({ ...base, include: ['src/**/*.ts'], exclude: ['src/**/*.spec.ts'] }),
    'model/tsconfig.spec.json': toJson({
      ...base,
      compilerOptions: { types: ['node'], allowImportingTsExtensions: true },
      include: ['src/**/*.spec.ts', 'vitest.config.mts'],
    }),
    'model/vitest.config.mts': `import { mergeConfig } from 'vitest/config';

import base from '${rootPath}/vitest.base.mts';

export default mergeConfig(base, { root: import.meta.dirname, test: { name: '${project}' } });
`,
  };
}

function toJson(document: object): string {
  return `${JSON.stringify(document, undefined, 2)}\n`;
}

const styles = `@page {
  size: a4;
  margin: 36pt;
}

* {
  box-sizing: border-box;
  padding: 0;
  margin: 0;
}

body {
  font:
    10pt/12pt Arial,
    Arimo,
    sans-serif;
  font-kerning: none;
  font-variant-ligatures: none;
  color: #000;
  overflow-wrap: anywhere;
  print-color-adjust: exact;
}
`;

function makeInput({ documentType, name, version, title }: TemplateName): string {
  return `import { formatTemplateId, type TemplateId } from '@generator/shared';
import { textSchema } from '@generator/shared/model';
import * as z from 'zod';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: '${documentType}', name: '${name}', version: '${version}' };

/** The input document of this template version. */
export const inputSchema = z
  .strictObject({
    template: z
      .literal(formatTemplateId(templateId))
      .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
    heading: textSchema.meta({ description: 'Heading of the document, such as "Invoice". Also the title of the PDF.' }),
  })
  .meta({ title: '${title}', description: 'Input document of a document in the design of ${title}.' });

/** A validated input document. */
export type Input = z.output<typeof inputSchema>;
`;
}

const presentation = `import type { Presentation } from '@generator/shared';

import type { Input } from './input';

/** Calculates and formats everything that the body prints. */
export function present({ heading }: Input): Presentation {
  return { title: heading, values: { heading } };
}
`;

function makeTemplate({ constant, title }: TemplateName): string {
  return `import type { Template } from '@generator/shared';
import { arimo } from '@generator/shared/arimo';

import body from '../body.liquid';
import styles from '../styles.css';
import { type Input, inputSchema, templateId } from './input';
import { present } from './presentation';

/** ${title}. */
export const ${constant}: Template<Input> = {
  id: templateId,
  inputSchema,
  body,
  styles,
  fonts: arimo,
  present,
};
`;
}

function makeSpec({ id, constant }: TemplateName): string {
  return `import { expect, it } from 'vitest';

import { ${constant} } from '../index';

const required = { template: '${id}', heading: 'Document' };

it('prints the heading', () => {
  const input = ${constant}.inputSchema.parse(required);

  expect(${constant}.present(input)).toStrictEqual({ title: 'Document', values: { heading: 'Document' } });
});
`;
}
