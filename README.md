# MedMemory AI v2 (neon green + neon white)

Everything is in ONE flat folder: no sub-folders, so drag-and-drop uploads to GitHub cannot break it.

## Files (all must be at the repo root)
| File | Purpose |
|---|---|
| `index.html`, `site-app.js`, `site-style.css`, `neon.css`, `conflict-guard.js` | The website (neon theme + Conflict Guard Live) |
| `handler.js` | Serverless entry for every `/api/*` call |
| `routes.js`, `ai.js`, `store.js`, `qr.js` | Backend: auth, records, AI engine (Gemini + safety rules), data, QR |
| `vercel.json`, `package.json` | Vercel and dependency config |
| `.env.example`, `.gitignore`, `README.md` | Docs / config (hidden files are included) |
| `local-server.js`, `selftest.js` | Optional: run locally / run 29 automatic API checks |

## Deploy (GitHub + Vercel)
1. Unzip. Open the unzipped folder, press Ctrl+A, and **drag all files into the GitHub upload box** (new repo, empty).
2. Check the repo: you should see the files above directly in the list. No `.zip` files, no folders.
3. Vercel: Add New > Project > import the repo. Framework "Other". Leave build/output settings empty.
4. Before deploying, add Environment Variables: `JWT_SECRET` (any long random text, required), `GEMINI_API_KEY` (optional, real AI), `DATABASE_URL` (optional, PostgreSQL so data is kept).
5. Deploy. Open `your-site.vercel.app/api/health` and you should see `{"ok":true,...}`.

Vercel may print a note that `builds` is in use. That is expected for this flat layout.

## If something goes wrong
- **Page shows "Site files did not load"**: a file is missing from the repo root. The message names it. Upload it and redeploy.
- **White screen / 404 on the site**: files are inside a folder or zipped. Upload them flat.
- **Login works but AI replies are simple**: add `GEMINI_API_KEY`. Without it the built-in rule engine answers.
- **Data disappears after a while**: add `DATABASE_URL` (free Neon or Supabase database).

## Demo accounts (password `demo123`)
Patients: riya@medmemory.in, aman@medmemory.in. Doctors: priya@medmemory.in, arjun@medmemory.in.

## Run locally
`npm install`, then `node local-server.js` and open http://localhost:3000.
