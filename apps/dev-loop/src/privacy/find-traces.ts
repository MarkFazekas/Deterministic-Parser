import { cleanText } from './clean-text.ts';
import { findCodes } from './find-codes.ts';

/**
 * Traces are the parts of a text by which a private document could be recognised, in a form that does not depend on
 * punctuation, case, accents, markup or grouping.
 */
export interface Traces {
  /** Long numbers and codes: amounts, account, tax and invoice numbers. */
  readonly codes: ReadonlySet<string>;
  /** E-mail and web addresses. */
  readonly addresses: ReadonlySet<string>;
  /** Two words in a row of an address, without its last part, such as `info shop` of `info@shop.example`. */
  readonly addressPairs: ReadonlySet<string>;
  /** Four words in a row, such as a part of a sentence. */
  readonly phrases: ReadonlySet<string>;
  /** Words that start with a capital letter, alone and written together with the next one. */
  readonly names: ReadonlySet<string>;
  /** Two such words in a row. */
  readonly pairs: ReadonlySet<string>;
  /** Every word of some length, in any case. */
  readonly mentions: ReadonlySet<string>;
  /** Words in small letters outside of addresses, which show that the same word with a capital is not a name. */
  readonly words: ReadonlySet<string>;
  /** The last words, with which a phrase of later texts can start. */
  readonly last: readonly string[];
}

const phraseLength = 4;
/** In letters. Shorter ones come from drawings and hashes. */
const shortestPhrase = 12;
const shortestName = 4;
/** In letters. Shorter pairs are units, countries and the like. */
const shortestPair = 5;
/** In letters, for two names written together, as in an address. */
const shortestJoinedNames = 7;
/** They say nothing among themselves, but `Jan` and `April` can also be the first word of a name. */
const calendarWords: ReadonlySet<string> = new Set(
  (
    'date jan feb mar apr may jun jul aug sep sept oct nov dec ' +
    'january february march april june july august september october november december'
  ).split(' '),
);
/** How many words apart the values of two fields can stand. */
const nearbyDistance = 6;

/** Finds the traces of texts that follow each other, such as the lines of a file, and the `last` words before them. */
export function findTraces(texts: Iterable<string>, last: readonly string[] = []): Traces {
  const traces = {
    codes: new Set<string>(),
    addresses: new Set<string>(),
    addressPairs: new Set<string>(),
    phrases: new Set<string>(),
    names: new Set<string>(),
    pairs: new Set<string>(),
    mentions: new Set<string>(),
    words: new Set<string>(),
  };
  // Many lines of code and data repeat. Only their phrases depend on the lines before.
  const known = new Map<string, readonly string[]>();
  let before = last;
  for (const text of texts) {
    const words = known.get(text) ?? addText(text, traces);
    known.set(text, words);
    // A phrase can go on in the next text.
    const joined = [...before, ...words];
    addPhrases(joined, traces.phrases);
    before = joined.slice(1 - phraseLength);
  }
  return { ...traces, last: before };
}

/**
 * Finds two words of any case that stand close to each other, in both orders, such as the values of two fields. These
 * are so many that only the texts of a push are searched for them.
 */
export function findNearby(texts: Iterable<string>): Set<string> {
  const nearby = new Set<string>();
  let before: readonly string[] = [];
  for (const text of texts) {
    const words = splitWords(cleanText(text)).map((word) => word.toLowerCase());
    const joined = [...before, ...words];
    addNearby(joined, before.length, nearby);
    before = joined.slice(-nearbyDistance);
  }
  return nearby;
}

/** Adds what does not depend on other texts, and returns the words in small letters. */
function addText(
  text: string,
  traces: Record<Exclude<keyof Traces, 'last' | 'phrases'>, Set<string>>,
): readonly string[] {
  const cleaned = cleanText(text);
  findCodes(cleaned, traces.codes);
  addAddresses(cleaned, traces);
  addOrdinaryWords(cleaned, traces.words);
  const words = splitWords(cleaned);
  addNames(words, traces);
  const lowered = words.map((word) => word.toLowerCase());
  for (const word of lowered) {
    if (word.length >= shortestName) {
      traces.mentions.add(word);
    }
  }
  return lowered;
}

/** Splits also where a capital starts a new word inside of one, as in `alexSample`. */
function splitWords(text: string): string[] {
  return text.match(/\p{Lu}?\p{Ll}+|\p{Lu}+(?!\p{Ll})/gu) ?? [];
}

function addAddresses(
  text: string,
  { addresses, addressPairs }: Record<'addresses' | 'addressPairs', Set<string>>,
): void {
  if (!text.includes('.')) {
    return;
  }
  for (const token of text.toLowerCase().split(/[^\w.@+-]+/)) {
    const address = token.replaceAll(/^[.+-]+|[.+-]$/g, '').replace(/^www\./, '');
    const [host = ''] = address.split('@').slice(-1);
    if (!/^[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}$/.test(host)) {
      continue;
    }

    addresses.add(address);
    addresses.add(host);
    const words = splitWords(address.slice(0, address.lastIndexOf('.')));
    for (const [index, word] of words.slice(1).entries()) {
      addressPairs.add(`${words[index] ?? ''} ${word}`);
    }
  }
}

function addOrdinaryWords(text: string, words: Set<string>): void {
  const tokens = text.split(/\s+/).filter((token) => !/[@/\\]|\w\.\w/.test(token));
  const all = tokens.flatMap((token) => token.match(/\p{L}+/gu) ?? []);
  for (const word of all) {
    if (word === word.toLowerCase()) {
      words.add(word);
    }
  }
}

function addNames(words: readonly string[], traces: Record<'names' | 'pairs', Set<string>>): void {
  let previous = '';
  for (const word of words) {
    const name = /^\p{Lu}/u.test(word) && word.length > 1 ? word.toLowerCase() : '';
    if (name.length >= shortestName && !calendarWords.has(name)) {
      traces.names.add(name);
    }
    if (name !== '' && previous !== '') {
      addPair(previous, name, traces);
    }
    previous = name;
  }
}

function addPair(first: string, second: string, { names, pairs }: Record<'names' | 'pairs', Set<string>>): void {
  if (isCalendar([first, second])) {
    return;
  }
  const length = first.length + second.length;
  if (length >= shortestPair) {
    pairs.add(`${first} ${second}`);
  }
  if (length >= shortestJoinedNames) {
    names.add(first + second);
  }
}

function isCalendar(words: readonly string[]): boolean {
  return words.every((word) => calendarWords.has(word));
}

function addPhrases(words: readonly string[], phrases: Set<string>): void {
  for (let end = phraseLength; end <= words.length; end += 1) {
    const phrase = words.slice(end - phraseLength, end);
    const text = phrase.join(' ');
    if (text.length - phraseLength + 1 >= shortestPhrase && !isCalendar(phrase)) {
      phrases.add(text);
    }
  }
}

/** Adds the words from `start` on, each with those shortly before it. */
function addNearby(words: readonly string[], start: number, nearby: Set<string>): void {
  for (const [offset, word] of words.slice(start).entries()) {
    const index = start + offset;
    const others = words.slice(Math.max(0, index - nearbyDistance), index);
    for (const other of others) {
      nearby.add(`${other} ${word}`);
      nearby.add(`${word} ${other}`);
    }
  }
}
