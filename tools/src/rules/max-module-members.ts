import { AST_NODE_TYPES, type TSESTree } from '@typescript-eslint/utils';

import { createLimitRule } from './create-rule.ts';

const members: ReadonlySet<AST_NODE_TYPES | undefined> = new Set([
  AST_NODE_TYPES.ArrowFunctionExpression,
  AST_NODE_TYPES.ClassDeclaration,
  AST_NODE_TYPES.FunctionDeclaration,
  AST_NODE_TYPES.FunctionExpression,
]);

/** Counts functions and classes, also when they are exported or assigned to a constant (wemake WPS202). */
export const maxModuleMembers = createLimitRule({
  name: 'max-module-members',
  description: 'Limits the functions and classes at the top level of a module.',
  counted: 'functions and classes in one module',
  max: 20,
  listen: (check) => ({
    Program(node) {
      check(node, node.body.filter((statement) => isMember(statement)).length);
    },
  }),
});

function isMember(statement: TSESTree.ProgramStatement): boolean {
  const isExport =
    statement.type === AST_NODE_TYPES.ExportNamedDeclaration ||
    statement.type === AST_NODE_TYPES.ExportDefaultDeclaration;
  const declaration = isExport ? statement.declaration : statement;
  return declaration?.type === AST_NODE_TYPES.VariableDeclaration
    ? declaration.declarations.some(({ init }) => members.has(init?.type))
    : members.has(declaration?.type);
}
