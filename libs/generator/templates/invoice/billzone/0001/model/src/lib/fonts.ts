import type { FontFace } from '@generator/shared';

import bold from '../fonts/arimo-narrow/arimo-narrow-bold.woff2';
import regular from '../fonts/arimo-narrow/arimo-narrow-regular.woff2';

/** The free font with the letter widths of Arial Narrow. */
export const arimoNarrow: readonly FontFace[] = [
  { family: 'Arimo Narrow', standsInFor: 'Arial Narrow', weight: 400, woff2: regular },
  { family: 'Arimo Narrow', standsInFor: 'Arial Narrow', weight: 700, woff2: bold },
];
