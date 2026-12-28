# Arimo

Stands in for Arial. Version 1.33 from [googlefonts/Arimo](https://github.com/googlefonts/Arimo), under the SIL Open Font License in [OFL.txt](OFL.txt).

Compared with Arial 7.07, Arimo and Liberation Sans 2.1.5 both have the same letter widths, regular and bold; Arimo differs only in rare characters, such as ƒ and ₪. Arimo was chosen because it has the currency signs that Liberation Sans lacks, such as ₹, ₺ and ₽, and because its licence reserves no font name, so a reduced file may keep the name.

The files hold Latin, Greek, Cyrillic, punctuation, currency signs and common symbols, without hinting. That is 71 kB each instead of 480 kB. They have kerning, because originals that a browser printed use it; a template whose original has none sets `font-kerning: none`. To make them again from the TTF files with [fonttools](https://github.com/fonttools/fonttools) and brotli:

```sh
pyftsubset Arimo-Regular.ttf --flavor=woff2 --output-file=arimo-regular.woff2 \
  --unicodes="U+0020-007E,U+00A0-024F,U+0259,U+02B0-052F,U+1E00-1FFF,U+2000-20CF,U+2100-214F,U+2190-2195,U+2200-22FF,U+25A0-25FF" \
  --layout-features=ccmp,kern,locl,mark,mkmk --no-hinting --name-IDs="*"
```

<!-- cspell:ignore ccmp fonttools googlefonts locl mkmk pyftsubset unicodes -- names of tools and font features -->
