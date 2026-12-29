# Glegoo

The font of the title in the originals. This is Glegoo Bold 2.0.1 from [google/fonts](https://github.com/google/fonts/tree/main/ofl/glegoo), under the SIL Open Font License in [OFL.txt](OFL.txt), which reserves no font name.

To make the file again with [fonttools](https://github.com/fonttools/fonttools) and brotli:

```sh
pyftsubset Glegoo-Bold.ttf --flavor=woff2 --output-file=glegoo-bold.woff2 \
  --unicodes="U+0020-007E,U+00A0-024F,U+0259,U+02B0-052F,U+1E00-1FFF,U+2000-20CF,U+2100-214F,U+2190-2195,U+2200-22FF,U+25A0-25FF" \
  --layout-features=ccmp,locl,mark,mkmk --no-hinting --name-IDs="*"
```

<!-- cspell:ignore ccmp fonttools locl mkmk pyftsubset unicodes -- names of tools and font features -->
