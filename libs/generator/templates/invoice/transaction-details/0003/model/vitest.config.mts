import { mergeConfig } from 'vitest/config';

import base from '../../../../../../../vitest.base.mts';

export default mergeConfig(base, {
  root: import.meta.dirname,
  test: { name: 'invoice-transaction-details-0003-model' },
});
