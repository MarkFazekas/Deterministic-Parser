# Cousine

Prints the line below the table header, which the original makes of 91 underscores in Courier. [Cousine](https://github.com/googlefonts/cousine) is as wide as Courier, under the SIL Open Font License in [OFL.txt](OFL.txt), which reserves no font name.

The file is `cousine-latin-400-normal.woff2` of [`@fontsource/cousine`](https://www.npmjs.com/package/@fontsource/cousine) 6.0.1 with nothing but the underscore. To make it again with [fonttools](https://github.com/fonttools/fonttools) and brotli:

```sh
pyftsubset cousine-latin-400-normal.woff2 --output-file=cousine-underscore.woff2 \
  --unicodes=U+005F --flavor=woff2 --layout-features= --no-hinting --name-IDs="*"
```

<!-- cspell:ignore fonttools pyftsubset unicodes -- names of tools and options -->
