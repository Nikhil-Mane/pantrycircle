# PantryCircle: Application Overview

A short, practical guide to what PantryCircle is, how it is built, and how to run it. For the full detail (test cases, decisions, security, limitations), see [README.md](README.md).

---

## 1. What is the application?

PantryCircle is a **recipe-sharing web application**. People create an account, publish recipes with photos and a video, and discover other people's recipes using detailed filters. They can rate, comment, save, follow cooks, and chat one-to-one. Content is checked automatically (word list, or Azure AI if configured) and by administrators. The interface is available in six languages: English, Hindi, Mandarin, Russian, Spanish and French.

---

## 2. Architecture

PantryCircle is a **modular monolith**: one backend application, one database, shipped as a single Docker image that also serves the built React frontend.

```
 Browser (React app, built into static files)
    |  HTTPS (cookies)            WebSocket (chat signals)
    v
 FastAPI application (one Docker image)
   routers  ->  services  ->  repositories  ->  PostgreSQL
   background worker (email queue, delayed content checks)
   serves the React files and /api/*
    |                |                  |
    v                v                  v
 PostgreSQL      File storage        SMTP server
 (data, email    (photos, videos,    (Mailpit locally)
  queue,          profile pictures)
  sessions,
  rate limits)                  Optional: Azure AI Content Safety
```

**Layers (backend):** each feature folder follows the same pattern.

| File | Job |
|---|---|
| `router.py` | HTTP only: reads the request, calls the service, returns the answer |
| `schemas.py` | Pydantic models that validate input and shape output |
| `service.py` | Business rules and transaction boundaries |
| `repository.py` | Database queries |
| `models.py` | Database table definitions |

**Design choices worth knowing**
- PostgreSQL does several jobs (data, sessions, rate-limit counters, email queue, chat signals), so no Redis or message broker is needed.
- Sessions are server-side, stored in HttpOnly cookies, and can be revoked instantly.
- Emails are written to a database queue (outbox) and sent by a background worker, so none are lost and failures are retried.
- Chat messages are sent over normal HTTPS; a WebSocket only tells the page to fetch new messages.

---

## 3. Services used

### Backend
| Item | Technology |
|---|---|
| Language / framework | Python 3.13, **FastAPI** |
| Validation | Pydantic |
| Database access | SQLAlchemy 2 (async) with asyncpg |
| Migrations | Alembic |
| Server | Uvicorn |
| Passwords | Argon2id (argon2-cffi) |
| Images | Pillow (photos are re-encoded) |
| Email sending | aiosmtplib |
| Package manager | uv |

Backend feature modules (`backend/app/modules/`): `auth`, `users`, `preferences`, `recipes`, `search`, `social`, `subscriptions`, `notifications`, `moderation`, `admin`, `chat`, `health`.

### Frontend
| Item | Technology |
|---|---|
| Framework | **React 19** with TypeScript |
| Build tool | Vite |
| Styling | Tailwind CSS 4 |
| Routing | React Router |
| Server data / caching | TanStack Query |
| Languages | react-i18next (six translation files in `frontend/src/i18n/locales/`) |

