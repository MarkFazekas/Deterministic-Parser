# Deterministic Parser

Turns born-digital (not scanned) PDF files into structured data with a library of versioned schemas. No AI runs in the product: the same file always gives the same answer.

A separate generator fills HTML + CSS templates to make PDF invoices, both for real use and as test data for the parser.

The generator is under construction. Its command line works, but no template exists yet.

## Set up

The repository pins its Node version in `.nvmrc`; Node 24.15 or later in the 24 line, or 26 and later, also works. With [nvm](https://github.com/nvm-sh/nvm), this installs the pinned version without changing your default one:

```sh
nvm install
npm ci
```

In a new terminal, run `nvm use` first. `npm ci` refuses an unsupported Node version.

## Run the CLI

```sh
npm run -s cli -- list
```

This builds the CLI if needed and lists the available templates, one per line. `npm run -s cli -- help` shows all commands. Results go to the standard output, messages to the standard error. The exit code is 0 on success and 2 for a wrong command.

## Check a change

| Command                | What it does                                    |
| ---------------------- | ----------------------------------------------- |
| `npm run check`        | Everything below, as CI runs it                 |
| `npm run format:check` | Prettier; `npm run format` fixes the files      |
| `npm run lint`         | Type-checked ESLint and the project boundaries  |
| `npm run typecheck`    | TypeScript                                      |
| `npm test`             | Vitest; fails below 95% coverage in any project |
| `npm run build`        | Builds into `dist/`                             |

Lint only through Nx: `npm run lint`, or `npx nx lint generator-core` for one project. Plain `eslint` can silently skip the boundary rule.

## Layout

| Folder                | Content                                                       |
| --------------------- | ------------------------------------------------------------- |
| `apps/generator-cli`  | The command line, a thin adapter over the core                |
| `libs/generator/core` | The template registry, free of any framework, DOM or Node API |

## Licence

There is deliberately no licence. The code is public to read, but no permission to reuse it is given.
