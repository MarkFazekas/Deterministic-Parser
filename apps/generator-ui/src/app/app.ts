import {
  afterNextRender,
  ChangeDetectionStrategy,
  Component,
  type ElementRef,
  inject,
  Injector,
  viewChild,
} from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { MatToolbar } from '@angular/material/toolbar';
import { NavigationError, NavigationStart, Router, RouterLink, RouterOutlet } from '@angular/router';
import { filter, map } from 'rxjs';

import { LoadError } from './load-error/load-error';

/** The frame around every page: product name, current page and disclaimer. */
@Component({
  selector: 'gen-root',
  imports: [LoadError, MatToolbar, RouterLink, RouterOutlet],
  templateUrl: './app.html',
  styleUrl: './app.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class App {
  private readonly router = inject(Router);
  private readonly injector = inject(Injector);
  private readonly main = viewChild.required<ElementRef<HTMLElement>>('main');

  protected readonly failedUrl = toSignal(
    this.router.events.pipe(
      filter((event) => event instanceof NavigationStart || event instanceof NavigationError),
      map((event) => (event instanceof NavigationError ? event.url : undefined)),
    ),
  );

  /** Moves the focus to the heading of a newly opened page, as a browser would start at the top of a new document. */
  protected focusHeading(): void {
    if (!this.router.navigated) {
      return; // The browser itself handles the first page.
    }
    afterNextRender(
      {
        write: () => {
          const heading = this.main().nativeElement.querySelector('h1');
          heading?.setAttribute('tabindex', '-1');
          heading?.focus();
        },
      },
      { injector: this.injector },
    );
  }
}
