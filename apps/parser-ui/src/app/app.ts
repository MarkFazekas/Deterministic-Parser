import { ChangeDetectionStrategy, Component } from '@angular/core';

import { ParsePanel } from './parse-panel/parse-panel';
import { ServerSetting } from './parser-server/server-setting/server-setting';

/** The whole page. */
@Component({
  selector: 'parser-root',
  imports: [ParsePanel, ServerSetting],
  templateUrl: './app.html',
  styleUrl: './app.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class App {}
