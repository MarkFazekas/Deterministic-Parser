import { lacksReason } from '../suppressions.ts';
import { createRule } from './create-rule.ts';

/** Covers the tools that cannot require a reason themselves; ESLint and TypeScript comments have their own rules. */
export const requireSuppressionReason = createRule({
  name: 'require-suppression-reason',
  meta: {
    type: 'suggestion',
    docs: { description: 'Requires a reason for coverage, Prettier, spelling and secret scan suppressions.' },
    schema: [],
    messages: {
      missing: 'State the reason: after ` -- ` in the same line, for Prettier in a comment on the line above.',
    },
  },
  create(context) {
    const { lines } = context.sourceCode;
    return {
      Program() {
        for (const { loc } of context.sourceCode.getAllComments()) {
          const isUnexplained = lines
            .slice(loc.start.line - 1, loc.end.line)
            .some((line, index) => lacksReason(line, lines[loc.start.line + index - 2] ?? ''));
          if (isUnexplained) {
            context.report({ loc, messageId: 'missing' });
          }
        }
      },
    };
  },
});
