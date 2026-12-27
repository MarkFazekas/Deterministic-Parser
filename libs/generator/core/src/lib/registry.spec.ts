import { describe, expect, it } from 'vitest';

import { listTemplates } from '../index';

describe('listTemplates', () => {
  it('is empty until the first template is added', () => {
    expect(listTemplates()).toStrictEqual([]);
  });
});
