# Backend Work Spec — social-media-app (FastAPI)

Source of truth for backend fixes. Derived from reading `backend/app/**` + `frontend/src/lib/api.ts` + `frontend/src/routes/**` on 2026-09-18. `API_ENDPOINTS.md` is **stale** (documents `/auth/*` prefix and `{username}` path params that do not exist) — do not build from it until P1-1 is done.

## 1. Stack truth

| Layer | Actual |
|---|---|
| Framework | FastAPI (`backend/app/main.py`) |
| ORM | Tortoise ORM async (`app/models.py`, `app/database.py`, `register_tortoise(..., generate_schemas=True)`) |
| DB | Postgres 16 via `docker-compose.yml` (`postgres://DB_USER:DB_PASSWORD@DB_HOST:DB_PORT/DB_NAME`) |
| Cache / sessions | Redis 7 (`redis.asyncio`): `blacklist:{jti}`, `refresh:{token}`, `user:username:{username}` (5 min TTL) |
| Auth | JWT access (30 min, `HS256`, `jti` claim) + opaque refresh UUID (7 d) in `HttpOnly` cookies; `OAuth2PasswordRequestForm` on `POST /token` |
| Pagination | `fastapi-pagination` — mixed: some routes return `Page[T]`, some return `list[T]` (see §3) |
| Realtime | Raw `WebSocket` at `WS /ws/{room_id}/{client_id}` (`app/ws/connections.py` + `app/ws/manager.py`), REST history at `GET /messages/{room_id}` |
| Run | `docker compose up` (db + redis + api) or `uvicorn app.main:app --reload` on :8000, docs at `/docs` |
| Env | See `.env.example`: `POSTGRES_*`, `DB_USER/DB_NAME/DB_HOST/DB_PORT`, `SECRET_KEY`, `REDIS_URL` |

Frontend contract: TanStack Start on :3000, `VITE_API_URL=http://localhost:8000`, `VITE_WS_URL=ws://localhost:8000`, `credentials: 'include'` on every call. Full client in `frontend/src/lib/api.ts`.

## 2. Do-not-commit warning (working tree, 2026-09-18)

`git status` on `backend/` shows **uncommitted TEMP-LAN debug** on branch `feat/forge-cli`:

- `app/main.py:13` — `origins` includes `http://10.0.0.206:3000` (`# TEMP-LAN-VERIFY: revert before commit`)
- `app/auth.py` — `secure=False` on all 4 `set_cookie` calls (`# TEMP-LAN-DEV: revert before commit`)

This spec commit intentionally includes **only** `BACKEND_SPEC.md`. Do not `git add -A` until the TEMP lines are reverted to `secure=True` and `origins = ["http://localhost:5173", "http://localhost:3000"]` (or env-driven origins).

## 3. Actual route table (code, not docs)

Auth (`app/auth.py`, no prefix):

| Method + path | Auth | Returns |
|---|---|---|
| `POST /register` `{username, email, display_name, password}` | no | `UserRead` |
| `POST /token` form-encoded `username/password` | no | sets `access_token` + `refresh_token` cookies |
| `POST /token/refresh` | refresh cookie | rotates both cookies |
| `POST /logout` | best-effort | blacklists `jti`, deletes refresh, clears cookies |
| `GET /users/me/` (trailing slash) | access cookie | `UserRead` |

Users / bio (`app/routers/users.py`, `bio.py`):

| Method + path | Auth | Notes |
|---|---|---|
| `GET /users` | **none** | returns **all** users incl. email |
| `GET /users/by-username?username=` (query, not path) | access | Redis-cached `ProfileRead`; frontend `api.profile()` uses this |
| `GET /users/by-id?user_id=` (query, not path) | access | |
| `PATCH /users/display-name?display_name=` | access | `redis.delete` missing `await` (`users.py:69`) |
| `GET /recommend` | access | `Page[UserDisplayNameRead]`, `random.shuffle` over full table |
| `GET /bio`, `PATCH /bio` | access | own bio |
| `GET /bio/by-username/{username}` | **none** | public read — intentional |
| `PATCH /bio/by-username/{username}` | **none — BUG, see P0-1** | edits anyone's bio unauthenticated |

Posts / likes / comments / follows (`posts.py`, `comments.py`, `follows.py`):

