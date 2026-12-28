# Inter

Version 3.19 from [rsms/inter](https://github.com/rsms/inter/releases/tag/v3.19), under the SIL Open Font License in [OFL.txt](OFL.txt). Stripe prints its documents in Inter 3. Inter 4 has other letter shapes and widths.

The files hold Latin, Greek, Cyrillic, punctuation, currency signs and common symbols, with kerning and without hinting. That is about 70 kB for each of the three weights.

They leave out the contextual shapes (`calt`), which lift a hyphen or bracket beside capitals and digits by less than a point. In the originals such a character has no Unicode value, so it cannot be read from the PDF.

To make the files again from `Inter Hinted for Windows/Desktop` of the release with [fonttools](https://github.com/fonttools/fonttools) and brotli, for `Regular`, `Medium` and `SemiBold`:

```sh
pyftsubset Inter-Regular.ttf --flavor=woff2 --output-file=inter-regular.woff2 \
  --unicodes="U+0020-007E,U+00A0-024F,U+0259,U+02B0-052F,U+1E00-1FFF,U+2000-20CF,U+2100-214F,U+2190-2195,U+2200-22FF,U+25A0-25FF" \
  --layout-features=ccmp,kern,locl,mark,mkmk --no-hinting --name-IDs="*"
```

<!-- cspell:ignore calt ccmp fonttools kern locl mkmk pyftsubset rsms unicodes -- names of tools and font features -->
