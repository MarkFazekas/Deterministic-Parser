import Big from 'big.js';

/** An item as far as the calculation reads it; every number is a decimal string. */
export interface PricedItem {
  readonly unitCost: string;
  readonly quantity: string;
  readonly vatRate: string;
  readonly vatCode: string;
  readonly vatCodeName: string;
}

/** What the carrier pays to the customs office for the consignee, as decimal strings. */
export interface PublicCharges {
  readonly customsDuty: string;
  readonly importVat: string;
}

/** Amounts that are rounded to the decimals of the currency. */
export interface Amounts {
  readonly net: Big;
  readonly vat: Big;
  /** The two together. */
  readonly gross: Big;
}

/** The items that have the same rate, code and name of the code. */
export interface VatGroup {
  readonly rate: string;
  readonly code: string;
  readonly codeName: string;
  readonly amounts: Amounts;
}

/** The calculated amounts. */
interface InvoiceAmounts<Item extends PricedItem> {
  /** The items as in the input, each with its amounts. */
  readonly items: readonly { readonly item: Item; readonly amounts: Amounts }[];
  /** From the highest rate to the lowest. */
  readonly vatGroups: readonly VatGroup[];
  /** The total of the invoice, without the public charges. */
  readonly total: Amounts;
  readonly customsDuty: Big;
  readonly importVat: Big;
  /** The duty and the import VAT together. */
  readonly publicCharges: Big;
  /** The gross total of the invoice and the public charges. */
  readonly payable: Big;
}

/** Calculates an invoice: the net amount and the VAT of each item are rounded, and all else is a sum of these. */
export function calculateAmounts<Item extends PricedItem>(
  items: readonly Item[],
  charges: PublicCharges,
  decimals: number,
): InvoiceAmounts<Item> {
  const rows = items.map((item) => ({ item, amounts: calculateItem(item, decimals) }));
  const total = sum(rows.map(({ amounts }) => amounts));
  const customsDuty = new Big(charges.customsDuty).round(decimals, Big.roundHalfUp);
  const importVat = new Big(charges.importVat).round(decimals, Big.roundHalfUp);
  const publicCharges = customsDuty.plus(importVat);
  return {
    items: rows,
    vatGroups: groupVat(rows),
    total,
    customsDuty,
    importVat,
    publicCharges,
    payable: total.gross.plus(publicCharges),
  };
}

function calculateItem({ unitCost, quantity, vatRate }: PricedItem, decimals: number): Amounts {
  const exactNet = new Big(unitCost).times(quantity);
  const net = exactNet.round(decimals, Big.roundHalfUp);
  // Big.js rounds divisions, so a percentage is a multiplication.
  const vat = exactNet.times(vatRate).times('0.01').round(decimals, Big.roundHalfUp);
  return { net, vat, gross: net.plus(vat) };
}

function groupVat(rows: readonly { readonly item: PricedItem; readonly amounts: Amounts }[]): VatGroup[] {
  const groups = new Map<string, VatGroup>();
  for (const { item, amounts } of rows) {
    const rate = new Big(item.vatRate).toFixed();
    const [code, codeName] = [item.vatCode.trim(), item.vatCodeName.trim()];
    const key = JSON.stringify([rate, code, codeName]);
    const others = groups.get(key);
    groups.set(key, {
      rate,
      code,
      codeName,
      amounts: sum(others === undefined ? [amounts] : [others.amounts, amounts]),
    });
  }
  return [...groups].map(([, group]) => group).toSorted((left, right) => new Big(right.rate).cmp(left.rate));
}

function sum(all: readonly Amounts[]): Amounts {
  let [net, vat, gross] = [new Big(0), new Big(0), new Big(0)];
  for (const amounts of all) {
    net = net.plus(amounts.net);
    vat = vat.plus(amounts.vat);
    gross = gross.plus(amounts.gross);
  }
  return { net, vat, gross };
}
