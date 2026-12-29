# Exo 2

The font of the originals, which embed an older version of it. This is version 2.010 from [google/fonts](https://github.com/google/fonts/tree/main/ofl/exo2), under the SIL Open Font License in [OFL.txt](OFL.txt), which reserves no font name.

The regular letters have the widths of the originals. The bold ones are wider by at most 0.5% of the type size, and by a quarter of a percent on average.

The files hold the same characters as [Arimo](../../../../../../../../shared/src/fonts/arimo/README.md), as far as the font has them. To make them again from the variable font with [fonttools](https://github.com/fonttools/fonttools) and brotli, with 400 for the regular file and 700 for the bold one:

```sh
fonttools varLib.instancer 'Exo2[wght].ttf' wght=400 --output=exo-2.ttf
pyftsubset exo-2.ttf --flavor=woff2 --output-file=exo-2-regular.woff2 \
  --unicodes="U+0020-007E,U+00A0-024F,U+0259,U+02B0-052F,U+1E00-1FFF,U+2000-20CF,U+2100-214F,U+2190-2195,U+2200-22FF,U+25A0-25FF" \
  --layout-features=ccmp,kern,locl,mark,mkmk --no-hinting --name-IDs="*"
```

<!-- cspell:ignore ccmp fonttools instancer locl mkmk pyftsubset unicodes wght -- names of tools and font features -->
