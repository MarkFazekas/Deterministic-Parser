import type { FontFace } from '@generator/shared';
import { arimo } from '@generator/shared/arimo';

import underscore from '../fonts/cousine/cousine-underscore.woff2';

/** Arimo for every text, and Cousine for the line of underscores below the table header. */
export const fonts: readonly FontFace[] = [...arimo, { family: 'Cousine', weight: 400, woff2: underscore }];
