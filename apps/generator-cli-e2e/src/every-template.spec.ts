import { spawnSync } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';

import { expect, test } from '@playwright/test';
import { HtmlValidate } from 'html-validate/node';

import { builtProgram, runCli } from './cli.ts';
import { makeHostileDocument } from './hostile-document.ts';
import { findSamples } from './samples.ts';

/** Names the fields that the CLI refuses in a file. */
function findRefusedFields(file: string): string[] {
  const { stdout } = spawnSync(process.execPath, [builtProgram, 'validate', file, '--json'], { encoding: 'utf8' });
  const { problems } = JSON.parse(stdout) as { problems: { path: (string | number)[] }[] };
  return problems.map(({ path }) => path.join('.'));
}

function readInput(file: string): object {
  return JSON.parse(readFileSync(file, 'utf8')) as object;
}

for (const { name, input } of findSamples()) {
  test(`the HTML of ${name} is valid and loads nothing`, async () => {
    const html = runCli(['fill', input]);
    const report = await new HtmlValidate({ extends: ['html-validate:standard'] }).validateString(html);

    expect(report.results.flatMap(({ messages }) => messages)).toEqual([]);
    expect(html).not.toMatch(/<(?:script|link|iframe|object|embed|base|meta http)|\s(?:on\w+|href|srcset|style)=/i);
    expect(html).not.toMatch(/\ssrc=(?!"data:image\/)|@import|url\((?!"data:)/i);
  });
}

const templates = runCli(['list']).trimEnd().split('\n');

for (const template of templates) {
  test(`hostile text in any field of ${template} stays plain text`, ({}, testInfo) => {
    const inputs = findSamples()
      .filter(({ name }) => name.startsWith(template))
      .map(({ input }) => readInput(input));
    const mostFields = Math.max(...inputs.map((input) => Object.keys(input).length));
    const fullest = inputs.find((input) => Object.keys(input).length === mostFields);

    const file = testInfo.outputPath('input.json');
    const { texts } = makeHostileDocument(fullest, (document) => {
      writeFileSync(file, JSON.stringify(document));
      return findRefusedFields(file);
    });
    // The last document that was checked is the one without a problem.
    const html = runCli(['fill', file]);

    const findFields = (isWrong: (text: string) => boolean): string[] =>
      [...texts].filter(([, text]) => isWrong(text)).map(([field]) => field);
    expect(texts.size).toBeGreaterThan(0);
    expect(findFields((text) => html.includes(text))).toEqual([]);
    expect(html).not.toMatch(/<script|<img src=x/);
    const isPlain = (text: string): boolean =>
      html.includes(text.slice(text.indexOf('{{')).replace('</style>', '&lt;/style&gt;'));
    expect(findFields((text) => !isPlain(text))).toEqual([]);
  });

  test(`${template} describes every field`, () => {
    const { properties } = JSON.parse(runCli(['schema', template])) as {
      properties: Record<string, { description?: string }>;
    };

    const nameless = Object.keys(properties).filter((name) => properties[name]?.description === undefined);
    expect(nameless).toEqual([]);
  });
}
