# Logo of the banner

`wise-logo.svg` is the logo of Wise. **It is a trademark of Wise, not our work, and not covered by the licence of this repository.** It is here only to imitate the layout of the original, whose banner carries it; see the [notes](../../../../../../NOTES.md).

- Source: [Wise Logo 512x124.svg](https://commons.wikimedia.org/wiki/File:Wise_Logo_512x124.svg) on Wikimedia Commons, taken from wise.com, uploaded on 2023-03-01 and downloaded on 2026-12-27. Commons lists it as a trademark that is too simple for copyright.
- Changed: the empty space around it is cut off, and its colour is that of the banner, `#0e0f0c`, instead of green. The shape is untouched. It is the version of the logo in the original banner.

**The file can be deleted at any time.** Then run `npm run samples`; no code needs a change. The banner prints without a logo, because the path in `tsconfig.base.json` falls back to the empty `no-logo.svg`. A test covers this.
