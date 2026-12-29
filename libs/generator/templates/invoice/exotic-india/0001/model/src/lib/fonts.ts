import type { FontFace } from '@generator/shared';
import { openSans, openSansSemiBold } from '@generator/shared/open-sans';

import title from '../fonts/title/title-bold.woff2';

/** The fonts of the original. They are free, so they stand in for no other font. */
export const fonts: readonly FontFace[] = [
  ...openSans,
  openSansSemiBold,
  { family: 'Invoice Title', weight: 700, woff2: title },
];
