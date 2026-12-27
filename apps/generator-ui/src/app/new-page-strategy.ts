import { Service } from '@angular/core';
import { type ActivatedRouteSnapshot, BaseRouteReuseStrategy } from '@angular/router';

/**
 * Creates a new page for every navigation to a route that always runs its guards, also when it is already open. So a
 * loaded file never meets what the user did in the form before.
 */
@Service()
export class NewPageStrategy extends BaseRouteReuseStrategy {
  /** Tells whether the open page stays. */
  override shouldReuseRoute(future: ActivatedRouteSnapshot, current: ActivatedRouteSnapshot): boolean {
    return super.shouldReuseRoute(future, current) && future.routeConfig?.runGuardsAndResolvers !== 'always';
  }
}
