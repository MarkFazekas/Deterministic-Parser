import { AST_NODE_TYPES } from '@typescript-eslint/utils';

import { createLimitRule } from './create-rule.ts';

/** Accessors and the constructor do not count (wemake WPS214). */
export const maxMethods = createLimitRule({
  name: 'max-methods',
  description: 'Limits the methods of a class.',
  counted: 'methods in one class',
  max: 10,
  listen: (check) => ({
    ClassBody(node) {
      const methods = node.body.filter(
        (member) => member.type === AST_NODE_TYPES.MethodDefinition && member.kind === 'method',
      );
      check(node, methods.length);
    },
  }),
});
