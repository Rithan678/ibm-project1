# IPL Match Intelligence — browser dashboard

This frontend uses plain HTML, CSS, and JavaScript with Vite as a development server and static build tool. It has no React dependency. Dashboard content is loaded from `public/dashboardData.json`; charts are rendered as HTML bars and inline SVG, and analysis plots are served from `public/`.

## Run locally

From this directory:

```bash
npm install
npm run dev
```

Open the local URL printed by Vite, usually `http://localhost:5173`.

## Rebuild dashboard data

From the project root, run:

```bash
python export_dashboard_data.py
```

This refreshes `public/dashboardData.json` and the static analysis assets used by the browser dashboard.

## Build static site

```bash
npm run build
npm run preview
```

The generated static site is written to `dist/`.
