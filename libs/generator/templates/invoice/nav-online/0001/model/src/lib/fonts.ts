import type { FontFace } from '@generator/shared';

import bold from '../fonts/roboto-1/roboto-bold.woff2';
import italic from '../fonts/roboto-1/roboto-italic.woff2';
import regular from '../fonts/roboto-1/roboto-regular.woff2';

/** The font of the original, in its first version. It is free, so both have the same name. */
export const roboto1: readonly FontFace[] = [
  { family: 'Roboto', weight: 400, woff2: regular },
  { family: 'Roboto', weight: 700, woff2: bold },
  // A font has a weight here but no style, so the italic letters are a family of their own.
  { family: 'Roboto Italic', weight: 400, woff2: italic },
];
