/**
 * The template versions whose pages only a locally run UI has. The published build contains nothing of them, so that a
 * public page does not make payment confirmations. A browser test compares the built files with this list.
 */
export const unpublishedTemplates = ['transaction-statement/card-payment/0001'] as const;
