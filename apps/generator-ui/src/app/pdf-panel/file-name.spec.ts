import { expect, it } from 'vitest';

import { toFileName } from './file-name';

it.each([
  { title: 'Invoice INV-2026-0417', name: 'Invoice INV-2026-0417' },
  { title: 'Invoice', name: 'Invoice' },
  { title: 'Invoice 2026/12:7', name: 'Invoice 2026-12-7' },
  { title: String.raw`Invoice <a>\"b"|?*c`, name: 'Invoice -a-b-c' },
  { title: 'Invoice 7. .', name: 'Invoice 7' },
  { title: '..hidden', name: 'hidden' },
  { title: `Invoice ${String.fromCodePoint(0x20_2e)}7${String.fromCodePoint(0x20_0b)}`, name: 'Invoice 7' },
  { title: 'Façade №7', name: 'Façade №7' },
  { title: `Invoice INV ${String.fromCodePoint(0x20_0b)} 7`, name: 'Invoice INV 7' },
  { title: 'Invoice\n\t7', name: 'Invoice 7' },
  { title: 'CON', name: 'CON_' },
  { title: 'lpt1.2026', name: 'lpt1_.2026' },
  { title: 'Contract', name: 'Contract' },
])('turns "$title" into "$name"', ({ title, name }) => {
  expect(toFileName(title)).toBe(name);
});

it.each([
  { character: 'a', count: 240 },
  { character: 'é', count: 120 },
  { character: '😀', count: 60 },
])('shortens a long title to 240 bytes of whole characters, such as $character', ({ character, count }) => {
  expect(toFileName(character.repeat(300))).toBe(character.repeat(count));
  expect(toFileName(`-${character.repeat(300)}`)).toBe(`-${character.repeat(count - 1)}`);
});
