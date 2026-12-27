import type { TSESTree } from '@typescript-eslint/utils';

import { createLimitRule } from './create-rule.ts';

/** Parameters do not count, and a nested function has its own limit (wemake WPS210). */
export const maxLocalVariables = createLimitRule({
  name: 'max-local-variables',
  description: 'Limits the local variables of a function.',
  counted: 'local variables in one function',
  max: 10,
  listen(check, sourceCode) {
    const counts: number[] = [];
    const enter = (): void => {
      counts.push(0);
    };
    const exit = (node: TSESTree.Node): void => {
      check(node, counts.pop() ?? 0);
    };
    return {
      FunctionDeclaration: enter,
      FunctionExpression: enter,
      ArrowFunctionExpression: enter,
      'FunctionDeclaration:exit': exit,
      'FunctionExpression:exit': exit,
      'ArrowFunctionExpression:exit': exit,
      VariableDeclarator(node) {
        const outer = counts.pop();
        if (outer !== undefined) {
          counts.push(outer + sourceCode.getDeclaredVariables(node).length);
        }
      },
    };
  },
});
