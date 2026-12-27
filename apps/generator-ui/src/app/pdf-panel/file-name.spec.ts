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
])('turns "$title" into "$name"', ({ title, name }) => {
  expect(toFileName(title)).toBe(name);
});

it('shortens a long title without breaking a character', () => {
  expect(toFileName('😀'.repeat(100))).toBe('😀'.repeat(80));
});
