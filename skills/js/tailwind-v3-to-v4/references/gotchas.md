# Tailwind CSS upgrade gotchas

## A custom color disappears after a successful build

[Tailwind CSS 3.x to 4.x, JS configuration](https://tailwindcss.com/docs/upgrade-guide#using-a-javascript-config-file)
and [theme variables](https://tailwindcss.com/docs/theme).

A `theme.extend.colors.brand` entry in an undiscovered config no longer supplies
`bg-brand`. Move the token into the entry stylesheet and check the generated class.

```css
@import "tailwindcss";
@theme {
  --color-brand: #026aa2;
}
```

If plugins still need the old configuration, add `@config "../tailwind.config.js";`
after the import in `src/app.css` for a config at the project root. Expect TW4-002
until the config is retired. Verify the generated CSS before accepting the warning.

## Focus looks weaker even though verification passed

[Tailwind CSS 3.x to 4.x, renamed utilities](https://tailwindcss.com/docs/upgrade-guide#renamed-utilities)
and [ring defaults](https://tailwindcss.com/docs/upgrade-guide#default-ring-width-and-color).

A bare ring now uses 1px and the current text color. The new `outline-none` removes
the outline even in forced colors. For a button that previously used the standard
blue ring, compare the focus states with the keyboard and forced colors enabled.

- Before `focus:ring focus:outline-none`
- After `focus:ring-3 focus:ring-blue-500 focus:outline-hidden`

## A hover state loses its transparency

[Tailwind CSS 3.x to 4.x, removed opacity utilities](https://tailwindcss.com/docs/upgrade-guide#removed-deprecated-utilities).

Removing the separate opacity utility loses the hover effect. Keep the base color
and attach the alpha value to its hover variant.

- Before `bg-brand hover:bg-opacity-50`
- After `bg-brand hover:bg-brand/50`
