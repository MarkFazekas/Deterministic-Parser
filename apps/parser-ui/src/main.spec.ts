import { expect, it, vi } from 'vitest';

it('starts the application in the element of the page', async () => {
  const root = document.createElement('parser-root');
  document.body.append(root);

  await import('./main');

  await vi.waitFor(() => {
    expect(root.querySelector('h1')?.textContent).toBe('PDF Parser');
  });
});
