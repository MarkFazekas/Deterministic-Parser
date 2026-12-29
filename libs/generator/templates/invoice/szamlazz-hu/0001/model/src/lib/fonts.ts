import type { FontFace } from '@generator/shared';

import bold from '../fonts/exo-2/exo-2-bold.woff2';
import regular from '../fonts/exo-2/exo-2-regular.woff2';

/** The font of the original. It is free, so both have the same name. */
export const exo2: readonly FontFace[] = [
  { family: 'Exo 2', weight: 400, woff2: regular },
  { family: 'Exo 2', weight: 700, woff2: bold },
];
