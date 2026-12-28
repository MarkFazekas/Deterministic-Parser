import type { FieldTree } from '@angular/forms/signals';

import { omitEmpty } from '../omit-empty';
import { readTypedNumber } from '../typed-number';

/** An item as typed. */
export interface ItemData {
  readonly description: string;
  readonly unitCost: string;
  readonly quantity: string;
  /** Only in a form whose document prints one, and then in every row. */
  readonly productNumber?: string;
}

/** An item row that nobody has filled in yet. */
export function createItem(hasProductNumber = false): ItemData {
  return { ...(hasProductNumber && { productNumber: '' }), description: '', unitCost: '', quantity: '1' };
}

/** Tells whether an item row has been filled in; an unused one is not part of the invoice. */
export function isItemUsed({ productNumber = '', description, unitCost, quantity }: ItemData): boolean {
  const unused = createItem();
  return (
    [productNumber, description, unitCost].some((text) => text.trim() !== '') ||
    !['', unused.quantity].includes(quantity.trim())
  );
}

/** Row numbers of the items that are part of the document, in its order. */
export function listUsedRows(items: readonly ItemData[]): readonly number[] {
  return items.flatMap((item, index) => (isItemUsed(item) ? index : []));
}

/** Writes the items of an input document: without unused rows and empty fields, and with numbers in its own format. */
export function toDocumentItems(items: readonly ItemData[]): Partial<ItemData>[] {
  return items
    .filter((item) => isItemUsed(item))
    .map(({ productNumber = '', description, unitCost, quantity }) =>
      omitEmpty({
        productNumber,
        description,
        unitCost: readTypedNumber(unitCost),
        quantity: readTypedNumber(quantity),
      }),
    );
}

/** Makes the rows of the items of a saved document, or one row to type in. */
export function fromDocumentItems(
  items: readonly Partial<ItemData>[] = [],
  hasProductNumber = false,
): readonly ItemData[] {
  const empty = { ...createItem(hasProductNumber), quantity: '' };
  return items.length > 0
    ? items.map((item) => fromDocumentItem({ ...empty, ...item }))
    : [createItem(hasProductNumber)];
}

/** An item that would look like an unused row is printed all the same, so it gets the price that it stands for. */
function fromDocumentItem(item: ItemData): ItemData {
  return isItemUsed(item) ? item : { ...item, unitCost: '0' };
}

/** Tells whether the amount of an item, or of any item in a list, is unknown because of a wrong number. */
export function hasWrongNumber(rows: Iterable<FieldTree<ItemData>>): boolean {
  return [...rows].some((row) => row.unitCost().invalid() || row.quantity().invalid());
}
