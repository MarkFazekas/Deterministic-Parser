import { listTemplates } from '@generator/core';
import { formatTemplateId } from '@generator/shared';
import { describe, expect, it } from 'vitest';
import * as z from 'zod';

import { type FormLoader, offerTemplates } from './offered-template';
import { templatePages } from './template-pages';

const loadForm: FormLoader = () => Promise.reject(new Error('Offering a template must not load its form'));

it('gives a template with a page its path and readable names', () => {
  expect(offerTemplates({ 'invoice/some-design/0001': loadForm })).toStrictEqual([
    { path: 'invoice/some-design/0001', documentType: 'Invoice', name: 'Some Design / 0001', loadForm },
  ]);
});

it('offers only templates that the core can fill', () => {
  const registered = listTemplates().map((template) => formatTemplateId(template));

  expect(registered).toStrictEqual(expect.arrayContaining(Object.keys(templatePages)));
});

/** Every place in an input document that a problem can name, in the form of the labels. */
function listPlaces(schema: z.core.JSONSchema.BaseSchema, place = ''): string[] {
  const fields = Object.entries(schema.properties ?? {}).flatMap(([key, field]) =>
    listPlaces(field as z.core.JSONSchema.BaseSchema, place === '' ? key : `${place}.${key}`),
  );
  const entries = schema.items ? listPlaces(schema.items as z.core.JSONSchema.BaseSchema, `${place}[]`) : [];
  return [place, ...fields, ...entries].filter((name) => name !== '');
}

describe.each(Object.entries(templatePages))('the form of %s', (_, loadRealForm) => {
  it('has a label for every field of its input schema, and no other', async () => {
    const { template, labels } = await loadRealForm();
    const places = listPlaces(z.toJSONSchema(template.inputSchema, { io: 'input' }));

    expect(new Set(Object.keys(labels))).toStrictEqual(new Set(places));
  });
});
