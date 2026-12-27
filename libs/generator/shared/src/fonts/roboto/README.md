# Roboto

Version 3.016 from [googlefonts/roboto-3-classic](https://github.com/googlefonts/roboto-3-classic), under the SIL Open Font License in [OFL.txt](OFL.txt).

The file is the static regular weight. It holds Latin, Greek, Cyrillic, punctuation, currency signs and common symbols, without hinting and kerning. That is 66 kB instead of 397 kB. To make it again from `unhinted/static` of the release with [fonttools](https://github.com/fonttools/fonttools) and brotli:

```sh
pyftsubset Roboto-Regular.ttf --flavor=woff2 --output-file=roboto-regular.woff2 \
  --unicodes="U+0020-007E,U+00A0-024F,U+0259,U+02B0-052F,U+1E00-1FFF,U+2000-20CF,U+2100-214F,U+2190-2195,U+2200-22FF,U+25A0-25FF" \
  --layout-features=ccmp,locl,mark,mkmk --no-hinting --name-IDs="*"
```

<!-- cspell:ignore ccmp fonttools googlefonts locl mkmk pyftsubset unhinted unicodes -- names of tools and font features -->
