import type { FontFace } from '@generator/shared';

import bold from '../fonts/measured-grotesque/measured-grotesque-bold.woff2';
import regular from '../fonts/measured-grotesque/measured-grotesque-regular.woff2';

/**
 * A free font with the letter widths of the original's. The bold one is a family of its own, because the original
 * uses it only for the gross amount, and thickens the regular letters in its headings.
 */
export const measuredGrotesque: readonly FontFace[] = [
  { family: 'Measured Grotesque', weight: 400, woff2: regular },
  { family: 'Measured Grotesque Bold', weight: 700, woff2: bold },
];
