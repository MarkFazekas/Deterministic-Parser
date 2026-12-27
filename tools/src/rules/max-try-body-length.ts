import { createLimitRule } from './create-rule.ts';

/** A try block should hold only the call that can fail (wemake WPS229). */
export const maxTryBodyLength = createLimitRule({
  name: 'max-try-body-length',
  description: 'Limits the statements in a try block.',
  counted: 'statements in one try block',
  max: 2,
  listen: (check) => ({
    TryStatement({ block }) {
      check(block, block.body.length);
    },
  }),
});
