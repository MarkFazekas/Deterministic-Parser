# Ubuntu derivative Invoice

The font of the values. It is Ubuntu, the font of the originals, reduced to some of the characters. Its licence, the Ubuntu Font Licence in [UFL.txt](UFL.txt), wants such a file to keep the name with "derivative" and a word of its own behind it. Version 0.83 from [google/fonts](https://github.com/google/fonts/tree/main/ufl/ubuntu), with the widths of the originals, which embed 0.80.

To make the file again, use the [script](../invoice-serif/README.md) of the other font:

```sh
pyftsubset Ubuntu-Regular.ttf --output-file=subset.ttf \
  --unicodes="U+0020-007E,U+00A0-024F,U+0259,U+02B0-052F,U+1E00-1FFF,U+2000-20CF,U+2100-214F,U+2190-2195,U+2200-22FF,U+25A0-25FF" \
  --layout-features=ccmp,locl,mark,mkmk --no-hinting --name-IDs="*"
python make.py subset.ttf "Ubuntu derivative Invoice" Regular ubuntu-derivative-regular.woff2
```

<!-- cspell:ignore ccmp locl mkmk pyftsubset unicodes -- names of a tool and font features -->
