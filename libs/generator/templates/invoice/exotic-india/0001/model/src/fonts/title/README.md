# Invoice Title

Prints only the title. It is Playfair Display Bold, the font of the original, under another name: its licence reserves the name "Playfair Display" for unchanged files, and this one is reduced to one weight and the letters of ASCII. Version 1.203 from [google/fonts](https://github.com/google/fonts/tree/main/ofl/playfairdisplay), under the SIL Open Font License in [OFL.txt](OFL.txt).

To make it again with [fonttools](https://github.com/fonttools/fonttools) and brotli:

1. `fonttools varLib.instancer 'PlayfairDisplay[wght].ttf' wght=700 --output=title-700.ttf`
2. Set the names 1, 4 and 6 of the name table to `Invoice Title`, `Invoice Title Bold` and `InvoiceTitle-Bold`, and remove 16, 17 and 25.
3. `pyftsubset title-700.ttf --flavor=woff2 --output-file=title-bold.woff2 --unicodes=U+0020-007E --layout-features=kern --no-hinting --name-IDs="*"`

<!-- cspell:ignore fonttools instancer playfairdisplay pyftsubset unicodes wght -- names of tools, files and font features -->
