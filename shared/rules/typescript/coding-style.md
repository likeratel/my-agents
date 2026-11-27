---
paths:
  - "**/*.ts"
  - "**/*.tsx"
  - "**/*.js"
  - "**/*.jsx"
---
# TypeScript/JavaScript Coding Style

> Extends [common/coding-style.md](../common/coding-style.md) with TypeScript/JavaScript specifics.

## Immutability

Return a new value instead of changing an argument or shared state:

```typescript
// WRONG: changes the caller's object
function updateUser(user, name) {
  user.name = name
  return user
}

// CORRECT
function updateUser(user, name) {
  return { ...user, name }
}
```

## Error Handling

Catch only where you can handle or add context, and keep the original error as `cause`:

```typescript
try {
  return await riskyOperation()
} catch (error) {
  throw new Error('Failed to load the report', { cause: error })
}
```

## Input Validation

Validate external data with the project's schema library. Use Zod when the project has none:

```typescript
import { z } from 'zod'

const schema = z.object({
  email: z.string().email(),
  age: z.number().int().min(0).max(150)
})

const validated = schema.parse(input)
```

## Console.log

- No `console.log` statements in production code
- Use proper logging libraries instead
