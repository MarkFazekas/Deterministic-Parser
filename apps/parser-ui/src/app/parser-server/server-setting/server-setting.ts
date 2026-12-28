import { ChangeDetectionStrategy, Component, computed, inject, type OnInit, signal } from '@angular/core';
import { MatButton } from '@angular/material/button';

import { ParserServer, type ServerStatus } from '../parser-server';

const messages: Readonly<Record<ServerStatus, string>> = {
  none: '',
  checking: 'Checking whether the server answers…',
  available: 'Connected.',
  unreachable:
    'This server cannot be reached. Check that it runs, that it allows this page, and that your browser allows this ' +
    'page to reach it. Then connect again.',
};

/** Lets the user enter, change and remove the address of the parser service. */
@Component({
  selector: 'parser-server-setting',
  imports: [MatButton],
  templateUrl: './server-setting.html',
  styleUrl: './server-setting.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ServerSetting implements OnInit {
  protected readonly server = inject(ParserServer);

  private readonly isMistyped = signal(false);

  protected readonly isProblem = computed(() => this.isMistyped() || this.server.status() === 'unreachable');
  protected readonly message = computed(() =>
    this.isMistyped() ? 'This is not an address such as http://localhost:4281.' : messages[this.server.status()],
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
