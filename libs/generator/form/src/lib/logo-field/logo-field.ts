import { LiveAnnouncer } from '@angular/cdk/a11y';
import { ChangeDetectionStrategy, Component, computed, inject, input, signal } from '@angular/core';
import type { FieldTree } from '@angular/forms/signals';
import { MatButton } from '@angular/material/button';

import { readLogo } from './read-logo';

/** Chooses, replaces and removes the logo or another image. A file that cannot be used leaves the current one alone. */
@Component({
  selector: 'gen-logo-field',
  imports: [MatButton],
  templateUrl: './logo-field.html',
  styleUrl: './logo-field.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class LogoField {
  private readonly announcer = inject(LiveAnnouncer);

  readonly field = input.required<FieldTree<string>>();
  /** What the image is, as in the middle of a sentence. */
  readonly name = input('logo');
  /** Where the image prints. */
  readonly hint = input('');

  protected readonly label = computed(() => `${this.name().charAt(0).toUpperCase()}${this.name().slice(1)}`);
  protected readonly logo = computed(() => this.field()().value());
  protected readonly problem = signal<string | undefined>(undefined);

  protected async choose(picker: HTMLInputElement): Promise<void> {
    const [file] = picker.files ?? [];
    if (!file) {
      return;
    }
    const { logo = '', problem } = await readLogo(file);
    // Otherwise the browser would not report the same file again.
    picker.value = '';
    this.problem.set(problem && `${file.name}: ${problem}`);
    if (problem !== undefined) {
      return;
    }
    this.field()().value.set(logo);
    await this.announcer.announce(`${this.label()} chosen`);
  }

  protected async remove(chooseButton: MatButton): Promise<void> {
    this.field()().value.set('');
    this.problem.set(undefined);
    // The button that had the focus disappears.
    chooseButton.focus();
    await this.announcer.announce(`${this.label()} removed`);
  }
}
