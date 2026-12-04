---
name: code-conventions
description: Rodolfo's personal TypeScript/JavaScript preferences for work in the verily1 monorepo, layered on top of the verily1 TypeScript standards. Use whenever writing, modifying, or reviewing TS/JS code in verily1.
---

# Code conventions (verily1)

This skill only holds Rodolfo's personal preferences. The full rules live in the repo; don't restate them.

## Source of rules, in order of precedence

1. The tracked rules files nearest the change (`CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md`), then the workspace's Prettier, ESLint, and tsconfig setup.
2. The [verily1 TypeScript standards](https://github.com/verily-src/verily1/blob/main/docs/languages/node/typescript/index.md). Read the page relevant to the task: comments, imports-and-dependencies, style, structure, accessibility, tests, mocking. The `typescript` plugin applies them: `/typescript:typescript-standards`.
3. The preferences below.
4. The surrounding code, where nothing above answers.

## Working in the monorepo

- Code lives in workspaces (nearest `package.json`). Run lint, type-check, and tests per workspace with `pnpm --filter <name> run <script>`, or its `validate` script if it has one. Root `pnpm test` fails by design.
- Dependencies use `"catalog:"`, and the lockfile is regenerated as the [Node.js guide](https://github.com/verily-src/verily1/blob/main/docs/languages/node/index.md) says. Ask before adding a dependency or editing `pnpm-workspace.yaml`.
- Outside `vds/rds`, import MUI through `@verily-src/react-design-system`, never `@mui/*` directly.
- In `vds/rds`, follow its layout: PascalCase component folders and files with an `index.ts`, camelCase `useX` hooks and helpers, lowercase `types.ts` and `utils.ts`. In `phaf`, follow the neighboring files.

## Personal preferences

- Prefer arrow functions. This deliberately deviates from the team standard's preference for function declarations. Neighboring files win where they differ.
- `any` is banned. Use `unknown` and narrow.
- Use early returns and guard clauses.
- Keep comments minimal: only the *why*. Exported symbols still get the documentation comments the team standard requires.
- Import order is not enforced, and barrel files are fine.
