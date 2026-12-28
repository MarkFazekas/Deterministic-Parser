import medium from '../fonts/inter/inter-medium.woff2';
import regular from '../fonts/inter/inter-regular.woff2';
import semiBold from '../fonts/inter/inter-semibold.woff2';
import type { FontFace } from './template';

/** Inter 3 in the weights of the Stripe documents. It is free, so it stands in for no other font. */
export const inter: readonly FontFace[] = [
  { family: 'Inter', weight: 400, woff2: regular },
  { family: 'Inter', weight: 500, woff2: medium },
  { family: 'Inter', weight: 600, woff2: semiBold },
];
