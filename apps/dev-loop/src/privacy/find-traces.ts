/**
 * Traces are the parts of a text by which a private document could be recognised, in a form that does not depend on
 * punctuation, case or grouping.
 */
export interface Traces {
  /** Long numbers and codes: amounts, account, tax and invoice numbers. */
  readonly codes: ReadonlySet<string>;
  /** E-mail and web addresses. */
  readonly addresses: ReadonlySet<string>;
  /** Four words in a row, such as a part of a sentence. */
  readonly phrases: ReadonlySet<string>;
  /** Words that start with a capital letter, alone and with the next one. */
  readonly names: ReadonlySet<string>;
  /** Words in small letters, which show that the same word with a capital is not a name. */
  readonly words: ReadonlySet<string>;
}

const phraseLength = 4;
/** In letters. Shorter ones come from drawings and hashes. */
const shortestPhrase = 12;
const shortestName = 4;
/** Fewer digits than this, without the zeros at both ends, are too common to say anything. */
const minimumDigits = 5;

/** Finds the traces of texts. Words are joined to phrases within one text only. */
export function findTraces(texts: Iterable<string>): Traces {
  const traces = {
    codes: new Set<string>(),
    addresses: new Set<string>(),
    phrases: new Set<string>(),
    names: new Set<string>(),
    words: new Set<string>(),
  };
  for (const text of texts) {
    const tokens = text.split(/[\s"'<>()[\]{},;]+/);
    addCodes(text.split(/\s+/), traces.codes);
    addAddresses(tokens, traces.addresses);
    const words = text.match(/\p{L}+/gu) ?? [];
    addWords(words, traces);
    addNames(words, traces.names);
  }
  return traces;
}

/** Adds each number, and numbers in a row as one, because account numbers are often printed in groups. */
function addCodes(tokens: readonly string[], codes: Set<string>): void {
  let group = '';
  for (const token of tokens) {
    const code = token.replaceAll(/[^\p{L}\d]/gu, '').toLowerCase();
    if (!/\d/.test(code) || isDate(token)) {
      group = '';
      continue;
    }
    group += code;
    if (isTelling(code)) {
      codes.add(code);
    }
    if (isTelling(group)) {
      codes.add(group);
    }
  }
}

function isTelling(code: string): boolean {
  const [digits = ''] = /[1-9](?:\d*[1-9])?/.exec(code.replaceAll(/\D/g, '')) ?? [];
  return digits.length >= minimumDigits && !/^(?:19|20)\d{4}(?:\d\d)?$/.test(code);
}

function isDate(token: string): boolean {
  return /^\D?\d{1,4}([./-])\d{1,2}\1\d{1,4}(?:\D|T.*)?$/.test(token);
}

function addAddresses(tokens: readonly string[], addresses: Set<string>): void {
  for (const token of tokens) {
    const address = token
      .toLowerCase()
      .replace(/^mailto:|^https?:\/\//, '')
      .replace(/^www\./, '');
    const [, host] = /^([\w.+@-]+\.[a-z]{2,})(?:[/:?#].*)?\.?$/.exec(address) ?? [];
    if (host !== undefined && (host.includes('@') || address.length < token.length)) {
      addresses.add(host);
    }
  }
}

function addWords(all: readonly string[], { words, phrases }: Record<'phrases' | 'words', Set<string>>): void {
  for (const [index, word] of all.entries()) {
    if (word === word.toLowerCase()) {
      words.add(word);
    }
    const phrase = all.slice(index, index + phraseLength);
    if (phrase.length === phraseLength && phrase.join('').length >= shortestPhrase) {
      phrases.add(phrase.join(' ').toLowerCase());
    }
  }
}

function addNames(all: readonly string[], names: Set<string>): void {
  let previous = '';
  for (const word of all) {
    const name = /^\p{Lu}(?:\p{Ll}+|\p{Lu}+)$/u.test(word) ? word.toLowerCase() : '';
    if (name.length >= shortestName) {
      names.add(name);
    }
    if (name !== '' && previous !== '') {
      names.add(`${previous} ${name}`);
    }
    previous = name;
  }
}
