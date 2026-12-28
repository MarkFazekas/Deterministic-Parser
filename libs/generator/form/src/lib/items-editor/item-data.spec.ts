import { describe, expect, it } from 'vitest';

import { createItem, fromDocumentItems, toDocumentItems } from './item-data';

describe('the items of the document', () => {
  it('have numbers in the format of the input document', () => {
    expect(toDocumentItems([{ description: 'Widget', unitCost: '12,5', quantity: '4.' }])).toStrictEqual([
      { description: 'Widget', unitCost: '12.5', quantity: '4' },
    ]);
  });

  it('leave out unused rows and keep those with any value', () => {
    const items = [createItem(), { ...createItem(), quantity: '2' }, { ...createItem(), quantity: '' }];

    expect(toDocumentItems(items)).toStrictEqual([{ quantity: '2' }]);
  });
});

describe('the rows of a saved document', () => {
  it('are one to type in when it has no items', () => {
    expect(fromDocumentItems()).toStrictEqual([createItem()]);
    expect(fromDocumentItems([])).toStrictEqual([createItem()]);
  });

  it('keep an item that looks like an unused row, because it is printed', () => {
    const items = [{}, { quantity: '1' }, { description: 'Widget' }];

    expect(toDocumentItems(fromDocumentItems(items))).toStrictEqual([
      { unitCost: '0' },
      { unitCost: '0', quantity: '1' },
      { description: 'Widget' },
    ]);
  });
});
