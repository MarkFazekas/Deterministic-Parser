import { expect, it } from 'vitest';

import { learnSchemas, listSchemasAlone } from './schema-files.ts';

const parser = 'libs/parser/src/deterministic_parser';
const tests = 'libs/parser/tests';
const texts: Readonly<Record<string, string>> = {
  [`${tests}/acme_web.py`]: 'import json\nfrom checks import parse_as\nfrom made_orders import make_order\n',
  [`${tests}/other.py`]: 'from checks import parse_as\nfrom made_sales import make_sale\n',
  [`${tests}/test_other.py`]: 'from made_orders import measure\n',
};
const all = [
  `${parser}/schemas/invoice/acme_web/v0001/schema.py`,
  `${parser}/schemas/invoice/acme_web/v0002/schema.py`,
  `${parser}/schemas/invoice/other/v0001/schema.py`,
  'libs/generator/templates/invoice/other/0003/a.ts',
  ...Object.keys(texts),
];
const findSchemas = learnSchemas(all, (file) => texts[file] ?? '');

it.each([
  [`${parser}/schemas/invoice/acme_web/v0001/other.py`, ['invoice/acme-web'], ['invoice/acme-web/0001']],
  [`${tests}/cases/shipped/invoice/acme-web/0002/a/document.pdf`, ['invoice/acme-web'], ['invoice/acme-web/0002']],
  [`${tests}/test_acme_web_end.py`, ['invoice/acme-web'], ['invoice/acme-web/0001', 'invoice/acme-web/0002']],
  [`${tests}/made_orders.py`, ['invoice/acme-web'], ['invoice/acme-web/0001', 'invoice/acme-web/0002']],
  [`${tests}/made_sales.py`, ['invoice/other'], []],
  [`${parser}/schemas/invoice/other/v0001/schema.py`, ['invoice/other'], []],
  [`${tests}/checks.py`, [], []],
  [`${tests}/tiny_schemas/invoice/other/v0001/schema.py`, [], []],
  [`${tests}/cases/tiny/terms/plain/0001/a/document.pdf`, [], []],
  [`${parser}/schemas/invoice/document_type.py`, [], []],
  [`${parser}/schemas/money.py`, [], []],
  ['docs/other.md', [], []],
])('finds the schemas of %s', (file, names, alone) => {
  expect(findSchemas(file)).toStrictEqual(names);
  expect(listSchemasAlone([file], all, findSchemas)).toStrictEqual(alone);
});
