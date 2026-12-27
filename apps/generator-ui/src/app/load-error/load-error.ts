import { Location } from '@angular/common';
import { ChangeDetectionStrategy, Component, DOCUMENT, inject, input } from '@angular/core';
import { MatButton } from '@angular/material/button';

/** Tells that a part of the application could not be downloaded, for example because a newer version replaced it. */
@Component({
  selector: 'gen-load-error',
  imports: [MatButton],
  templateUrl: './load-error.html',
  styleUrl: './load-error.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class LoadError {
  private readonly document = inject(DOCUMENT);
  private readonly location = inject(Location);

  /** Address of the page that could not be loaded. */
  readonly url = input.required<string>();

  protected reload(): void {
    // The router has returned to the address before the failure.
    this.location.go(this.url());
    this.document.location.reload();
  }
}
