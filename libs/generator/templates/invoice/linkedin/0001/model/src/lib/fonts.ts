import type { FontFace } from '@generator/shared';

import bold from '../fonts/measured-geometric/measured-geometric-bold.woff2';
import regular from '../fonts/measured-geometric/measured-geometric-regular.woff2';
import semibold from '../fonts/measured-geometric/measured-geometric-semibold.woff2';

/** A free font with the letter widths of the original's. The bold one has the widths of the regular one. */
export const measuredGeometric: readonly FontFace[] = [
  { family: 'Measured Geometric', weight: 400, woff2: regular },
  { family: 'Measured Geometric', weight: 600, woff2: semibold },
  { family: 'Measured Geometric', weight: 700, woff2: bold },
];
