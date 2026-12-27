import { createRule } from './create-rule.ts';

const suppression = /^[\s*]*(?:(?:v8|c8|istanbul) ignore|prettier-ignore|cspell:\s*(?:disable|ignore)|gitleaks:allow)/i;
const reason = /\s--\s+(?:@preserve\s+)?\w/;

/** Covers the tools that cannot require a reason themselves; ESLint and TypeScript comments have their own rules. */
export const requireSuppressionReason = createRule({
  name: 'require-suppression-reason',
  meta: {
    type: 'suggestion',
    docs: { description: 'Requires a reason after `--` in coverage, Prettier, spelling and secret scan suppressions.' },
    schema: [],
    messages: { missing: 'State the reason: `<suppression> -- <reason>`.' },
  },
  create(context) {
    return {
      Program() {
        for (const { loc, value: text } of context.sourceCode.getAllComments()) {
          if (suppression.test(text) && !reason.test(text)) {
            context.report({ loc, messageId: 'missing' });
          }
        }
      },
    };
  },
});
