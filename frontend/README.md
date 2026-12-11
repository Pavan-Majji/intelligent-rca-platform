# frontend

React 18 + Vite dashboard. Node.js 20+.

```bash
npm install
npm run dev            # http://localhost:5173  (/api is proxied to http://127.0.0.1:8000)
npm test               # Vitest + Testing Library
npm run lint           # ESLint
npm run format         # Prettier
npm run build          # production build in dist/
```

## Folder rules

| Folder                 | What goes there                                                                                               |
| ---------------------- | ------------------------------------------------------------------------------------------------------------- |
| `src/app/`             | Root component, route table (`AppRoutes.jsx`), global providers                                               |
| `src/config/`          | `env.js` (environment variables) and `routes.js` (URLs and menu entries)                                      |
| `src/layouts/`         | Page frame: `MainLayout`, `Sidebar`, `Topbar`                                                                 |
| `src/components/`      | Shared UI. One folder per component with its `.module.css`; export from `index.js`                            |
| `src/features/<name>/` | One module: `pages/`, `components/`, `hooks/` (dashboard, experiments, incidents, services, settings, health) |
| `src/hooks/`           | Reusable effects: `useAsync`, `useInterval`, `useLocalStorage`, `useDebouncedValue`, ...                      |
| `src/services/api/`    | `ApiClient` + one file per backend module. The only place that calls `fetch`                                  |
| `src/utils/`           | Pure helpers (formatting, class names)                                                                        |
| `src/styles/`          | Design tokens and theme variables (light, dark, system)                                                       |

Use the `@/` alias for imports from `src/` (for example `import { Button } from "@/components"`).

## Configuration

`VITE_API_BASE_URL` (default `/api/v1`). See `.env.example`.
