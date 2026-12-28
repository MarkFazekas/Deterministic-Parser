/** Where the tests find the UI as a user runs it locally, with the templates that the published one leaves out. */
export const localUi = `http://127.0.0.1:${process.env['LOCAL_UI_PORT'] ?? ''}/`;
