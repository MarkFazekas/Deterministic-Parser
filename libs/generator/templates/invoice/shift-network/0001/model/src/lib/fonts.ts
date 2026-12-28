import type { FontFace } from '@generator/shared';

import bold from '../fonts/measured-sans/measured-sans-bold.woff2';
import regular from '../fonts/measured-sans/measured-sans-regular.woff2';

/** A free font with the letter widths of Tahoma, which the styles name first. */
export const measuredSans: readonly FontFace[] = [
  { family: 'Measured Sans', standsInFor: 'Tahoma', weight: 400, woff2: regular },
  { family: 'Measured Sans', standsInFor: 'Tahoma', weight: 700, woff2: bold },
];
