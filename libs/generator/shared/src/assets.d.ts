// Every bundler and Vitest must load these files as the comments say; tsconfig.base.json adds the types everywhere.

declare module '*.liquid' {
  /** The text of the file. */
  const text: string;
  export default text;
}

declare module '*.css' {
  /** The text of the file. */
  const text: string;
  export default text;
}

declare module '*.woff2' {
  /** The bytes of the file in Base64. */
  const base64: string;
  export default base64;
}

declare module '*.svg' {
  /** The bytes of the file in Base64. */
  const base64: string;
  export default base64;
}
