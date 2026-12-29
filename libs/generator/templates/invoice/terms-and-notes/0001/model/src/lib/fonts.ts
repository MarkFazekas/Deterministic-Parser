import type { FontFace } from '@generator/shared';

import regular from '../fonts/measured-franklin/measured-franklin.woff2';

/** A free font with the letter widths of the original's, which prints everything in one weight. */
export const measuredFranklin: readonly FontFace[] = [{ family: 'Measured Franklin', weight: 400, woff2: regular }];
