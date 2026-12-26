# TypeScript 7 (#726): on hold

**Status 2026-12-26: do not merge.** The first blocker is a tool we lint with. Whether our code works with TypeScript 7 is unknown.

**What fails (VERIFIED, CI run 50743180877).** `npm ci` stops with a dependency conflict before anything is built, so web-build and npm-audit both
fail. `typescript-eslint` accepts `typescript >=4.8.4 <6.1.0`. Its latest release, 8.77.0, still has that limit; #726 asks for 7.1.2.

**Do not** use `--force` or `--legacy-peer-deps`: lint would then run on a compiler its parser does not support.

CI never got as far as compiling our code.

**When to try again:** when `npm view typescript-eslint peerDependencies.typescript` allows 7.x. #726 can pass only after such a
`typescript-eslint` update has merged and #726 has been rebased.

**Then:**
1. Update `typescript` and `typescript-eslint` in one PR.
2. Run lint, `tsc -b`, the web tests and the production build.
3. Compare the built bundle size with main. TypeScript only checks types here (`noEmit`; Vite builds the output), so no visible change is expected.
4. GG merges: it is a major version.
