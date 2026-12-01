---
name: saas-sidebar-redesign
description: Redesign this Vue 3 app's UI into a modern SaaS interface with a left vertical sidebar instead of the top nav bar, a shared design-token system (spacing, type, color, radius, shadow), and consistent polished pages. Use this skill whenever the user asks to restyle, modernize, polish, or "make it look professional", to move navigation to a sidebar or side menu, to add a design system or CSS variables, or to make spacing and cards consistent across views, even if they never say "SaaS" or "sidebar".
---

# SaaS sidebar redesign

Turns the app's top-bar layout into a left-sidebar SaaS shell, backed by one set of design tokens that every view and modal shares. The goal is that the app looks like one product: the same spacing rhythm, type scale, card and table treatment on every page. Data, API calls, routing and behavior stay exactly as they are; this is a visual and structural change only.

## Why the work is organized this way

This app keeps all shared styling as non-scoped CSS in `client/src/App.vue` (`.card`, `.stat-card`, `.badge`, `.page-header`, `.table-container`...) with hard-coded hex values, and each view or modal adds its own scoped CSS on top. Inconsistency comes from that duplication, so the order matters: define tokens first, rebuild the shell second, then migrate pages to the tokens. Skipping straight to per-page tweaks reproduces the inconsistency you are trying to remove.

## Ground rules from the project

Read `/CLAUDE.md` and `client/CLAUDE.md` before starting and follow them over this skill if they differ.
- Any significant `.vue` change goes through the **vue-expert** subagent. Brief it with the token file, the shell spec and the exact files it owns; give each agent a disjoint set of files so they do not collide.
- No emojis in the UI. Use inline SVG icons (stroke 1.5-2, `currentColor`), because the repo has no icon library and adding a dependency is not worth it.
- Keep the slate/gray neutrals and the green/blue/yellow/red status colors. Pick one accent and put it in a single token.
- Keep every user-visible string going through `t()` (en and ja in `client/src/locales/`). Add keys to both locales for anything new, such as a "Collapse" label.
- Do not touch `client/.npmrc`, never commit `client/package-lock.json`.
- Do not change props, emits, API calls or data logic.

## Style direction: Stripe / Notion

Roomier and softer than a dense admin tool. Generous whitespace, large clear headings, subtle 1px borders instead of heavy shadows, soft radii (8-12px), one restrained accent used for active states, primary buttons and links only. Numbers use tabular figures. Details are in `references/design-tokens.md`; read it before writing any CSS.

## Workflow

1. **Baseline.** Start both servers (the `start` skill) and capture screenshots of every route in `client/src/main.js` plus the main modals at 1440px and 390px wide with the Playwright MCP tools. Save them under the scratchpad as `before/`. These are the "before" half of the report and a regression reference.
2. **Inventory.** List the global classes in `App.vue`, the hard-coded colors and pixel values repeated across `views/` and `components/`, and which components have fixed or sticky positioning (`FilterBar.vue` is sticky at `top`, modals use `z-index: 2000`). This tells you what the sidebar will collide with.
3. **Tokens.** Add the token block from `references/design-tokens.md` to the top of the global styles in `App.vue` as CSS custom properties on `:root`, and replace the hex values and ad-hoc rem values in the shared classes with them.
4. **Shell.** Replace `<header class="top-nav">` with the layout in `references/sidebar-shell.md`: fixed left sidebar (brand, nav links, footer holding language switcher and profile menu), content column with the `FilterBar` as the sticky top of the content area, and `<router-view />` below. Keep `LanguageSwitcher`, `ProfileMenu`, `ProfileDetailsModal` and `TasksModal` wired exactly as they are today; only their placement changes. Make the nav a data array so a new route is a one-line addition (the Restocking tab is a recent example of why).
5. **Pages.** Delegate to vue-expert, one agent per group of files: views, then modals and shared components. Each agent migrates its files to the tokens, removes duplicated rules that the global classes now cover, and fixes anything the shell change broke (sticky offsets, full-width tables, widths assuming a 1600px top-bar layout). One pass over a file is enough; do not redesign component internals beyond spacing, type, borders, radius and state styling.
6. **Responsive.** Desktop: 240px sidebar that can collapse to a 64px icon rail (persist the choice with a try/catch around `localStorage`). Under 900px: sidebar becomes an off-canvas drawer opened by a menu button in a slim top bar, closed on route change and on Escape. The active route is highlighted and marked `aria-current="page"`. All controls have visible keyboard focus.
7. **Verify.** Run `npx vite build --outDir /tmp/vite-out` from `client/`, remove the output, then repeat the screenshots as `after/` for every route and the main modals at both widths. Check the console for new errors, that the Restocking and Orders pages still work, and that switching to Japanese does not break the layout (long labels must wrap or truncate with a tooltip, not overflow). Fix issues you find, then look once more.
8. **Report.** Summarize what changed per file group, show before/after pairs for the routes that changed most, and list anything you chose not to touch and why. Do not commit unless the user asks.

## Pitfalls worth checking

- Sticky `FilterBar` and page headers need `top: 0` relative to the content scroller, not the viewport offset the old 70px header required.
- Tables and chart containers that relied on `max-width: 1600px` centering can overflow once the sidebar takes 240px; give grid and flex children `min-width: 0`.
- Modals must still cover the sidebar (z-index above the sidebar, below nothing).
- `.nav-tabs a.active::after` underline styling is for the old top bar and must be removed, not left behind.
- Do not leave both the old `.top-nav` rules and the new shell rules in the file.
