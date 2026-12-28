import type { unpublishedTemplates } from '@generator/core/unpublished-templates';

import type { FormLoader, TemplatePages } from './offered-template';

/** Whether this build runs on the user's own machine only. The build replaces it by its value; see `project.json`. */
declare const isLocalUi: boolean;

/** The forms that must not be published. Without the condition around it, the build would contain what it imports. */
const localPages: TemplatePages = isLocalUi
  ? ({
      'transaction-statement/card-payment/0001': async () => {
        const library = await import('@generator/transaction-statement-card-payment-0001-page');
        return library.cardPaymentForm;
      },
    } satisfies Record<(typeof unpublishedTemplates)[number], FormLoader>)
  : {};

/**
 * The form of each template version, by `document-type/name/version`, in the order of the picker. Import it dynamically:
 * the form brings the model of its template, which nobody else should download.
 */
export const templatePages: TemplatePages = {
  'invoice/wise-web/0001': async () => {
    const library = await import('@generator/invoice-wise-web-0001-page');
    return library.wiseWebForm;
  },
  'invoice/wise-classic/0001': async () => {
    const library = await import('@generator/invoice-wise-classic-0001-page');
    return library.wiseClassicForm;
  },
  'invoice/stripe/0001': async () => {
    const library = await import('@generator/invoice-stripe-0001-page');
    return library.stripe0001Form;
  },
  'invoice/stripe/0002': async () => {
    const library = await import('@generator/invoice-stripe-0002-page');
    return library.stripe0002Form;
  },
  'invoice/stripe/0003': async () => {
    const library = await import('@generator/invoice-stripe-0003-page');
    return library.stripe0003Form;
  },
  'invoice/elopage/0001': async () => {
    const library = await import('@generator/invoice-elopage-0001-page');
    return library.elopageForm;
  },
  'invoice/exotic-india/0001': async () => {
    const library = await import('@generator/invoice-exotic-india-0001-page');
    return library.exoticIndiaForm;
  },
  'invoice/digistore24/0001': async () => {
    const library = await import('@generator/invoice-digistore24-0001-page');
    return library.digistore24Form;
  },
  'invoice/teachable/0001': async () => {
    const library = await import('@generator/invoice-teachable-0001-page');
    return library.teachableForm;
  },
  'invoice/hotmart/0001': async () => {
    const library = await import('@generator/invoice-hotmart-0001-page');
    return library.hotmartForm;
  },
  'invoice/shift-network/0001': async () => {
    const library = await import('@generator/invoice-shift-network-0001-page');
    return library.shiftNetworkForm;
  },
  ...localPages,
};
