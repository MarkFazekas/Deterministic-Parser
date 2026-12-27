import { ASTUtils, ESLintUtils } from '@typescript-eslint/utils';
import ts from 'typescript';

import { createRule } from './create-rule.ts';

const formatters = new Set(['toFixed', 'toPrecision', 'toExponential']);

/** Bans formatting native numbers, which rounds in binary; a decimal library may have methods of the same name. */
export const noNativeNumberFormatting = createRule({
  name: 'no-native-number-formatting',
  meta: {
    type: 'problem',
    docs: { description: 'Bans toFixed, toPrecision and toExponential on native numbers.' },
    schema: [],
    messages: { native: '{{method}} rounds a native number in binary. Use the decimal library.' },
  },
  create(context) {
    const services = ESLintUtils.getParserServices(context);
    const checker = services.program.getTypeChecker();
    return {
      MemberExpression(node) {
        const method = ASTUtils.getPropertyName(node, context.sourceCode.getScope(node));
        if (method === null || !formatters.has(method)) {
          return;
        }
        const type = services.getTypeAtLocation(node.object);
        const constraint = checker.getBaseConstraintOfType(type) ?? type;
        const parts = constraint.isUnion() ? constraint.types : [constraint];
        if (parts.some(({ flags }) => (flags & ts.TypeFlags.NumberLike) !== 0)) {
          context.report({ node, messageId: 'native', data: { method } });
        }
      },
    };
  },
});
