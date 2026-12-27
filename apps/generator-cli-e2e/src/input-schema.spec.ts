import { readFileSync } from 'node:fs';

import { expect, test } from '@playwright/test';
import { Ajv2020 } from 'ajv/dist/2020.js';

import { runCli } from './cli.ts';
import { findSamples } from './samples.ts';

for (const { name, input } of findSamples()) {
  test(`the input of ${name} matches the printed JSON Schema`, () => {
    const document = JSON.parse(readFileSync(input, 'utf8')) as { template: string };
    // The pattern beside the format checks the dates.
    const ajv = new Ajv2020({ allErrors: true, formats: { date: true } });
    ajv.validate(JSON.parse(runCli(['schema', document.template])) as object, document);

    expect(ajv.errors).toBeNull();
    expect(runCli(['validate', input, '--json'])).toBe('{"problems":[]}\n');
  });
}
