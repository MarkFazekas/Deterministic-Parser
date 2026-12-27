import { mergeConfig } from 'vitest/config';

import base from '../../../../../../../vitest.base.mts';

export default mergeConfig(base, {
  root: import.meta.dirname,
  test: { name: 'transaction-statement-card-payment-0001-model' },
});
