import type { TemplatePages } from './offered-template';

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
  'invoice/alza/0001': async () => {
    const library = await import('@generator/invoice-alza-0001-page');
    return library.alzaForm;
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
  'invoice/dhl-duty/0001': async () => {
    const library = await import('@generator/invoice-dhl-duty-0001-page');
    return library.dhlDutyForm;
  },
  'invoice/hotmart/0001': async () => {
    const library = await import('@generator/invoice-hotmart-0001-page');
    return library.hotmartForm;
  },
  'invoice/shift-network/0001': async () => {
    const library = await import('@generator/invoice-shift-network-0001-page');
    return library.shiftNetworkForm;
  },
  'invoice/billsoft/0001': async () => {
    const library = await import('@generator/invoice-billsoft-0001-page');
    return library.billsoftForm;
  },
  'invoice/billzone/0001': async () => {
    const library = await import('@generator/invoice-billzone-0001-page');
    return library.billzoneForm;
  },
  'invoice/innvoice/0001': async () => {
    const library = await import('@generator/invoice-innvoice-0001-page');
    return library.innvoiceForm;
  },
  'invoice/libristo/0001': async () => {
    const library = await import('@generator/invoice-libristo-0001-page');
    return library.libristoForm;
  },
  'invoice/linkedin/0001': async () => {
    const library = await import('@generator/invoice-linkedin-0001-page');
    return library.linkedinForm;
  },
  'invoice/nav-online/0001': async () => {
    const library = await import('@generator/invoice-nav-online-0001-page');
    return library.navOnlineForm;
  },
  'invoice/netfone/0001': async () => {
    const library = await import('@generator/invoice-netfone-0001-page');
    return library.netfoneForm;
  },
  'invoice/postal-services/0001': async () => {
    const library = await import('@generator/invoice-postal-services-0001-page');
    return library.postalServicesForm;
  },
  'invoice/purchase-confirmed/0001': async () => {
    const library = await import('@generator/invoice-purchase-confirmed-0001-page');
    return library.purchaseConfirmedForm;
  },
  'invoice/rounded-table/0001': async () => {
    const library = await import('@generator/invoice-rounded-table-0001-page');
    return library.roundedTableForm;
  },
  'invoice/billingo/0001': async () => {
    const library = await import('@generator/invoice-billingo-0001-page');
    return library.billingoForm;
  },
  'invoice/billingo/0002': async () => {
    const library = await import('@generator/invoice-billingo-0002-page');
    return library.billingo0002Form;
  },
  'invoice/billingo/0003': async () => {
    const library = await import('@generator/invoice-billingo-0003-page');
    return library.billingo0003Form;
  },
  'invoice/szamlazz-hu/0001': async () => {
    const library = await import('@generator/invoice-szamlazz-hu-0001-page');
    return library.szamlazzHuForm;
  },
  'invoice/tensoft/0001': async () => {
    const library = await import('@generator/invoice-tensoft-0001-page');
    return library.tensoftForm;
  },
  'invoice/terms-and-notes/0001': async () => {
    const library = await import('@generator/invoice-terms-and-notes-0001-page');
    return library.termsAndNotesForm;
  },
  'invoice/thrivecart/0001': async () => {
    const library = await import('@generator/invoice-thrivecart-0001-page');
    return library.thrivecartForm;
  },
  'invoice/transaction-details/0001': async () => {
    const library = await import('@generator/invoice-transaction-details-0001-page');
    return library.transactionDetailsForm;
  },
  'invoice/transaction-details/0002': async () => {
    const library = await import('@generator/invoice-transaction-details-0002-page');
    return library.transactionDetails0002Form;
  },
  'invoice/transaction-details/0003': async () => {
    const library = await import('@generator/invoice-transaction-details-0003-page');
    return library.transactionDetails0003Form;
  },
  'invoice/woocommerce/0001': async () => {
    const library = await import('@generator/invoice-woocommerce-0001-page');
    return library.woocommerceForm;
  },
  'invoice/yettel/0001': async () => {
    const library = await import('@generator/invoice-yettel-0001-page');
    return library.yettelForm;
  },
  'transaction-statement/card-payment/0001': async () => {
    const library = await import('@generator/transaction-statement-card-payment-0001-page');
    return library.cardPaymentForm;
  },
};
