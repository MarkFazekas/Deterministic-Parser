# DejaVu Sans

The font of Digistore24 and ThriveCart. Version 2.37 from [dejavu-fonts](https://github.com/dejavu-fonts/dejavu-fonts), under the free licence in [LICENSE.txt](LICENSE.txt). It allows changed files as long as they do not carry the names Bitstream, Vera, Tavmjong Bah or Arev, and selling them as part of a larger program, but not by themselves.

The files are the regular and the bold style. They hold Latin, Greek, Cyrillic, punctuation, currency signs and common symbols, without hinting and kerning. That is 66 kB each instead of 760 kB and 709 kB. To make them again from the TTF files with [fonttools](https://github.com/fonttools/fonttools) and brotli:

```sh
pyftsubset DejaVuSans.ttf --flavor=woff2 --output-file=dejavu-sans-regular.woff2 \
  --unicodes="U+0020-007E,U+00A0-024F,U+0259,U+02B0-052F,U+1E00-1FFF,U+2000-20CF,U+2100-214F,U+2190-2195,U+2200-22FF,U+25A0-25FF" \
  --layout-features=ccmp,locl,mark,mkmk --no-hinting --name-IDs="*"
```

<!-- cspell:ignore bitstream ccmp fonttools locl mkmk pyftsubset tavmjong unicodes -- names of tools, font features and the makers of the font -->
