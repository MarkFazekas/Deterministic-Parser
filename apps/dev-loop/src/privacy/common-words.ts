import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import { gunzipSync } from 'node:zlib';

import { decodeTrie } from 'cspell-trie-lib';

type WordTest = (word: string) => boolean;

/** Reading the dictionary takes long, so it is read once, and not before a check needs it. */
const loaded: { isCommon?: WordTest } = {};

/**
 * Tells whether a word in small letters is an ordinary English word and nothing else. The dictionary of the spell
 * checker lists a word that is also a name twice, as `baker` and `Baker`, so such a word is not common.
 */
export function readCommonWords(): WordTest {
  loaded.isCommon ??= readDictionary();
  return loaded.isCommon;
}

function readDictionary(): WordTest {
  const folder = path.dirname(createRequire(import.meta.url).resolve('@cspell/dict-en_us'));
  const packed = readFileSync(path.join(folder, 'en_US.trie.gz'));
  const dictionary = decodeTrie(gunzipSync(packed));
  return (word) => dictionary.has(word) && !dictionary.has(word.charAt(0).toUpperCase() + word.slice(1));
}
