# Open Sans

The font of Exotic India and WooCommerce. Version 3.003 from [google/fonts](https://github.com/google/fonts/tree/main/ofl/opensans), under the SIL Open Font License in [OFL.txt](OFL.txt), which reserves no font name, so a reduced file may keep the name.

The files are the weights 400, 600 and 700 of the variable font, in normal width. They hold Latin, Greek, Cyrillic, punctuation, currency signs and common symbols, without hinting. To make them again with [fonttools](https://github.com/fonttools/fonttools) and brotli, for each weight:

```sh
fonttools varLib.instancer 'OpenSans[wdth,wght].ttf' wght=400 wdth=100 --update-name-table --output=OpenSans-400.ttf
pyftsubset OpenSans-400.ttf --flavor=woff2 --output-file=open-sans-regular.woff2 \
  --unicodes="U+0020-007E,U+00A0-024F,U+0259,U+02B0-052F,U+1E00-1FFF,U+2000-20CF,U+2100-214F,U+2190-2195,U+2200-22FF,U+25A0-25FF" \
  --layout-features=ccmp,kern,locl,mark,mkmk --no-hinting --name-IDs="*"
```

<!-- cspell:ignore ccmp fonttools instancer locl mkmk pyftsubset unicodes wdth wght -- names of tools and font features -->
