import { ESLintUtils, type TSESLint, type TSESTree } from '@typescript-eslint/utils';

/** Creates a rule whose documentation is its source file. */
export const createRule = ESLintUtils.RuleCreator(
  (name) => `https://github.com/MarkFazekas/Deterministic-Parser/blob/main/tools/src/rules/${name}.ts`,
);

/** What a rule that limits a number is made of. */
export interface LimitRule {
  readonly name: string;
  readonly description: string;
  /** What is counted, for the message. */
  readonly counted: string;
  /** The limit when the configuration gives none. */
  readonly max: number;
  /** Returns the listeners, which pass each count to `check`. */
  readonly listen: (
    check: (node: TSESTree.Node, count: number) => void,
    sourceCode: Readonly<TSESLint.SourceCode>,
  ) => TSESLint.RuleListener;
}

/** Creates a rule that reports a node when its count is above the option `max`. */
export function createLimitRule({ name, description, counted, max: defaultMax, listen }: LimitRule): LimitRuleModule {
  return createRule<[{ max: number }], 'tooMany'>({
    name,
    meta: {
      type: 'suggestion',
      docs: { description },
      schema: [
        {
          type: 'object',
          properties: { max: { type: 'integer', minimum: 1 } },
          required: ['max'],
          additionalProperties: false,
        },
      ],
      messages: { tooMany: `{{count}} ${counted}, the maximum is {{max}}.` },
      defaultOptions: [{ max: defaultMax }],
    },
    create(context) {
      const [{ max }] = context.options;
      return listen((node, count) => {
        if (count > max) {
          context.report({ node, messageId: 'tooMany', data: { count, max } });
        }
      }, context.sourceCode);
    },
  });
}

type LimitRuleModule = TSESLint.RuleModule<'tooMany', [{ max: number }]>;
