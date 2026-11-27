# React Reference Notes

## Components and JSX
React builds user interfaces from components: functions that take props and return JSX describing the UI. JSX compiles to `React.createElement` calls (or the automatic JSX runtime). Component names start with a capital letter. Props are read-only inputs passed from parent to child; data flows one way, top-down.

## State and the useState hook
`const [value, setValue] = useState(initial)` stores component state. Calling the setter schedules a re-render. State updates may be batched and are asynchronous, so when the next state depends on the previous one use the functional form `setCount(c => c + 1)`. Never mutate state directly; create new arrays/objects (`setItems([...items, newItem])`).

## useEffect
`useEffect(fn, deps)` runs side effects (data fetching, subscriptions, timers) after render. With `[]` it runs once after mount; with dependencies it runs when they change; returning a function provides cleanup that runs before the next effect and on unmount. Missing dependencies cause stale values; an object or function recreated every render in the dependency array causes infinite loops.

```jsx
useEffect(() => {
  const controller = new AbortController();
  fetch(`/api/users/${id}`, { signal: controller.signal })
    .then((r) => r.json())
    .then(setUser);
  return () => controller.abort();   // cleanup
}, [id]);
```

## Other hooks
`useRef` holds a mutable value that survives renders without causing re-renders, and references DOM nodes. `useMemo` caches an expensive computed value; `useCallback` caches a function identity (useful when passing callbacks to memoised children). `useContext` reads a context value without prop drilling. `useReducer` manages complex state with a reducer function. Rules of hooks: call them only at the top level of components or custom hooks, never inside loops or conditions.

## Virtual DOM and reconciliation
React renders to a virtual DOM tree, compares it with the previous tree (diffing) and applies the minimal set of changes to the real DOM. Elements in lists need a stable, unique `key` so React can match items between renders; using the array index as a key breaks state when items are reordered or removed.

## Controlled vs uncontrolled components
A controlled input stores its value in React state (`value` + `onChange`). An uncontrolled input keeps its value in the DOM and is read through a ref. Controlled inputs make validation and conditional UI straightforward.

## Context and state management
Context passes data (theme, current user, auth token) through the tree without prop drilling. For large apps, libraries such as Redux Toolkit, Zustand or React Query (for server state) organise state further.

## Performance
`React.memo` skips re-rendering a component when props are shallowly equal. Combine with `useCallback`/`useMemo` for stable props. Code-split with `React.lazy` and `Suspense`. Virtualise long lists.

## React Router
React Router maps URLs to components with `<Routes>` and `<Route path="/chat/:id" element={<Chat />} />`. `useNavigate` navigates programmatically, `useParams` reads URL parameters. Protected routes check authentication and redirect to `/login` with `<Navigate to="/login" replace />`.

## Common errors
"Too many re-renders" means a state setter is called during render (e.g. `onClick={setOpen(true)}` instead of `onClick={() => setOpen(true)}`). "Each child in a list should have a unique key prop" means missing keys. Updating state on an unmounted component indicates missing effect cleanup.
