import { ChangeDetectionStrategy, Component, computed, inject, type OnInit, signal } from '@angular/core';
import { MatButton } from '@angular/material/button';

import { RenderServer, type ServerStatus } from '../render-server';

const messages: Readonly<Record<ServerStatus, string>> = {
  none: '',
  checking: 'Checking whether the server answers…',
  available: 'Connected. Every form now has the button “Download the PDF”.',
  unreachable:
    'This server cannot be reached. Check that it runs and that your browser allows this page to reach it, then connect ' +
    'again. Printing still works.',
};

/** Lets the user enter, change and remove the address of a render server. */
@Component({
  selector: 'gen-server-setting',
  imports: [MatButton],
  templateUrl: './server-setting.html',
  styleUrl: './server-setting.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ServerSetting implements OnInit {
  protected readonly server = inject(RenderServer);

  private readonly isMistyped = signal(false);

  protected readonly isProblem = computed(() => this.isMistyped() || this.server.status() === 'unreachable');
  protected readonly message = computed(() =>
    this.isMistyped() ? 'This is not an address such as http://localhost:4280.' : messages[this.server.status()],
  );

  /** Looks for a server that was entered before. */
  ngOnInit(): void {
    void this.server.check();
  }

  protected connect(submission: Event, text: string): void {
    submission.preventDefault();
    if (text.trim() === '') {
      this.server.remove();
      this.isMistyped.set(false);
      return;
    }
    this.isMistyped.set(!this.server.enter(text));
  }

  protected remove(field: HTMLInputElement): void {
    this.server.remove();
    this.isMistyped.set(false);
    // Also what was typed since; the button is about to disappear.
    field.value = '';
    field.focus();
  }
}
