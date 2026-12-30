import type { FontFace } from '@generator/shared';

import bold from '../fonts/measured-friendly/measured-friendly-bold.woff2';
import regular from '../fonts/measured-friendly/measured-friendly-regular.woff2';
import semibold from '../fonts/measured-friendly/measured-friendly-semibold.woff2';

const family = 'Measured Friendly';

/** A free font with the letter widths of the original's, whose three weights are called light, regular and bold. */
export const measuredFriendly: readonly FontFace[] = [
  { family, weight: 400, woff2: regular },
  { family, weight: 600, woff2: semibold },
  { family, weight: 700, woff2: bold },
];
