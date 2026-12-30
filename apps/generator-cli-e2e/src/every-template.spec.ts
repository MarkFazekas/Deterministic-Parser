import { readFileSync, writeFileSync } from 'node:fs';

import { expect, test } from '@playwright/test';
import { HtmlValidate } from 'html-validate/node';

import { runCli } from './cli.ts';
import { type FieldSchema, findChangedFields, makeHostileDocument } from './hostile-document.ts';
import { findSamples } from './samples.ts';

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
    const schema = JSON.parse(runCli(['schema', template])) as FieldSchema;
    const { document, texts } = makeHostileDocument(fullest, schema);
    writeFileSync(file, JSON.stringify(document));
    const html = runCli(['fill', file]);

    expect(texts.size).toBeGreaterThan(0);
    expect(findChangedFields(html, texts)).toEqual([]);
    expect(html).not.toMatch(/<script|<img src=x/);
  });

  test(`${template} describes every field`, () => {
    const { properties } = JSON.parse(runCli(['schema', template])) as {
      properties: Record<string, { description?: string }>;
    };

    const nameless = Object.keys(properties).filter((name) => properties[name]?.description === undefined);
    expect(nameless).toEqual([]);
  });
}
