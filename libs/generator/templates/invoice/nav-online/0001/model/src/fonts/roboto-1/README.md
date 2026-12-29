# Roboto, first version

The originals embed the first Roboto, version 1.00000 of 2011. Later versions have other letters and widths: the hyphen of version 3 is more than a third narrower. So this template does not use the Roboto of `@generator/shared`.

These files are from [Android 4.1.1](https://github.com/aosp-mirror/platform_frameworks_base/tree/android-4.1.1_r1/data/fonts), under the Apache License 2.0 in [LICENSE.txt](LICENSE.txt). Most letters have the outlines and widths of the originals. A few, such as "f" and "t", are narrower by at most 2.5% of the type size.

They hold the same characters as [Arimo](../../../../../../../../shared/src/fonts/arimo/README.md), as far as the font has them. To make them again with [fonttools](https://github.com/fonttools/fonttools) and brotli, here for the regular one:

```sh
pyftsubset Roboto-Regular.ttf --flavor=woff2 --output-file=roboto-regular.woff2 \
  --unicodes="U+0020-007E,U+00A0-024F,U+0259,U+02B0-052F,U+1E00-1FFF,U+2000-20CF,U+2100-214F,U+2190-2195,U+2200-22FF,U+25A0-25FF" \
  --layout-features=ccmp,locl,mark,mkmk --no-hinting --name-IDs="*"
```

<!-- cspell:ignore aosp ccmp fonttools locl mkmk pyftsubset unicodes -- names of tools, font features and a project -->
