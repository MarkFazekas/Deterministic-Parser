import { ApplicationRef, type Type } from '@angular/core';
import { type ComponentFixture, TestBed } from '@angular/core/testing';

/** The smallest PNG file in Base64: one transparent pixel. */
export const pixel = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==';

/** A form in the page of a unit test, used by the names that a user sees. */
export class OpenForm<Form> {
  private fixture: ComponentFixture<Form> | undefined;

  /** Takes the page of a template, which `open` shows. */
  constructor(private readonly component: Type<Form>) {}

  /** Shows a new form instead of that of the test before. */
  async open(): Promise<void> {
    this.fixture = TestBed.createComponent(this.component);
    document.body.replaceChildren(this.element);
    await this.settle();
  }

  /** The component itself, as the shell uses it. */
  get instance(): Form {
    return this.opened().componentInstance;
  }

  /** Everything that the user sees of the form. */
  get element(): HTMLElement {
    return this.opened().nativeElement as HTMLElement;
  }

  /** Waits until the form shows its last change. */
  settle(): Promise<void> {
    return TestBed.inject(ApplicationRef).whenStable();
  }

  /** The rows of the items. */
  rows(): HTMLElement[] {
    return [...this.element.querySelectorAll<HTMLElement>('[role="group"][aria-label^="Item"]')];
  }

  /** Finds a field by its label, in the form or in one item. */
  field(label: string, parent = this.element): HTMLInputElement {
    const labels = [...parent.querySelectorAll('label')];
    const id = labels.find(({ textContent }) => textContent.trim() === label)?.htmlFor;
    const fields = [...parent.querySelectorAll<HTMLInputElement>('input, textarea, select')];
    return find(fields, label, (field) => field.id === id);
  }

  /** Finds a button by its name, also in an open menu. */
  button(name: string): HTMLButtonElement {
    const buttons = [...document.querySelectorAll('button')];
    return find(buttons, name, (button) => (button.ariaLabel ?? button.textContent).trim() === name);
  }

  /** Types into a field and leaves it. */
  async type(field: HTMLInputElement, value: string): Promise<void> {
    field.focus();
    field.value = value;
    field.dispatchEvent(new Event('input'));
    field.blur();
    await this.settle();
  }

  /** Presses a button. */
  async click(name: string): Promise<void> {
    this.button(name).click();
    await this.settle();
  }

  private opened(): ComponentFixture<Form> {
    if (this.fixture === undefined) {
      throw new Error('Open the form first');
    }
    return this.fixture;
  }
}

function find<Found>(candidates: readonly Found[], name: string, isWanted: (candidate: Found) => boolean): Found {
  const found = candidates.find((candidate) => isWanted(candidate));
  if (found === undefined) {
    throw new Error(`Nothing is called "${name}"`);
  }
  return found;
}
