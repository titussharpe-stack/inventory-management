# Sidebar shell spec

Replaces the `<header class="top-nav">` block in `client/src/App.vue`.

## Structure

```
.app-shell                      display: grid; grid-template-columns: var(--sidebar-width) 1fr
  aside.sidebar                 position: sticky; top: 0; height: 100vh; overflow-y: auto
    .sidebar-brand              company name (t('nav.companyName')) + subtitle (t('nav.subtitle'))
    nav.sidebar-nav             router-links built from a navItems array
    .sidebar-footer             LanguageSwitcher, ProfileMenu, collapse button
  .content-column               min-width: 0
    .mobile-bar                 only under 900px: menu button + brand
    FilterBar                   sticky at top of the content column
    main.main-content           padding var(--space-6); max-width var(--content-max)
      router-view
```

`ProfileDetailsModal` and `TasksModal` stay at the end of the template, outside the grid, with the same props and events as today.

## Nav items

Define once in `setup()` and render with `v-for` keyed by `path`:

```js
const navItems = [
  { path: '/',           labelKey: 'nav.overview',       icon: 'grid' },
  { path: '/inventory',  labelKey: 'nav.inventory',      icon: 'box' },
  { path: '/orders',     labelKey: 'nav.orders',         icon: 'receipt' },
  { path: '/spending',   labelKey: 'nav.finance',        icon: 'wallet' },
  { path: '/demand',     labelKey: 'nav.demandForecast', icon: 'trend' },
  { path: '/restocking', labelKey: 'nav.restocking',     icon: 'refresh' },
  { path: '/reports',    labelKey: 'nav.reports',        icon: 'chart' },
]
```

Check `client/src/main.js` for the real route list and `locales/` for existing keys. The Reports link is currently hard-coded English text; add `nav.reports` to both locales while migrating it. Icons are small inline SVG components or a single `<svg>` switch keyed by `icon`, 20px, `currentColor`.

## States

- Link: 40px tall, `--space-3` horizontal padding, `--radius-sm`, muted text. Hover: `--color-surface-muted`. Active (`$route.path === item.path`): `--color-accent-soft` background, `--color-accent` text, weight 500, `aria-current="page"`. No underline bar.
- Collapsed (64px): hide labels and the subtitle, keep icons centered, show the label as a `title` tooltip. Persist in `localStorage` under a try/catch.
- Mobile (< 900px): sidebar is `position: fixed`, translated off-canvas, slides in over a dimmed backdrop; close on backdrop click, Escape and route change. Trap nothing fancy, but return focus to the menu button on close.
- Sidebar background `--color-surface` with a 1px right border; the content area uses `--color-bg`.

## Stacking

Sidebar `z-index: 100`, mobile drawer and backdrop `200`, sticky FilterBar `90`, existing modals stay at `2000`.
