import bold from '../fonts/open-sans/open-sans-bold.woff2';
import regular from '../fonts/open-sans/open-sans-regular.woff2';
import semiBold from '../fonts/open-sans/open-sans-semibold.woff2';
import type { FontFace } from './template';

/** Open Sans in its regular and bold weights. It is free, so it stands in for no other font. */
export const openSans: readonly FontFace[] = [
  { family: 'Open Sans', weight: 400, woff2: regular },
  { family: 'Open Sans', weight: 700, woff2: bold },
];

/** The weight between them, for a template that needs it too. */
export const openSansSemiBold: FontFace = { family: 'Open Sans', weight: 600, woff2: semiBold };
