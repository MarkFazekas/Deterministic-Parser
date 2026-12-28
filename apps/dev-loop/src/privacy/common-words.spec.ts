import { expect, it } from 'vitest';

import { readCommonWords } from './common-words.ts';

const isCommonWord = readCommonWords();

it.each(['understand', 'explanation', 'remembers'])('knows the word "%s"', (word) => {
  expect(isCommonWord(word)).toBe(true);
});

it.each(['baker', 'daisy', 'mark', 'may', 'fisher', 'alex'])('leaves out the name "%s"', (word) => {
  expect(isCommonWord(word)).toBe(false);
});

it('reads the dictionary once', () => {
  expect(readCommonWords()).toBe(isCommonWord);
});
