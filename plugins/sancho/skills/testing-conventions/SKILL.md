---
name: testing-conventions
description: Rodolfo's personal Jest testing preferences for work in the verily1 monorepo, layered on top of the verily1 test and mocking standards. Use whenever writing, modifying, or reviewing tests in verily1.
---

# Testing conventions (verily1)

This skill only holds Rodolfo's personal preferences. The full rules live in the repo; don't restate them.

## Source of rules, in order of precedence

1. The tracked rules files nearest the change, the workspace's Jest config and helpers, and its existing test layout and naming.
2. The verily1 standards: [tests](https://github.com/verily-src/verily1/blob/main/docs/languages/node/typescript/tests.md), [mocking](https://github.com/verily-src/verily1/blob/main/docs/languages/node/typescript/mocking.md), the [unit testing best practices](https://github.com/verily-src/verily1/blob/main/docs/testing/unit-testing/best-practices.md), and the [Node.js testing guide](https://github.com/verily-src/verily1/blob/main/docs/languages/node/testing.md). For `vds/rds`, also its [testing guide](https://github.com/verily-src/verily1/blob/main/vds/rds/testing.md); for MFEs, the [PHAF unit testing guide](https://github.com/verily-src/verily1/blob/main/phaf/docs/users/testing/unit-testing.md). The `typescript` plugin applies them: `/typescript:typescript-standards`.
3. The preferences below.

## Running tests

Tests are defined per workspace. Root `pnpm test` fails by design. Run `pnpm --filter <workspace-name> run test` (or `pnpm run test` inside the workspace), the single file first, then the suite. Never use watch mode. Then run the workspace's lint and type-check, and report the commands and results.

## Personal preferences

- Jest, with React Testing Library for components.
- Keep coverage as high as possible: cover every branch you add, including error and empty paths. Never lower a threshold (`vds/rds` enforces 85%).
- Tests ship with the change, never as a follow-up.
- Test behavior through the public interface, not implementation details.
