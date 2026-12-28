import type { Page } from '@playwright/test';

import { item } from './form-parts';
import { expect, test } from './test';

/** A focused control and how its focus shows. */
interface Stop {
  readonly name: string;
  readonly mark: string;
}

/** Describes the focused control, or returns nothing after the last control of the page. */
async function describeFocus(page: Page): Promise<Stop | undefined> {
  const control = page.locator(':focus');
  return (await control.count()) === 0
    ? undefined
    : { name: await control.evaluate(readName), mark: await control.evaluate(readMark) };
}

function readName(control: Element): string {
  const label = 'labels' in control ? (control as HTMLInputElement).labels?.[0]?.textContent : undefined;
  return (control.ariaLabel ?? label ?? control.textContent).trim();
}

/** A text field has a thicker border instead of an outline, and the real checkbox is invisible below the drawn one. */
function readMark(control: Element): string {
  const border = control.closest('mat-form-field')?.querySelector('.mdc-notched-outline__trailing');
  const drawn = getComputedStyle(border ?? control.closest('.mdc-checkbox') ?? control);
  const mark = border
    ? [drawn.borderTopStyle, drawn.borderTopWidth, drawn.borderTopColor]
    : [drawn.outlineStyle, drawn.outlineWidth, drawn.outlineColor];
  return mark.join(' ');
}

/** The colour of the marks, as the browser writes it. */
function readFocusColor(page: Page): Promise<string> {
  return page.evaluate(() => {
    const sample = document.createElement('span');
    sample.style.color = 'var(--mat-sys-primary)';
    document.body.append(sample);
    const { color } = getComputedStyle(sample);
    sample.remove();
    return color;
  });
}

/** Presses Tab from the first control to the last, and describes the focus of each. */
async function tabThrough(page: Page): Promise<Stop[]> {
  await page.getByRole('link', { name: 'Document Generator' }).focus();
  const stops: Stop[] = [];
  for (let stop = await describeFocus(page); stop; stop = await describeFocus(page)) {
    stops.push(stop);
    await page.keyboard.press('Tab');
  }
  return stops;
}

// Axe does not notice a control whose focus nobody can see.
for (const colorScheme of ['light', 'dark'] as const) {
  test(`shows the focus on every control of the start page and of a form in the ${colorScheme} colours`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme, reducedMotion: 'reduce' });
    await page.goto('./');
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Choose a template');
    const color = await readFocusColor(page);
    const isUnclear = ({ mark }: Stop): boolean => ![`solid 3px ${color}`, `solid 2px ${color}`].includes(mark);

    const start = await tabThrough(page);
    expect(start.filter((stop) => isUnclear(stop))).toStrictEqual([]);
    expect(start.map(({ name }) => name)).toStrictEqual(expect.arrayContaining(['Connect', 'Load a file']));

    await page.getByRole('link', { name: 'Wise Classic / 0001' }).press('Enter');
    // The page moves the focus to its heading, and later to a new item, once each is on the screen. A Tab before that would
    // go on from the wrong place.
    await expect(page.getByRole('heading', { level: 1, name: 'Wise Classic invoice' })).toBeFocused();
    // Only one of several items can move.
    await page.getByRole('button', { name: 'Add item' }).press('Enter');
    await expect(item(page, 2).getByLabel('Description')).toBeFocused();
    const form = await tabThrough(page);
    expect(form.filter((stop) => isUnclear(stop))).toStrictEqual([]);
    expect(form.map(({ name }) => name)).toStrictEqual(
      expect.arrayContaining(['Move item 1', 'Remove item 1', 'Print the Wise banner', 'Print or save as PDF']),
    );

    await page.getByRole('button', { name: 'Move item 1', exact: true }).press('Enter');
    await expect(page.getByRole('menuitem', { name: 'Move up' })).toBeVisible();
    await page.keyboard.press('ArrowDown');
    await expect(page.getByRole('menuitem', { name: 'Move down' })).toBeFocused();
    expect(await describeFocus(page)).toStrictEqual({ name: 'Move down', mark: `solid 3px ${color}` });
  });
}
