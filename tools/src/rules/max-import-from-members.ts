import { AST_NODE_TYPES } from '@typescript-eslint/utils';

import { createLimitRule } from './create-rule.ts';

/** Many names from one module hint at a missing abstraction (wemake WPS235). */
export const maxImportFromMembers = createLimitRule({
  name: 'max-import-from-members',
  description: 'Limits the names imported from one module.',
  counted: 'names imported from one module',
  max: 15,
  listen: (check) => ({
    ImportDeclaration(node) {
      check(node, node.specifiers.filter(({ type }) => type === AST_NODE_TYPES.ImportSpecifier).length);
    },
  }),
});
