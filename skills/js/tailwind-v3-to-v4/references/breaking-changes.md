# Tailwind CSS 3.x to 4.x

The rules below target the default utility names. Check local plugins for intentional
replacements. Each rule reports at most one finding per source line.

## TW4-001 · CSS entry point · error

[Tailwind CSS 3.x to 4.x, removed directives](https://tailwindcss.com/docs/upgrade-guide#removed-tailwind-directives)

Replace the group `@tailwind base;`, `@tailwind components;` and `@tailwind utilities;`
with one `@import "tailwindcss";`. If the original file deliberately omitted a layer,
review the resulting base styles before accepting the combined import.

## TW4-002 · JavaScript configuration · warning

[Tailwind CSS 3.x to 4.x, loading JS configuration](https://tailwindcss.com/docs/upgrade-guide#using-a-javascript-config-file)
and [theme variables](https://tailwindcss.com/docs/theme).

A conventional `tailwind.config.js` filename no longer loads the configuration automatically.
Move `theme.extend.colors.brand` to `@theme { --color-brand: #026aa2; }`, or reference
the file explicitly with `@config`. The scanner points to the theme or the first line.
It cannot establish which stylesheet loads which config.

## TW4-003, TW4-004 and TW4-005 · removed utilities · errors

[Tailwind CSS 3.x to 4.x, deprecated utilities](https://tailwindcss.com/docs/upgrade-guide#removed-deprecated-utilities)

| Rule | Example in 3.x | Equivalent in 4.x |
| --- | --- | --- |
| TW4-003 | `flex-grow flex-shrink-0` | `grow shrink-0` |
| TW4-004 | `overflow-ellipsis` | `text-ellipsis` |
| TW4-005 | `bg-brand bg-opacity-50` | `bg-brand/50` |

For TW4-005 check background, text, border, divider, ring and placeholder colors.
Pair the opacity with the color in effect at the same breakpoint and state.

## TW4-006, TW4-007 and TW4-008 · visual review · warnings

[Tailwind CSS 3.x to 4.x, renamed utilities](https://tailwindcss.com/docs/upgrade-guide#renamed-utilities)
and [ring defaults](https://tailwindcss.com/docs/upgrade-guide#default-ring-width-and-color).

| Rule | Inspect | To keep the 3.x appearance |
| --- | --- | --- |
| TW4-006 | `shadow-sm` | Use `shadow-xs` for the previous small shadow. |
| TW4-007 | `focus:outline-none` | Use `focus:outline-hidden` and check high contrast mode. |
| TW4-008 | `focus:ring` | Use `focus:ring-3` and specify the desired ring color. |

These classes still compile. Replacing them blindly can undo an intentional v4 choice.
