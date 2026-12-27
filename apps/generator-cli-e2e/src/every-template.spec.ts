import { readFileSync, writeFileSync } from 'node:fs';

import { expect, test } from '@playwright/test';
import { HtmlValidate } from 'html-validate/node';

import { runCli } from './cli.ts';
import { findSamples } from './samples.ts';

const hostileText = `<script>alert("1")</script><img src=x onerror='a()'>{{ template }}{% if %}</style>`;

/** The document once for each of its texts, with that text replaced. Of a list, the first entry stands for all. */
function replaceEachText(value: unknown): unknown[] {
  if (typeof value === 'string') {
    return [hostileText];
  }
  if (typeof value !== 'object' || value === null) {
    return [];
  }
  if (Array.isArray(value)) {
    return replaceEachText(value[0]).map((entry) => [entry]);
  }
  return Object.entries(value).flatMap(([key, entry]) =>
    replaceEachText(entry).map((replacement) => ({ ...value, [key]: replacement })),
  );
}

/** The HTML of a document, and nothing when a field takes only a number, a date or a choice. */
function fillValid(document: unknown, file: string): string[] {
  writeFileSync(file, JSON.stringify(document));
  try {
    return [runCli(['fill', file])];
  } catch {
    return [];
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

    const pages = replaceEachText(fullest).flatMap((document) =>
      fillValid(document, testInfo.outputPath('input.json')),
    );

    expect(pages.length).toBeGreaterThan(0);
    expect(pages.filter((html) => /<script|<img src=x/.test(html))).toEqual([]);
    expect(pages.filter((html) => !html.includes('{{ template }}{% if %}&lt;/style&gt;'))).toEqual([]);
  });

  test(`${template} describes every field`, () => {
    const { properties } = JSON.parse(runCli(['schema', template])) as {
      properties: Record<string, { description?: string }>;
    };

    const nameless = Object.keys(properties).filter((name) => properties[name]?.description === undefined);
    expect(nameless).toEqual([]);
  });
}
