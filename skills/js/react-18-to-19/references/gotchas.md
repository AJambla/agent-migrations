# Gotchas — React 18 -> 19

## 1. `useRef()` now requires an initial argument in TypeScript
- **Versions:** `react 18.x -> 19.x` (`@types/react 19`)
- **Symptom:** TS error `Expected 1 arguments, but got 0` on `useRef<HTMLDivElement>()`.
- **Cause:** React 19 types removed the parameterless `useRef()` overload.
- **Verified Fix:** Change `useRef<HTMLDivElement>()` to `useRef<HTMLDivElement | null>(null)` or run `npx types-react-codemod@latest preset-19 ./src`.
- **Reference:** https://react.dev/blog/2024/04/25/react-19-upgrade-guide#typescript-changes

## 2. `useFormState` moved from `react-dom` to `react` as `useActionState`
- **Versions:** `react 18.x -> 19.x`
- **Symptom:** `export 'useFormState' was not found in 'react-dom'`.
- **Cause:** Renamed and moved to core `react` package with an added `isPending` third return value.
- **Verified Fix:**
  ```jsx
  // Before
  import { useFormState } from "react-dom";
  const [state, formAction] = useFormState(fn, initialState);

  // After
  import { useActionState } from "react";
  const [state, formAction, isPending] = useActionState(fn, initialState);
  ```
- **Reference:** https://react.dev/blog/2024/04/25/react-19-upgrade-guide#new-hook-useactionstate

## 3. Ref callbacks returning a value act as cleanup functions
- **Versions:** `react 18.x -> 19.x`
- **Symptom:** TypeScript error on implicit arrow returns like `ref={el => (myRef = el)}`.
- **Cause:** React 19 treats returned functions from ref callbacks as cleanup callbacks.
- **Verified Fix:** Wrap assignments in braces: `ref={el => { myRef = el; }}`.
- **Reference:** https://react.dev/blog/2024/04/25/react-19-upgrade-guide#cleanup-functions-for-refs