| Method + path | Auth | Notes |
|---|---|---|
| `GET /posts` → `list[PostsRead]` | access | **no pagination, no `has_liked`** |
| `GET /posts/by-username?username=` → `Page` | access | no `has_liked` |
| `GET /posts/by-user-id?user_id=` → `Page` | access | no `has_liked`, no counts |
| `GET /post/{id}` → `PostDetailRead` | access | no `has_liked` |
| `POST /posts` `{title, content}` | access | frontend derives `title` from first line (255-char cap) |
| `DELETE /posts/{post_id}` | owner only | |
| `POST /posts/{post_id}/like` → 400 if already liked | access | |
| `DELETE /posts/{post_id}/unlike` → 404 if not liked | access | DESIGN.md reports unlike as server no-op — verify vs `has_liked` bug |
| `GET /post/{id}/is_liked`, `GET /comment/{id}/is_liked` | access | per-item fallback already exists |
| `POST /posts/{post_id}/comments`, `GET /posts/{id}/comments` → `list`, `GET /comments` → `list`, `DELETE /comment/{id}` | access | delete has **no owner check** |
| `POST /comments/{id}/like`, `DELETE /comments/{id}/unlike` | access | return full `CommentRead` (unlike posts which return `{message, like_count}`) |
| `POST /user/{id}/follow` | access | **no self/duplicate guard — 500 on dup** |
| `DELETE /user/{id}/unfollow` | access | 404 if not followed |
| `GET /follows` → `list` | access | unscoped — returns every follow row |
| `GET /following` → `Page[PostDetailRead]` | access | sets `has_liked` per post (N+1) |
| `GET /feed` → `Page[PostsRead]` | access | excludes own posts, sorts by `-like_count`, sets `has_liked` (N+1) |
| `GET /follow/mutuals` | access | |

Rooms / messages / WS (`rooms.py`, `messages.py`, `ws/connections.py`):

| Method + path | Auth | Notes |
|---|---|---|
| `GET /rooms` → `Page[RoomRead]` | access | **500s in prod — `Room.all()` without `members` prefetch**; frontend avoids it, uses `by-username` |
| `GET /rooms/by-username/{username}` → `Page` | access | frontend thread list (`api.rooms`) |
| `POST /rooms/{user_id}` (DM), `POST /rooms` (group) | access | DM creates duplicates — no pair-uniqueness |
| `PATCH /room/name/{room_id}` `{name}` | access | group rename |
| `PATCH /room/{client_id}/{room_id}` (add member), `GET /room/{room_id}/members`, `DELETE /rooms/{room_id}` | access | |
| `GET /rooms/{room_id}` | access | **missing `await`** (`rooms.py:66`) — `Room.get_or_none(...)` coroutine is always truthy, 404 never fires |
| `GET /messages`, `POST /messages`, `GET /messages/{room_id}` → `Page[MessageRead]` | access | history via `apaginate` with `sender, room, room__members` prefetch |
| `WS /ws/{room_id}/{client_id}` | **none (path id only)** | stores raw JSON-string envelope as `Message.content`; broadcasts to room minus sender; auto-adds sender to room |

## 4. What frontend actually needs (keep green)

- `/` feed tabs: `GET /posts?page=&size=` (All), `GET /feed` (For You), `GET /following` (Following), `POST /posts`, like/unlike, `GET /recommend` + follow/unfollow. Like toggle is optimistic + session-overlay (`frontend/src/routes/index.tsx:340-357`) because `has_liked` is unreliable.
- `/login`: `POST /token` form-encoded, `GET /users/me/` bounce. Register call sends `{username, email, password}` **without** `display_name` although backend `UserCreate` requires it — confirm registration path works.
- `/messages` + `/messages/$roomId`: `GET /rooms/by-username/{username}`, `POST /rooms/{userId}`, `POST /rooms`, `PATCH /room/name/{roomId}`, `GET /messages/{roomId}`, `WS /ws/{roomId}/{clientId}` with `encodeMessage/decodeMessage` envelope (`api.ts:182-204`).
- `/profile/$username`: `GET /users/by-username?username=`, `GET /bio/by-username/{username}`, `GET /posts/by-username?username=`, follow/unfollow, `POST /logout`.
- `/post/$postId`: `GET /post/{id}`, `GET /posts/{id}/comments`, `POST /posts/{postId}/comments`, comment like/unlike.

## 5. Work items

### P0 — security / crash / wrong-data (do first)

- [ ] **P0-1 Unauthenticated bio edit.** `PATCH /bio/by-username/{username}` (`bio.py:39-49`) takes no `TokenDep`. Anyone can rewrite anyone's bio. Fix: require `TokenDep`, restrict to own bio (or owner/admin role); add regression test (PATCH without cookie → 401, PATCH another user's bio as non-owner → 403).
- [ ] **P0-2 Revert TEMP-LAN debug before any deploy.** `app/auth.py` (`secure=False` ×4), `app/main.py:13` (LAN origin). Restore `secure=True` (+ `samesite` policy for prod) and localhost-only/env-driven origins. Acceptance: `git diff` shows no `TEMP-` markers; login still works on :3000 via `http://localhost:3000` origin.
- [ ] **P0-3 Missing `await` on room fetch.** `rooms.py:66`: `room = Room.get_or_none(...)` → `room = await Room.get_or_none(...)`. Acceptance: `GET /rooms/{bad-uuid}` → 404, not 500/200-coroutine.
- [ ] **P0-4 Fix or deprecate `GET /rooms`.** `Room.all()` without `members` prefetch 500s on `RoomRead` serialization. Either prefetch (`prefetch_related("members")` + `apaginate`) with a test, or remove route and update docs. Acceptance: no 500 on seeded DB; frontend note in `api.ts:138-141` resolved or confirmed.
- [ ] **P0-5 Consistent `has_liked` / `has_followed`.** `GET /posts`, `/posts/by-username`, `/post/{id}`, `/posts/by-user-id` never set `has_liked`; `GET /users/by-username` never sets `has_followed`. Feed/following do (via N+1). Result: frontend keeps a `likedIds` session overlay. Fix: annotate/batch-load `has_liked` (and `has_followed` on profile) on every post/user payload. Acceptance: like → refetch shows `has_liked: true`; unlike → `false`; overlay code can be deleted.
- [ ] **P0-6 Follow guards.** `POST /user/{id}/follow` 500s on duplicate (`unique_together`) and allows self-follow. Fix: 409/400 on duplicate + self-follow with `get_or_none` check. Test both.
- [ ] **P0-7 Comment delete authz.** `DELETE /comment/{id}` (`comments.py:109-114`) deletes anyone's comment. Require owner (mirroring `DELETE /posts/{post_id}`). Test: non-owner → 403.

