# CodeForge Agency — Live Dashboard

Real-time monitoring dashboard for the CodeForge autonomous AI software
development agency. Polls a backend API every 5 seconds and visualizes the
funnel, P&L, recent events, leads, and built applications.

## Stack

React 19 + TypeScript + Vite + TanStack Start + Tailwind v4.

## Setup

```bash
bun install   # or: npm install
```

## Configure the API URL

The frontend reads the backend URL from `VITE_API_URL`. Create a `.env` file
in the project root:

```bash
VITE_API_URL=http://localhost:8000
```

If unset, it defaults to `http://localhost:8000`.

## Run the dev server

```bash
bun dev   # or: npm run dev
```

Then open the URL printed in the terminal.

## Build for production

```bash
bun run build
bun run preview
```

## Expected API endpoints

- `GET /health` → `{ status: "ok" }`
- `GET /api/funnel` → `{ prospected, contacted, replied, won, built, conversion? }`
- `GET /api/pnl` → `{ earned, spent, net, mode: "live"|"mock" }`
- `GET /api/events?limit=20` → newest-first array of event objects
- `GET /api/leads` → array of lead objects
- `GET /api/built` → array of built-app objects (`lead_id`, `price_usd`, `tests_passed`, `app_dir`, `ts`)

## Features

- Auto-refresh every 5s with manual refresh button
- Dark/light theme toggle (persisted in localStorage)
- Sortable leads table with stage filter
- Click any built-app card to inspect its full JSON payload
- Graceful error handling with retry when the API is unreachable
