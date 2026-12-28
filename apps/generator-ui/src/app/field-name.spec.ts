import { expect, it } from 'vitest';

import { nameField } from './field-name';

const labels = { terms: 'Terms', items: 'Items', 'items[]': 'Item', 'items[].unitCost': 'Unit cost' };

it.each([
  { path: [], name: '' },
  { path: ['terms'], name: 'Terms' },
  { path: ['items'], name: 'Items' },
  { path: ['items', 1], name: 'Item 2' },
  { path: ['items', 1, 'unitCost'], name: 'Item 2, Unit cost' },
  { path: ['items', 0, 'price'], name: 'Item 1, “price”' },
  { path: ['colours', 2], name: 'Entry 3' },
  { path: ['constructor'], name: '“constructor”' },
  { path: ['__proto__'], name: '“__proto__”' },
])('names $path as "$name"', ({ path, name }) => {
  expect(nameField(labels, path)).toBe(name);
});
