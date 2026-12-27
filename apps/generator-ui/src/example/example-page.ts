import { ChangeDetectionStrategy, Component } from '@angular/core';

/** Stands in for the page of a template in the tests of the shell. */
@Component({
  selector: 'gen-example-page',
  templateUrl: './example-page.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ExamplePage {}
