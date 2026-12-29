import bold from '../fonts/dejavu-sans/dejavu-sans-bold.woff2';
import regular from '../fonts/dejavu-sans/dejavu-sans-regular.woff2';
import type { FontFace } from './template';

/** DejaVu Sans, in its regular and bold weights. It is free, so it stands in for no other font. */
export const dejaVuSans: readonly FontFace[] = [
  { family: 'DejaVu Sans', weight: 400, woff2: regular },
  { family: 'DejaVu Sans', weight: 700, woff2: bold },
];
