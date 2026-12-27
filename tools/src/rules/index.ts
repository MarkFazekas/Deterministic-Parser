import type { ESLint } from 'eslint';

import { maxImportFromMembers } from './max-import-from-members.ts';
import { maxLocalVariables } from './max-local-variables.ts';
import { maxMethods } from './max-methods.ts';
import { maxModuleMembers } from './max-module-members.ts';
import { maxTryBodyLength } from './max-try-body-length.ts';
import { noNativeNumberFormatting } from './no-native-number-formatting.ts';
import { requireSuppressionReason } from './require-suppression-reason.ts';

/** The rules of this workspace that no plugin has, as the ESLint plugin `workspace`. */
export const workspacePlugin = {
  rules: {
    'max-import-from-members': maxImportFromMembers,
    'max-local-variables': maxLocalVariables,
    'max-methods': maxMethods,
    'max-module-members': maxModuleMembers,
    'max-try-body-length': maxTryBodyLength,
    'no-native-number-formatting': noNativeNumberFormatting,
    'require-suppression-reason': requireSuppressionReason,
  },
  // The two packages describe the same rule object with types that do not match.
} as unknown as ESLint.Plugin;
