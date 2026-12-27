// @ts-check
import { filesOf, readProjects } from './tools/src/projects.ts';

const templateStyles = filesOf(readProjects(import.meta.dirname), ['model'], '{css,scss}');

/** @type {import('stylelint').Config} */
export default {
  extends: ['stylelint-config-standard-scss', 'stylelint-config-recess-order'],
  plugins: ['stylelint-declaration-strict-value'],
  reportDescriptionlessDisables: true,
  reportInvalidScopeDisables: true,
  reportNeedlessDisables: true,
  reportUnscopedDisables: true,
  rules: {
    'at-rule-disallowed-list': ['import'],
    'color-named': 'never',
    'color-no-hex': true,
    'declaration-no-important': true,
    'function-disallowed-list': [/^(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)$/, /gradient$/],
    'max-nesting-depth': [3, { ignore: ['pseudo-classes'] }],
    'scale-unlimited/declaration-strict-value': [
      ['/color$/', 'fill', 'stroke', 'z-index', 'font', 'font-family', 'border-radius', 'box-shadow'],
      { ignoreValues: ['currentColor', 'inherit', 'initial', 'unset', 'transparent', 'none', '0'] },
    ],
    'selector-max-compound-selectors': 3,
    'selector-max-id': 0,
    'selector-no-qualifying-type': true,
    'selector-pseudo-element-disallowed-list': ['ng-deep'],
  },
  overrides: [
    // An invoice template copies the colours of its original and loads nothing.
    ...(templateStyles.length > 0
      ? [
          {
            files: templateStyles,
            rules: {
              'color-no-hex': null,
              'declaration-no-important': null,
              'declaration-property-value-disallowed-list': {
                '/.*/': [/url\((?!\s*["']?data:)/i, /\b(?:image-set|src)\(/i],
              },
              'function-disallowed-list': null,
              'scale-unlimited/declaration-strict-value': null,
            },
          },
        ]
      : []),
  ],
};
