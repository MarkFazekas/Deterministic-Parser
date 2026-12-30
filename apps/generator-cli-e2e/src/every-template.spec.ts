import { spawnSync } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';

import { expect, test } from '@playwright/test';
import { HtmlValidate } from 'html-validate/node';

import { builtProgram, runCli } from './cli.ts';
import { findSamples } from './samples.ts';

/** A text that must stay plain text, between two marks that name its field. */
function hostileText(field: string): string {
  return `(${field})<script>alert("1")</script><img src=x onerror='a()'>{{ template }}{% if %}</style>(${field})`;
}

/** Changes each text of a document, named by its path, such as `items.0.name`. Of a list, the first entry stands for all. */
function mapTexts(
  value: unknown,
  change: (text: string, field: string) => string,
  path: readonly string[] = [],
): unknown {
  if (typeof value === 'string') {
    return change(value, path.join('.'));
  }
  if (typeof value !== 'object' || value === null) {
    return value;
  }
  if (Array.isArray(value)) {
    return value.slice(0, 1).map((entry) => mapTexts(entry, change, [...path, '0']));
  }
  return Object.fromEntries(
    Object.entries(value).map(([key, entry]) => [key, mapTexts(entry, change, [...path, key])]),
  );
}

/** Names the fields that the CLI refuses in a file. */
function findRefusedFields(file: string): string[] {
  const { stdout } = spawnSync(process.execPath, [builtProgram, 'validate', file, '--json'], { encoding: 'utf8' });
  const { problems } = JSON.parse(stdout) as { problems: { path: (string | number)[] }[] };
  return problems.map(({ path }) => path.join('.'));
}

/**
 * Writes a document with hostile text in every field that takes any text, and names these fields. All are in one
 * document, because each start of the CLI takes much longer than its work.
 */
function writeHostileDocument(document: unknown, file: string): string[] {
  // These take only a number, a date or a choice.
  const otherFields = new Set(['template']);
  for (;;) {
    const hostileFields: string[] = [];
    const hostileDocument = mapTexts(document, (text, field) => {
      if (otherFields.has(field)) {
        return text;
      }
      hostileFields.push(field);
      // After the old text, because another field may have to be a part of it.
      return text + hostileText(field);
    });
    writeFileSync(file, JSON.stringify(hostileDocument));
    const refusedFields = findRefusedFields(file);
    if (refusedFields.length === 0) {
      return hostileFields;
    }
    // Without hostile text in any of them, the next round would be the same.
    expect(hostileFields).toEqual(expect.arrayContaining(refusedFields));
    for (const field of refusedFields) {
      otherFields.add(field);
    }
  }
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
    const fields = writeHostileDocument(fullest, file);
    const html = runCli(['fill', file]);

    expect(fields.length).toBeGreaterThan(0);
    expect(fields.filter((field) => html.includes(`(${field})<`))).toEqual([]);
    expect(html).not.toMatch(/<script|<img src=x/);
    expect(fields.filter((field) => !html.includes(`{{ template }}{% if %}&lt;/style&gt;(${field})`))).toEqual([]);
  });

  test(`${template} describes every field`, () => {
    const { properties } = JSON.parse(runCli(['schema', template])) as {
      properties: Record<string, { description?: string }>;
    };

    const nameless = Object.keys(properties).filter((name) => properties[name]?.description === undefined);
    expect(nameless).toEqual([]);
  });
}
