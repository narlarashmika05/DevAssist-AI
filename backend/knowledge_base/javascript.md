# JavaScript Reference Notes

## var, let and const
`var` is function-scoped, hoisted and initialised to `undefined`. `let` and `const` are block-scoped and hoisted but stay in the temporal dead zone until their declaration line, so accessing them earlier throws a ReferenceError. `const` prevents reassignment of the binding, not mutation of the object it points to.

## Data types and equality
Primitives: string, number, bigint, boolean, undefined, null, symbol. Everything else is an object (arrays and functions included). `typeof null` is "object" (a historic bug). `==` performs type coercion (`"5" == 5` is true); `===` compares without coercion and should be the default. `NaN !== NaN`; use `Number.isNaN`.

## Closures
A closure is a function together with the variables of the scope where it was created. Inner functions keep access to outer variables even after the outer function returns. Closures enable data privacy, function factories and memoisation.

```javascript
function counter() {
  let count = 0;
  return () => ++count;
}
const next = counter();
next(); // 1
next(); // 2
```

## this keyword and arrow functions
In a regular function, `this` depends on how the function is called (method call, plain call, `new`, `call/apply/bind`). Arrow functions do not have their own `this`; they capture it from the surrounding scope, which makes them convenient for callbacks but unsuitable as object methods that need `this`.

## Prototypes and classes
Objects inherit through the prototype chain. When a property is missing on an object, the engine looks it up on `Object.getPrototypeOf(obj)`, and so on. `class` syntax is sugar over prototypes; `extends` sets up the chain and `super` calls the parent.

## The event loop
JavaScript runs on a single thread with an event loop. Synchronous code runs on the call stack. Async callbacks wait in queues: the microtask queue (Promise callbacks, `queueMicrotask`) is emptied completely after each task, before the next macrotask (setTimeout, I/O, UI events). That is why `Promise.resolve().then(...)` runs before `setTimeout(..., 0)`.

## Promises and async/await
A Promise represents a future value and is pending, fulfilled or rejected. Chain with `.then()` and `.catch()`. `async` functions always return a Promise; `await` pauses the function until the promise settles. Use `try/catch` around `await` for errors. `Promise.all` waits for all (fails fast), `Promise.allSettled` waits for all regardless of failures, `Promise.race` and `Promise.any` resolve with the first.

## Array methods
`map` (transform), `filter` (select), `reduce` (accumulate), `find`, `some`, `every`, `forEach`, `includes`, `flat`, `sort` (sorts in place, string comparison by default: use `arr.sort((a, b) => a - b)` for numbers). Spread `[...a, ...b]` copies arrays; destructuring `const {name, age} = user` extracts fields.

## Debounce and throttle
Debounce delays a function until calls stop for a given time (search-as-you-type). Throttle runs a function at most once per interval (scroll handlers).

## Modules
ES modules use `export` / `import` and are statically analysable, allowing tree shaking. CommonJS (`require`, `module.exports`) is the older Node.js format.

## DOM and events
`document.querySelector` selects elements. Events bubble from the target up through ancestors; event delegation attaches one listener to a parent and checks `event.target`. `event.preventDefault()` stops the default action, `event.stopPropagation()` stops bubbling.

## Common errors
"Cannot read properties of undefined" means accessing a property on undefined; use optional chaining `obj?.prop` and nullish coalescing `value ?? default`. Floating point: `0.1 + 0.2 !== 0.3`. Forgetting `await` returns a pending Promise instead of the value.
