import Big from 'big.js';

/** An item as far as the calculation reads it; every number is a decimal string. */
export interface PricedItem {
  readonly unitCost: string;
  /** A number, or a part of a month such as `14/31`. */
  readonly quantity: string;
  readonly vatRate: string;
  readonly classification: string;
}

/** A section as far as the calculation reads it. */
export interface PricedSection<Item extends PricedItem> {
  readonly phoneNumber: string;
  readonly items: readonly Item[];
}

/** The balance before this invoice, as decimal strings. */
export interface Account {
  readonly previousBalance: string;
  readonly payments: readonly { readonly amount: string }[];
}

/** Three amounts that belong together. */
export interface Amounts {
  readonly net: Big;
  readonly vat: Big;
  /** The two together. */
  readonly gross: Big;
}

/** The items with the same rate and the same classification. */
export interface VatGroup {
  readonly rate: Big;
  readonly classification: string;
  readonly amounts: Amounts;
}

/** An item with its amounts. */
export interface CalculatedItem<Item extends PricedItem> {
  readonly item: Item;
  readonly amounts: Amounts;
}

/** The sections of one phone number. */
export interface CalculatedPhone<Section, Item extends PricedItem> {
  /** Empty if the first sections name none. */
  readonly phoneNumber: string;
  readonly sections: readonly { readonly section: Section; readonly items: readonly CalculatedItem<Item>[] }[];
  /** The sum of the items as they are printed. */
  readonly itemSum: Amounts;
  /** With the tax calculated again from the net sums, so it can differ a little from the sum of the items. */
  readonly total: Amounts;
}

/** The calculated amounts. */
interface InvoiceAmounts<Section, Item extends PricedItem> {
  readonly phones: readonly CalculatedPhone<Section, Item>[];
  /** From the highest rate to the lowest. */
  readonly vatGroups: readonly VatGroup[];
  readonly total: Amounts;
  /** The net amount and the tax, each rounded by itself, and their sum. */
  readonly payable: Amounts;
  /** What was open after the payments. */
  readonly remainingBalance: Big;
  readonly closingBalance: Big;
}

/** The sections of one phone number before they are calculated. */
interface PhoneSections<Section> {
  readonly phoneNumber: string;
  readonly sections: Section[];
}

const zero: Amounts = { net: new Big(0), vat: new Big(0), gross: new Big(0) };

/**
 * Calculates an invoice as the originals do.
 * @param sections - In the order in which they are printed.
 * @param account - What was open before.
 * @param decimals - Of every amount but the one to pay.
 * @param paidDecimals - Of the amount to pay.
 */
export function calculateAmounts<Item extends PricedItem, Section extends PricedSection<Item>>(
  sections: readonly (PricedSection<Item> & Section)[],
  account: Account,
  decimals: number,
  paidDecimals: number,
): InvoiceAmounts<Section, Item> {
  const phones = splitByPhone<Item, Section>(sections).map(({ phoneNumber, sections: ofPhone }) => {
    const calculated = ofPhone.map((section) => ({
      section,
      items: section.items.map((item) => ({ item, amounts: calculateItem(item, decimals) })),
    }));
    const items = calculated.flatMap((section) => section.items);
    const vatGroups = groupVat(
      items.map(({ item, amounts }) => ({
        rate: new Big(item.vatRate),
        classification: item.classification.trim(),
        amounts,
      })),
    ).map(({ rate, classification, amounts: { net } }) => ({
      rate,
      classification,
      amounts: withVat(net, percentOf(net, rate).round(decimals, Big.roundHalfUp)),
    }));
    return {
      phoneNumber,
      sections: calculated,
      itemSum: sum(items.map(({ amounts }) => amounts)),
      vatGroups,
      total: sum(vatGroups.map(({ amounts }) => amounts)),
    };
  });
  const total = sum(phones.map((phone) => phone.total));
  const payable = withVat(
    total.net.round(paidDecimals, Big.roundHalfUp),
    total.vat.round(paidDecimals, Big.roundHalfUp),
  );
  const remainingBalance = subtractPayments(account);
  return {
    phones,
    vatGroups: groupVat(phones.flatMap(({ vatGroups }) => vatGroups)).toSorted((left, right) =>
      right.rate.cmp(left.rate),
    ),
    total,
    payable,
    remainingBalance,
    closingBalance: remainingBalance.plus(payable.gross),
  };
}

function subtractPayments({ previousBalance, payments }: Account): Big {
  let balance = new Big(previousBalance);
  for (const { amount } of payments) {
    balance = balance.minus(amount);
  }
  return balance;
}

/** Starts a new list at each section that names a phone number; the sections after it belong to the same one. */
function splitByPhone<Item extends PricedItem, Section extends PricedSection<Item>>(
  sections: readonly (PricedSection<Item> & Section)[],
): PhoneSections<PricedSection<Item> & Section>[] {
  const phones: PhoneSections<PricedSection<Item> & Section>[] = [];
  for (const section of sections) {
    const phoneNumber = section.phoneNumber.trim();
    const open = phones.at(-1);
    if (open === undefined || phoneNumber !== '') {
      phones.push({ phoneNumber, sections: [section] });
    } else {
      open.sections.push(section);
    }
  }
  return phones;
}

/** Starts from the price with tax. The gross amount and the tax in it are cut off, and the net amount is the rest. */
function calculateItem({ unitCost, quantity, vatRate }: PricedItem, decimals: number): Amounts {
  const [count = '', parts = '1'] = quantity.split('/', 2);
  const rate = new Big(vatRate);
  // Big.js rounds divisions, so there is one for each amount, at its end.
  const gross = new Big(unitCost)
    .plus(percentOf(new Big(unitCost), rate))
    .times(count)
    .div(parts)
    .round(decimals, Big.roundDown);
  const vat = gross.times(rate).div(rate.plus(100)).round(decimals, Big.roundDown);
  return { net: gross.minus(vat), vat, gross };
}

function percentOf(value: Big, rate: Big): Big {
  return value.times(rate).times('0.01');
}

function withVat(net: Big, vat: Big): Amounts {
  return { net, vat, gross: net.plus(vat) };
}

/** Adds up what has the same rate and classification, in the order of the first of each. */
function groupVat(rows: readonly VatGroup[]): VatGroup[] {
  const groups = new Map<string, VatGroup>();
  for (const row of rows) {
    const key = `${row.rate.toFixed()} ${row.classification}`;
    groups.set(key, { ...row, amounts: sum([groups.get(key)?.amounts ?? zero, row.amounts]) });
  }
  return Array.from(groups, ([, group]) => group);
}

function sum(all: readonly Amounts[]): Amounts {
  let { net, vat, gross } = zero;
  for (const amounts of all) {
    net = net.plus(amounts.net);
    vat = vat.plus(amounts.vat);
    gross = gross.plus(amounts.gross);
  }
  return { net, vat, gross };
}
