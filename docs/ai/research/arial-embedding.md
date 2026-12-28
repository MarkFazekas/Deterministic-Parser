# May a PDF with the Arial of Windows be committed?

Yes. The PDFs of the sample pairs may embed the Arial that comes with Windows, and may be published. The font files themselves may not. Checked on 2026-12-28 with Arial and Arial Bold 7.07 of Windows 11. This is a reading of the published terms, not legal advice.

- **Embedding permission.** The field `fsType` in the `OS/2` table of both files is 8: "Editable embedding: the font may be embedded, and may be temporarily loaded on other systems" ([OpenType specification](https://learn.microsoft.com/en-us/typography/opentype/spec/os2#fstype)). The bits that forbid a reduced font (`0x0100`) or outlines (`0x0200`) are not set, so the reduced fonts that Chromium embeds are allowed.
- **Licence text in the font** (name 13): "You may only (i) embed this font in content as permitted by the embedding restrictions included in this font; and (ii) temporarily download this font to a printer or other output device to help print content. Any other use is prohibited."
- **Publishing the documents.** "In general, there are no special restrictions around the distribution of documents that contain embedded Windows' fonts (unless you are using an application that is specifically licensed for home, student, or non-commercial use)" ([Microsoft's font FAQ](https://learn.microsoft.com/en-us/typography/fonts/font-faq)). Chromium, which makes the PDFs, has no such licence.
- **Not allowed.** The same FAQ forbids copying the fonts to other computers or servers, and converting them, for example to WOFF2. So no Arial file enters the repository or CI, and nobody takes the font out of a PDF.

Check again for any other font, such as Segoe UI: both the field and the licence differ from font to font.
