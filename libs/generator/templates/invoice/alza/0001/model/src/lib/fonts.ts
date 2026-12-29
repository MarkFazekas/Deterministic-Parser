import type { FontFace } from '@generator/shared';

import arimoBoldItalic from '../fonts/arimo/arimo-bold-italic.woff2';
import arimoItalic from '../fonts/arimo/arimo-italic.woff2';
import tinosRegular from '../fonts/tinos/tinos-regular.woff2';

/**
 * The slanted styles of Arimo, as families of their own under the full names of the originals, because the core knows
 * a font only by its family and weight.
 */
export const slantedArimo: readonly FontFace[] = [
  { family: 'Arimo Italic', standsInFor: 'Arial Italic', weight: 400, woff2: arimoItalic },
  { family: 'Arimo Bold Italic', standsInFor: 'Arial Bold Italic', weight: 400, woff2: arimoBoldItalic },
];

/** The free font with the letter widths of Times New Roman, for the note below the offers. */
export const tinos: FontFace = { family: 'Tinos', standsInFor: 'Times New Roman', weight: 400, woff2: tinosRegular };