### P1 — contract drift / consistency (do second)

- [ ] **P1-1 Rewrite `API_ENDPOINTS.md` from §3.** It documents `/auth/*`, `/users/by-username/{username}`, `/posts/by-user-id/{user_id}` path params that don't exist. Regenerate from OpenAPI (`/docs` / `openapi.json`) and re-add the "Frontend Use Case" column. Keep `frontend/src/lib/api.ts:3-5` header in sync.
- [ ] **P1-2 Standardize pagination.** `GET /posts`, `/follows`, comments return bare `list`; feed/following/rooms return `Page`. Frontend `page()` helper tolerates both but `api.posts()` does not. Pick `Page` everywhere (or document the split) and update client.
- [ ] **P1-3 Idempotent like/unlike.** Posts: like→400 / unlike→404; comments: like→400 / unlike→400 with different bodies. Frontend toggles optimistically and toasts raw errors. Decide: `POST` idempotent-200 vs 409, `DELETE` idempotent-200 vs 404, unify posts+comments, document.
- [ ] **P1-4 Cache correctness.** `users.py:69` missing `await` on `redis.delete`; profile cache (5 min) never invalidated on bio update (`bio.py`), follow/unfollow (counts stale), or display-name change. Fix awaits + invalidate `user:username:{username}` on all three; consider invalidating on new post (`posts_count`).
- [ ] **P1-5 `GET /users` exposure.** Currently no-auth, returns all emails. Require auth and either paginate + strip email or restrict to search. Confirm frontend doesn't depend on it (it uses `/recommend`).
- [ ] **P1-6 Registration contract.** `UserCreate` requires `display_name` but frontend `api.register` omits it; no email-uniqueness check (only username), no password rules. Align schema/client, add email-taken 400, minimum password length.
- [ ] **P1-7 DM uniqueness.** `POST /rooms/{user_id}` creates a new room every call; frontend dedupes client-side (`messages/index.tsx:173-175`). Enforce one DM per pair (lookup by member set) or document duplicates as intended.

### P2 — perf / hygiene (as time allows)

- [ ] N+1 `has_liked` loops in `get_feed` / `get_following` — batch into one `Like.filter(...).values_list` query.
- [ ] `GET /recommend` loads entire user table + `random.shuffle` — add `limit` param, exclude self + already-followed server-side.
- [ ] WS: no auth (any `client_id` in path), stores JSON envelope string in `content` (needs `decodeMessage` client-side), no history pagination params, no membership check on `GET /messages/{room_id}`. Decide minimal auth (cookie on connect) + plain-text content + membership gate.
- [ ] `Notification` model (`models.py:120-131`) has no router — wire or delete.
- [ ] `GET /follows` unscoped (returns whole table) — scope to current user or remove.
- [ ] `POST /posts/{post_id}/comments` doesn't verify post exists; `create_message` trusts client `sender` object — derive sender from token.
- [ ] `requirements.txt` referenced in `README.md:91` doesn't exist (project uses `uv` + `pyproject.toml`) — fix run docs; add `make`/`seed` docs for `scripts/generate_*.py`.
- [ ] CORS origins hardcoded — move to env (`FRONTEND_URL`, allow :3000/:5173 local).

## 6. Definition of done

1. P0 items fixed with regression coverage (authz 401/403, 404s, duplicate-follow 409, `has_liked` round-trip).
2. `API_ENDPOINTS.md` regenerated from `/openapi.json` and matches §3; `api.ts` header comment updated.
3. No `TEMP-` markers in tree; `git diff main` contains only intended files.
4. Manual pass: register → login → post → like/unlike → follow/unfollow → comment → DM + group WS → profile counts, on :3000 vs :8000 with clean cookies.
5. `docker compose up --build` + `uv run` both boot; `/docs` loads.

## 7. Non-goals

No image uploads, no notifications/background jobs, no feed ranking changes, no frontend redesign, no prod deploy config. Those stay closed until P0–P1 land.
