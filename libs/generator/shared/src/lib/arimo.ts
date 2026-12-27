import bold from '../fonts/arimo/arimo-bold.woff2';
import regular from '../fonts/arimo/arimo-regular.woff2';
import type { FontFace } from './template';

/** The free font with the letter widths of Arial, for templates that name Arial first and Arimo second. */
export const arimo: readonly FontFace[] = [
  { family: 'Arimo', standsInFor: 'Arial', weight: 400, woff2: regular },
  { family: 'Arimo', standsInFor: 'Arial', weight: 700, woff2: bold },
];