### Mail service
- **Locally:** [Mailpit](https://mailpit.axllent.org/), a fake inbox started by Docker Compose. Every email the app sends (confirmation links, 2FA codes, warnings, new-follower and new-recipe notices) arrives at <http://localhost:8025>. Nothing is sent to real addresses.
- **Mechanism:** the app saves each email to the `outbox_jobs` table; a background worker sends it over SMTP and retries on failure.
- **Real delivery:** the code supports any SMTP server through the `SMTP_*` settings. The planned Azure setup also uses Mailpit, password protected, so nothing reaches real addresses (see [docs/DEPLOY-AZURE-PLAN.md](docs/DEPLOY-AZURE-PLAN.md); not deployed yet).

### Other services
| Service | Purpose |
|---|---|
| PostgreSQL 17 | Main database |
| Docker / Docker Compose | Runs app, database and Mailpit |
| Azure AI Content Safety (optional) | AI content checking; set `MODERATION_PROVIDER=azure`. Default is a built-in word list |

---

## 4. How to run the application

**Needs:** Docker Desktop, running. Python and Node are only needed to change the code.

1. Open a terminal in the `pantrycircle/` folder.
2. Copy `.env.example` to `.env` and set two values:
   - `DB_PASSWORD`: any long random text.
   - `SECRET_KEY`: at least 32 random characters, e.g. `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
3. Start everything:
   ```
   docker compose up --build -d --wait
   ```
4. Create the database tables (first run, and after any new migration):
   ```
   docker compose run --rm app alembic upgrade head
   ```
5. Open the app.

| Address | What it is |
|---|---|
| <http://localhost:8000> | The application |
| <http://localhost:8000/api/docs> | Interactive API documentation |
| <http://localhost:8025> | Mailpit inbox (all outgoing email) |

**Notes**
- Use `localhost`; other addresses are refused on purpose.
- Port 8000 busy? Set `APP_HOST_PORT` in `.env`.
- Stop with `docker compose down`. **Do not add `-v`** unless you want to delete the database and uploaded files.
- A fresh install is empty: sign up, then confirm your email from the Mailpit inbox.

**Running for development (without rebuilding the image)**
```
docker compose up -d db mail
# backend (in backend/)
uv run uvicorn app.main:create_app --factory --reload
# frontend (in frontend/)
npm ci
npm run dev        # opens http://localhost:5173
```
Backend needs `DB_PASSWORD`, `SECRET_KEY`, `EXTRA_ALLOWED_ORIGINS=["http://localhost:5173"]` and `PUBLIC_BASE_URL=http://localhost:5173` in `backend/.env`.

---

## 5. Key features

- **Accounts:** sign-up with unique username, email and phone; email confirmation; optional profile picture and bio; password reset by emailed single-use link.
- **Login:** username, email or phone; optional two-factor login by emailed 6-digit code; "Remember me" device token.
- **Recipes:** structured ingredients, equipment, numbered steps, nutrition, cost, cuisine, course; up to 5 photos and 1 MP4 video (videos need administrator approval); edit and delete by the owner only.
- **Search and filters:** keyword, veg / non-veg toggle, diet (vegetarian, eggetarian, pescetarian, vegan, Jain), cuisine, course, cost, cooking time, speed, difficulty, calories, protein, rating, ingredients, "cook with what I have", equipment.
- **Sorting:** Recommended, Trending, Most viewed, Newest, Top rated.
- **Social:** 1 to 5 star rating (one per person, changeable), comments, save recipes, share, follow/unfollow cooks with follower counts and email notices.
- **Chat:** one-to-one messaging with saved history, unread counts and live delivery.
- **Content moderation:** comments, recipe text, photos, names, bios and chat are checked. Three warnings suspend an account for 7 days; administrators can permanently ban.
- **Languages:** six built-in languages, remembered, and compatible with browser translation.
- **Responsive design:** works from 320 px phones to wide desktops.
- **Security:** Argon2id passwords, server-side sessions, CSRF protection, rate limits, upload checks, security headers.

---

## 6. User roles

PantryCircle has three kinds of people, plus an account status that restricts what a regular user can do.

| Role | How you get it | What you can do |
|---|---|---|
| **Visitor** (not logged in) | Default | See the welcome page; sign up, log in, reset password |
| **Registered user** | Sign up and confirm email | Publish and edit your own recipes, search, rate, comment, save, share, follow, chat, edit your profile, set preferences and two-factor login |
| **Administrator** | Granted only by command line: `docker compose exec app python -m app.admin_cli grant <username>` (revoke with `revoke`) | Everything a user can, plus review the moderation queue (held content and videos), remove content, view an account, reverse warnings, end suspensions and permanently ban. Must use two-factor login. Can see only flagged chat messages, never whole private chats |

**Account status** (stored on each user): `pending` (email not confirmed yet), `active`, `suspended` (after three active warnings; login blocked and content hidden for 7 days).

---

## 7. Database

- **Engine:** PostgreSQL 17, running in Docker (`db` service), data kept in the `db-data` volume. Uploaded files are kept in the separate `media` volume.
- **Access:** SQLAlchemy 2 async models; every schema change is an **Alembic migration** in `backend/alembic/versions/` (accounts, recipes, social, moderation, chat, optional recipe facts).
- **Create / update tables:** `docker compose run --rm app alembic upgrade head`
- **Look inside (read-only):**
  ```
  docker compose exec -e PGOPTIONS="-c default_transaction_read_only=on" db psql -U pantrycircle -d pantrycircle
  ```
  then `\dt` lists the tables.

**Tables**

| Area | Tables |
|---|---|
| Accounts | `users`, `user_preferences`, `sessions`, `device_tokens`, `one_time_tokens` |
| Recipes | `recipes`, `recipe_steps`, `ingredients`, `recipe_ingredients`, `equipment`, `recipe_equipment`, `recipe_tags`, `recipe_media`, `recipe_views` |
| Social | `comments`, `ratings`, `saved_recipes`, `follows` |
| Chat | `conversations`, `messages` |
| Safety | `moderation_items`, `warnings`, `audit_log`, `banned_identities` |
| Operations | `outbox_jobs` (email queue), `rate_limits` |

**Key database rules**
- Unique username, email and phone.
- One rating, one follow and one save per person per recipe.
- Foreign keys with cascading deletes, so a permanent ban removes the user's recipes, comments, ratings, chats and so on.
- Indexes on search fields; GIN indexes for ingredient/equipment matching; trigram search for titles.
- Stored counters (ratings, comments, views) updated in the same transaction as the change.
- Recipe types use single-table inheritance: `Recipe` > `VegRecipe` / `NonVegRecipe` > `EggRecipe` / `SeafoodRecipe`.

**Settings (`.env`):** `DB_PASSWORD` (required; the database keeps the password it was first created with), `DB_HOST_PORT` (default 5432).
