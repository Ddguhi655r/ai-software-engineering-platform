# Deploying

## What can go on a free host, and what cannot

The generator cannot run on free hosting, for three separate reasons.
None of them is about the code being unfinished:

**Time.** A single planning pass took over two minutes in real use.
Free tiers cut a request off after roughly 30–60 seconds, so the request
dies long before the plan is ready.

**Resources.** Generating a project creates a virtual environment,
installs packages, runs migrations and executes a test suite. Free tiers
give around 512MB of memory and a disk that is wiped on restart.

**Safety.** The platform runs code that a language model wrote, from an
idea a visitor typed. On your own machine that is the whole point. On a
public server with no sandbox it is a way for a stranger to execute code
on your host, and `DEFAULT_PERMISSION_CLASSES` is currently `AllowAny`,
so nothing stops them.

What *can* be deployed free is the interface, as a demo. That is enough
to show the plan review, the app preview, the 3D background and the
Arabic and English layouts to anyone with a link.

---

## Deploy the demo (free)

The demo is a static build with a fixed sample plan and generation
switched off. It needs no backend and no API key.

```bash
cd frontend
npm install
VITE_DEMO_MODE=true npm run build
```

The result is in `frontend/dist/`. Upload that folder to any static
host — Netlify, Vercel, Cloudflare Pages and GitHub Pages all have a
free tier that is sufficient.

The app labels itself as a demo on screen and disables the approve
button, so nobody mistakes the sample plan for live output.

### Netlify or Vercel

Point them at the repository and set:

- Base directory: `frontend`
- Build command: `npm run build`
- Publish directory: `frontend/dist`
- Environment variable: `VITE_DEMO_MODE` = `true`

`netlify.toml` and `vercel.json` in this repository already contain
these settings, including the rewrite that a single-page app needs so a
refresh on `/ai-builder` does not return 404.

---

## Running the real thing against a deployed backend

If you later host the backend somewhere that can actually run it — a
paid VPS, or your own machine — build the frontend without demo mode and
point it at that backend:

```bash
VITE_API_URL=https://your-backend.example.com npm run build
```

`VITE_API_URL` defaults to `http://localhost:8000`, so local development
needs no configuration.

Before exposing a backend publicly, at minimum:

- Set `DJANGO_DEBUG=false` and fill `ALLOWED_HOSTS`
- Change `DEFAULT_PERMISSION_CLASSES` from `AllowAny` to
  `IsAuthenticated`
- Add an owner field to `GenerationSession` so one user cannot read,
  download or delete another user's projects
- Sandbox or disable `/api/ai/run/`, which executes generated code
- Rate-limit the planning and generation endpoints, which cost money per
  request

Until those are done, run it locally.
