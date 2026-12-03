# Frontend — ServiceHub

Next.js 16 (App Router) + TypeScript + Tailwind CSS.

```bash
npm install
npm run dev      # http://localhost:3000
npm run lint
npm run build
```

The API address comes from `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`).

- `src/app/` — pages (one folder per route)
- `src/components/` — reusable UI
- `src/lib/api.ts` — every call to the backend
- `src/lib/auth-context.tsx` — logged-in user state
- `src/types/` — types matching the API responses

See the main [README](../README.md) for the full setup.
