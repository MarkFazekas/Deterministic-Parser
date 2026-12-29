import Big from 'big.js';

/** An item as far as the calculation reads it; every number is a decimal string. */
export interface PricedItem {
  readonly unitCost: string;
  readonly quantity: string;
  readonly vatRate: string;
  readonly vatCode: string;
}

/** An amount before and after its tax. */
interface Amounts {
  readonly net: Big;
  readonly vat: Big;
  /** The two together. */
  readonly gross: Big;
}

/** The items with the same rate and code. */
export interface VatGroup {
  readonly rate: string;
  readonly code: string;
  readonly amounts: Amounts;
}

/** The calculated amounts. */
interface InvoiceAmounts<Item extends PricedItem> {
  /** The items as in the input, each with its amounts. */
  readonly items: readonly { readonly item: Item; readonly amounts: Amounts }[];
  /** From the highest rate to the lowest. */
  readonly vatGroups: readonly VatGroup[];
  readonly total: Amounts;
}

/** How many decimals the amounts have. */
interface Decimals {
  readonly items: number;
  readonly totals: number;
}

/**
 * Calculates an invoice as the originals do: the amounts of the items are rounded, those of each VAT rate are the sums
 * of them, rounded again because forints have no decimals there, and the total is the sum of these.
 */
export function calculateAmounts<Item extends PricedItem>(
  items: readonly Item[],
  decimals: Decimals,
): InvoiceAmounts<Item> {
  const rows = items.map((item) => ({ item, amounts: calculateItem(item, decimals.items) }));
  const vatGroups = groupVat(rows).map((group) => ({
    ...group,
    amounts: addVat(group.amounts.net, group.amounts.vat, decimals.totals),
  }));
  return { items: rows, vatGroups, total: sum(vatGroups.map(({ amounts }) => amounts)) };
}

function calculateItem({ unitCost, quantity, vatRate }: PricedItem, decimals: number): Amounts {
  const net = new Big(unitCost).times(quantity);
  // Big.js rounds divisions, so a percentage is a multiplication.
  return addVat(net, net.times(vatRate).times('0.01'), decimals);
}

/** Rounds both amounts and adds them, so that what is printed adds up. */
function addVat(exactNet: Big, exactVat: Big, decimals: number): Amounts {
  const net = exactNet.round(decimals, Big.roundHalfUp);
  const vat = exactVat.round(decimals, Big.roundHalfUp);
  return { net, vat, gross: net.plus(vat) };
}

function groupVat(rows: readonly { readonly item: PricedItem; readonly amounts: Amounts }[]): VatGroup[] {
  const groups = new Map<string, VatGroup>();
  for (const { item, amounts } of rows) {
    const rate = new Big(item.vatRate).toFixed();
    const code = item.vatCode.trim();
    const key = `${rate} ${code}`;
    const others = groups.get(key);
    groups.set(key, { rate, code, amounts: others === undefined ? amounts : sum([others.amounts, amounts]) });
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
