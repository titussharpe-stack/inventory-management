# Design tokens (Stripe / Notion direction)

Put these on `:root` in the global styles of `client/src/App.vue`. Values are the defaults; keep the slate neutrals from the project design system and change only `--color-accent*` if the user wants another brand color.

```css
:root {
  /* Neutrals (slate) */
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-surface-muted: #f1f5f9;
  --color-border: #e2e8f0;
  --color-border-strong: #cbd5e1;
  --color-text: #0f172a;
  --color-text-muted: #64748b;

  /* Accent: active nav, primary buttons, links, focus ring */
  --color-accent: #4f46e5;
  --color-accent-soft: #eef2ff;

  /* Status */
  --color-success: #16a34a;  --color-success-soft: #f0fdf4;
  --color-info: #2563eb;     --color-info-soft: #eff6ff;
  --color-warning: #ca8a04;  --color-warning-soft: #fefce8;
  --color-danger: #dc2626;   --color-danger-soft: #fef2f2;

  /* Spacing: 4px base, use only these */
  --space-1: 0.25rem; --space-2: 0.5rem;  --space-3: 0.75rem; --space-4: 1rem;
  --space-5: 1.5rem;  --space-6: 2rem;    --space-7: 3rem;

  /* Type */
  --font-sans: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif;
  --text-xs: 0.75rem; --text-sm: 0.875rem; --text-base: 0.9375rem;
  --text-lg: 1.125rem; --text-xl: 1.5rem; --text-2xl: 2rem;

  /* Shape and depth */
  --radius-sm: 6px; --radius-md: 10px; --radius-lg: 14px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.06);
  --focus-ring: 0 0 0 3px rgba(79, 70, 229, 0.25);

  /* Layout */
  --sidebar-width: 240px; --sidebar-width-collapsed: 64px; --content-max: 1400px;
}
```

Load Inter from Google Fonts in `client/index.html` only if the font is not already there; keep the system fallback in `--font-sans`.

## Usage rules

- **Spacing**: only `--space-*`. Gaps between cards `--space-5`; card inner padding `--space-5`; page padding `--space-6`; between a label and its value `--space-1` or `--space-2`.
- **Page header**: title `--text-2xl`, weight 600, letter-spacing -0.02em; description `--text-base` in `--color-text-muted`; `--space-6` below.
- **Cards**: `--color-surface`, 1px `--color-border`, `--radius-md`, `--shadow-sm`, no hover lift unless the card is clickable.
- **Stat cards**: label `--text-sm` muted, value `--text-xl` weight 600 with `font-variant-numeric: tabular-nums`, status expressed as a small colored dot or soft badge, not a heavy colored border.
- **Tables**: header row `--color-surface-muted`, `--text-xs` uppercase with 0.04em letter-spacing in muted text; row height at least 48px; 1px row dividers; numeric columns right-aligned and tabular.
- **Badges**: pill shape, soft status background with the strong status color for text.
- **Buttons**: primary is `--color-accent` with white text; secondary is surface with a border; all `--radius-sm`, 36px tall, visible `--focus-ring` on `:focus-visible`.
- **Inputs and selects**: 36px tall, 1px `--color-border`, `--radius-sm`, focus swaps border to accent and adds `--focus-ring`.
- **Motion**: 150ms ease on color, background and border only; honor `prefers-reduced-motion`.
- **Migration**: replace literals mechanically (`#0f172a` to `var(--color-text)`, `#64748b` to `var(--color-text-muted)`, `#e2e8f0` to `var(--color-border)`, `#2563eb` active states to the accent). Charts keep their own series colors; just move axis and grid colors to the tokens.
