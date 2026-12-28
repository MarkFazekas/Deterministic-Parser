import { LiveAnnouncer } from '@angular/cdk/a11y';
import { afterNextRender, ChangeDetectionStrategy, Component, inject, Injector, input } from '@angular/core';
import type { FieldTree } from '@angular/forms/signals';
import { MatButton, MatIconButton } from '@angular/material/button';
import { InputField } from '@generator/form';

import { labels } from '../labels';
import type { ContactData } from '../statement-data';

/** The ways to reach the bank. Every row is printed, so a new form has none. */
@Component({
  selector: 'gen-contacts-editor',
  imports: [InputField, MatButton, MatIconButton],
  templateUrl: './contacts-editor.html',
  styleUrl: './contacts-editor.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ContactsEditor {
  private readonly announcer = inject(LiveAnnouncer);
  private readonly injector = inject(Injector);

  readonly contacts = input.required<FieldTree<readonly ContactData[]>>();

  protected readonly labels = labels;

  protected add(): void {
    this.contacts()().value.update((contacts) => [...contacts, { title: '', detail: '' }]);
    const count = this.contacts().length;
    this.afterRender(() => {
      this.contacts()[count - 1]?.title().focusBoundControl();
    });
    void this.announcer.announce(`Contact ${String(count)} added`);
  }

  protected remove(index: number, lastButton: MatButton): void {
    this.contacts()().value.update((contacts) => contacts.toSpliced(index, 1));
    this.afterRender(() => {
      const next = this.contacts()[Math.min(index, this.contacts().length - 1)];
      if (next === undefined) {
        lastButton.focus();
      } else {
        next.title().focusBoundControl();
      }
    });
    void this.announcer.announce(`Contact ${String(index + 1)} removed`);
  }

  private afterRender(callback: () => void): void {
    afterNextRender({ write: callback }, { injector: this.injector });
  }
}
