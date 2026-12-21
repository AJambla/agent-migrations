# Breaking Changes — React 18 -> 19

Official guide: https://react.dev/blog/2024/04/25/react-19-upgrade-guide

| Rule ID | Old API (18) | New API (19) | Auto / Manual | Severity |
| :--- | :--- | :--- | :--- | :--- |
| `R19-001` | `ReactDOM.render(...)` | `createRoot(...).render(...)` | Auto | `error` |
| `R19-002` | `ReactDOM.hydrate(...)` | `hydrateRoot(...)` | Auto | `error` |
| `R19-003` | `unmountComponentAtNode(...)` | `root.unmount()` | Manual | `error` |
| `R19-004` | `findDOMNode(...)` | React refs | Manual | `error` |
| `R19-005` | `useFormState` (`react-dom`) | `useActionState` (`react`) | Auto | `error` |
| `R19-006` | `Component.defaultProps = ...` | ES default parameters | Auto | `warning` |
| `R19-007` | `Component.propTypes = ...` | TypeScript types | Auto (remove) | `warning` |
| `R19-008` | `contextTypes` / `childContextTypes` | `React.createContext` | Manual | `warning` |
| `R19-009` | `forwardRef(...)` | `ref` as regular prop | Auto (optional) | `warning` |
| `R19-010` | `react-test-renderer` | `@testing-library/react` | Manual | `warning` |
| `R19-011` | `ref="name"` / `this.refs.name` | Callback ref, `useRef`, or `createRef` | Auto / Manual | `error` |

References:
- Removed string refs: https://react.dev/blog/2024/04/25/react-19-upgrade-guide#removed-string-refs
