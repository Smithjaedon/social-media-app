# Social Media App — Recode Plan

## What Spark already gives you

You are not starting from zero. Spark scaffolds:

- Auth (register, login, token refresh, logout, `/users/me`) with JWT access/refresh tokens stored as HTTP-only cookies, Redis-based token blacklisting
- User model (id, username, email, hashed_password) + matching schemas
- SQLAlchemy async engine + session management with asyncpg
- Alembic migrations (already initialized)
- Redis connection (used for auth, extendable for caching)
- Service layer pattern (`app/services/`) separating business logic from routes
- CORS configured for localhost:5173
- process-compose for running web + redis locally
- Logging middleware + structured logging setup
- Tests directory scaffold (`tests/unit`, `tests/integrations`)

Everything below is **what you add on top**.

---

## Phase 1: Models + Alembic Migration

**Goal**: Create all database models and your first real migration.

**Why this matters**: Models are the foundation. Getting them right means everything else (services, routes, queries) flows cleanly. One migration to rule them all avoids messy migration chains later.

**Step-by-step**:
1. Add `created_at` and `updated_at` timestamp columns to the existing `User` model (TZ-aware, server-default for `created_at`, on-update for `updated_at`)
2. Add optional `bio` (Text, nullable) and `avatar_url` (String, nullable) to `User`
3. Create `Post` model with: id (UUID PK), author_id (FK to users), content (Text), created_at, updated_at
4. Create `Comment` model with: id (UUID PK), post_id (FK to posts), author_id (FK to users), content (Text), created_at, updated_at
5. Create `Like` model with: id, user_id (FK), post_id (FK), unique constraint on (user_id, post_id) so one like per user per post
6. Create `Follow` model with: id, follower_id (FK to users), followed_id (FK to users), unique constraint on (follower_id, followed_id), created_at
7. Disable `create_all` in `init_db()` — from now on, **Alembic only**
8. Run `alembic revision --autogenerate -m "initial models"`, then `alembic upgrade head`

**Key decisions**:
- `created_at` with `server_default=func.now()` so the DB sets the timestamp, not Python
- `updated_at` with `onupdate=func.now()` so updates are automatic
- UUIDs for all PKs (safe, distributed-friendly, no sequential ID guessing)
- Explicit FK constraints — let the DB enforce referential integrity

**Quality bar**:
- Every FK has `ondelete="CASCADE"` (delete post → delete its comments and likes)
- Composite unique constraints where they belong
- Indexes on FK columns for join performance

**Expected outcome**: `alembic upgrade head` runs clean, tables exist in DB with correct columns, constraints, and indexes. You can verify with `psql` or a SELECT query.

---

## Phase 2: Posts CRUD

**Goal**: Create, read, update, delete posts.

**Why this matters**: Your first full CRUD cycle. It establishes the pattern every feature follows: schema → service → router → register in app.

**Step-by-step**:
1. Add Post schemas: `PostCreate` (content), `PostUpdate` (content, optional), `PostRead` (all fields + author info)
2. Create `app/services/post_service.py` with:
   - `create_post(session, user_id, content)` — creates and returns the post
   - `get_post(session, post_id)` — single post with author
   - `get_posts(session, skip, limit)` — paginated, ordered by newest
   - `update_post(session, post_id, content)` — returns updated post or None if not found
   - `delete_post(session, post_id)` — returns bool if deleted
3. Create `app/routers/posts.py` with tag="posts":
   - `GET /posts` — public, paginated list
   - `GET /posts/{id}` — public, single post
   - `POST /posts` — authenticated, create
   - `PATCH /posts/{id}` — authenticated (owner only), update
   - `DELETE /posts/{id}` — authenticated (owner only), delete
4. Register the router in `main.py`

**Key decisions**:
- Owner checks live in the router layer, not the service. The service trusts the caller. The router enforces who can do what. This keeps services reusable.
- Pagination via `skip`/`limit` query params with sane defaults (0, 20)
- `PostRead` includes the author's username — eager-load the relationship

**Quality bar**:
- 404 when post doesn't exist (not None/empty)
- 403 when non-owner tries to update/delete
- Validation: max content length (e.g. 1000 chars)
- Python type hints everywhere

**Expected outcome**: You can create a post via `/posts`, see it in the list, edit it, delete it. Ownership enforced.

---

## Phase 3: Comments

**Goal**: Comment on posts.

**Why this matters**: Nested resource CRUD — a pattern that repeats any time data belongs to a parent. Establishes how you scope queries to a parent entity.

**Step-by-step**:
1. Add Comment schemas: `CommentCreate` (content, post_id), `CommentRead` (all fields + author username), `CommentUpdate` (content)
2. Create `app/services/comment_service.py`:
   - `create_comment(session, post_id, author_id, content)`
   - `get_comments_for_post(session, post_id, skip, limit)` — newest first
   - `update_comment(session, comment_id, content)`
   - `delete_comment(session, comment_id)`
3. Create `app/routers/comments.py` with tag="comments":
   - `GET /posts/{post_id}/comments` — list comments for a post
   - `POST /posts/{post_id}/comments` — authenticated, create
   - `PATCH /comments/{id}` — authenticated (owner only)
   - `DELETE /comments/{id}` — authenticated (owner only)

**Key decisions**:
- Nested under `/posts/{post_id}/comments` for the list + create (makes the relationship obvious in the URL)
- Flat `/comments/{id}` for update/delete (simpler for the client)
- Verify the post exists before allowing comment creation

**Quality bar**:
- Max content length on comments (e.g. 500 chars)
- Same 404/403 patterns as posts
- Return the created comment with author info

**Expected outcome**: You can add comments to any post, see them listed under the post, edit and delete your own.

---

## Phase 4: Likes

**Goal**: Like/unlike posts.

**Why this matters**: Idempotent actions — toggling a resource state. Unlike CRUD, there's no "update" phase. The same endpoint creates or destroys. Teaches you to design for toggles.

**Step-by-step**:
1. Add `LikeRead` schema (just returns like count + whether current user liked)
2. Create `app/services/like_service.py`:
   - `toggle_like(session, post_id, user_id)` — returns "liked" or "unliked" state
   - `get_post_likes(session, post_id)` — returns list of user IDs who liked
3. Create `app/routers/likes.py` with tag="likes":
   - `POST /posts/{post_id}/like` — authenticated toggle (like if not liked, unlike if liked)
   - `GET /posts/{post_id}/likes` — get users who liked

**Key decisions**:
- Single toggle endpoint instead of separate like/unlike. Less client logic, fewer race conditions.
- The response tells the client the new state so the UI doesn't have to guess.
- The unique constraint on (user_id, post_id) prevents duplicate likes at the DB level.

**Quality bar**:
- Return `{"liked": true/false, "like_count": N}` from the toggle
- Verify post exists before toggling

**Expected outcome**: Clicking like on a post toggles the state. Like count goes up/down. Repeated clicks are safe.

---

## Phase 5: Follows + Feed

**Goal**: Follow/unfollow users, see a feed of posts from followed users.

**Why this matters**: The core social graph feature. Introduces the idea of a "timeline" query — not just fetching data, but computing it from relationships. This is where the app starts feeling like a real social network.

**Step-by-step**:
1. Add `FollowRead` schema (follower count, following count, is_following status)
2. Create `app/services/follow_service.py`:
   - `follow_user(session, follower_id, followed_id)`
   - `unfollow_user(session, follower_id, followed_id)`
   - `get_followers(session, user_id, skip, limit)`
   - `get_following(session, user_id, skip, limit)`
   - `is_following(session, follower_id, followed_id)`
3. Create `app/services/feed_service.py`:
   - `get_feed(session, user_id, skip, limit)` — posts from followed users, newest first
4. Create `app/routers/follows.py` with tag="follows":
   - `POST /users/{username}/follow` — authenticated toggle
   - `GET /users/{username}/followers` — paginated list
   - `GET /users/{username}/following` — paginated list
5. Create `app/routers/feed.py` with tag="feed":
   - `GET /feed` — authenticated, paginated feed

**Key decisions**:
- Feed query: select posts where author_id IN (user's following list), ordered by created_at desc. Simple SQL join, no cache yet.
- Follow/unfollow as a toggle endpoint (same pattern as likes)
- Unique constraint on (follower_id, followed_id) prevents duplicates

**Quality bar**:
- Can't follow yourself (validation in service)
- Can't follow someone you already follow (DB constraint + graceful error)
- Feed is always newest-first, paginated

**Expected outcome**: You can follow/unfollow users. Your feed shows their posts in reverse chronological order. Followers/following counts work.

---

## Phase 6: User Profiles + Redis Caching

**Goal**: Profile pages with user info, their posts, follower counts. Cache profile data in Redis.

**Why this matters**: Profiles are read-heavy (viewed far more often than updated). Caching them is the most impactful performance optimisation you can do with Redis beyond auth. Also teaches cache invalidation — one of the hardest problems in CS.

**Step-by-step**:
1. Add `ProfileRead` schema (user info, bio, avatar_url, post_count, follower_count, following_count, is_following)
2. Create `app/services/profile_service.py`:
   - `get_profile(session, current_user_id, target_username)` — returns profile data
3. Add Redis caching layer:
   - Cache profile in Redis on read: `SET profile:{username}` with 5-minute TTL
   - Invalidate cache on profile update, follow/unfollow, or new post
4. Create `app/routers/profiles.py` with tag="profiles":
   - `GET /@{username}` — public profile (or `GET /profiles/{username}`)
   - `GET /@{username}/posts` — paginated posts by this user
   - `PATCH /profiles/me` — authenticated, update own bio/avatar

**Key decisions**:
- Cache-aside pattern: check Redis first, miss → query DB → populate cache
- 5-minute TTL is a reasonable balance between freshness and hit rate
- Invalidation happens on writes (profile update, new post, follow/unfollow)
- The `is_following` field is computed per-request (it's viewer-specific, so not cached globally)

**Quality bar**:
- Cache misses are silent — if Redis is down, the API still works (just slower)
- Never cache user-specific data (like `is_following`) in the shared cache key
- Profile update clears the cache for that user immediately

**Expected outcome**: Profile pages load fast. First request hits the DB, subsequent requests hit Redis. Cache clears on relevant updates.

---

## Phase 7: Real-Time Chat (WebSockets)

**Goal**: One-on-one direct messaging via WebSocket.

**Why this matters**: WebSockets are fundamentally different from REST — persistent connection, bidirectional, event-driven. This is the hardest technical feature and the one that teaches the most about async systems.

**Step-by-step**:
1. Create `ChatMessage` model with: id (UUID), sender_id (FK), recipient_id (FK), content (Text), created_at, room_id (String — e.g. sorted UUID pair)
2. Add ChatMessage schemas: `ChatMessageRead`, `ChatMessageCreate`
3. Create `app/services/chat_service.py`:
   - `send_message(session, sender_id, recipient_id, content)` — saves to DB
   - `get_conversation(session, user1_id, user2_id, skip, limit)` — paginated history
   - `get_conversations(session, user_id)` — list of users you've chatted with (latest message per pair)
4. Create WebSocket endpoint in `app/ws/chat.py`:
   - Authenticate via cookie/token on connect
   - Join a room based on (min_user_id, max_user_id) pairing
   - On message: save to DB, echo to room
   - Handle disconnect gracefully
5. Create REST fallback router `app/routers/chat.py` with tag="chat":
   - `GET /chat/{username}` — paginated conversation history
   - `GET /chat` — list conversations

**Key decisions**:
- Room ID = sorted concatenation of both UUIDs (e.g. `room:{a}_{b}` where a < b). Both users join the same room deterministically.
- WebSocket auth via the access_token cookie (same as REST) — verify on connect, close if invalid
- Messages persisted to DB (not ephemeral) — the WS is the delivery mechanism, Redis is not the message store
- REST endpoints exist as fallback for loading history (don't want to page through WS)

**Quality bar**:
- Messages delivered in order (use DB auto-increment or created_at ordering)
- Disconnected users don't lose messages (messages are stored, fetched on next load)
- Connection limits — one WS per user, reject duplicate connections
- Clean close frame on disconnect

**Expected outcome**: Two logged-in users can open a chat. Messages appear in real-time. History loads on connect. Closing and reopening preserves history.

---

## Phase 8: Tests

**Goal**: Test coverage for the critical paths.

**Why this matters**: Without tests, you can't refactor with confidence. Every senior engineer writes tests because they've been burned by "small" changes breaking production. This phase covers the testing pyramid: a few integration tests, many unit tests.

**Step-by-step**:
1. Add test dependencies: `pytest`, `pytest-asyncio`, `httpx`, `pytest-cov`
2. Create `tests/conftest.py` with fixtures:
   - Test database session (in-memory SQLite or test Postgres)
   - Test client (FastAPI TestClient with httpx AsyncClient)
   - Authenticated user fixture (register + login, return cookies)
   - Second user fixture (for follows/comments/etc.)
3. Write integration tests for:
   - Auth: register, login, refresh, logout, protected endpoint
   - Posts: CRUD, ownership enforcement
   - Comments: create under post, edit own, can't edit others'
   - Likes: toggle, double-toggle, count
   - Follows: follow, unfollow, can't follow self
   - Feed: posts from followed users appear, non-followed don't
   - Profile: returns correct data
4. Write unit tests for:
   - Service functions with mocked session
   - Validation logic (content length, etc.)

**Key decisions**:
- Integration tests use a real test DB (can spin up a test Postgres, or use SQLite for speed — prefer Postgres for accuracy)
- AsyncClient from httpx for testing async FastAPI endpoints
- Each test is independent — fixtures clean up after themselves
- Test the API through the router (not direct service calls) for integration tests — that's what breaks in production

**Quality bar**:
- Every authenticated endpoint tested with and without auth
- Edge cases: empty feed, self-follow, double-like, missing post
- Coverage: dont chase 100%, cover the paths that matter

**Expected outcome**: `pytest` runs and all tests pass. You can make changes and run tests to verify nothing broke.

---

## Phase 9: CI/CD + Docker + Deployment

**Goal**: Automated pipeline + containerized app + deployed somewhere free.

**Why this matters**: Code that only runs on your laptop doesn't exist. CI/CD makes every push a potential release, which forces you to keep the main branch green. Docker makes the environment reproducible — no "works on my machine."

**Step-by-step**:
1. Create `Dockerfile`:
   - Multi-stage build: dependency stage with uv, final stage with uv
   - Copy app code, install deps, run uvicorn
2. Create `docker-compose.yml` for local dev (app + postgres + redis) if you want a full Docker setup
3. Create `.github/workflows/ci.yml`:
   - Lint step: `ruff check .` (or install ruff)
   - Type-check step: `pyright` or `mypy`
   - Test step: `pytest` with appropriate env vars
   - Runs on push and PR to main
4. Dockerize the app and push to a container registry (Docker Hub or GitHub Container Registry)
5. Deploy to a free-tier host (Render or Railway):
   - Set up Postgres (Neon — already free)
   - Set up Redis (Redis Cloud free tier or Upstash)
   - Set env vars, deploy the Docker container
   - Set up automatic deploys from the main branch

**Key decisions**:
- Multi-stage Docker build keeps the final image small (no build tools in prod)
- uv in Docker for fast, reproducible installs
- Health check endpoint (`GET /health`) for the container orchestrator
- CI runs tests + lint before allowing merge — protect main

**Quality bar**:
- CI passes green on every PR
- Docker image builds in under 2 minutes
- Health endpoint returns 200 with DB + Redis connectivity
- Environment-specific config via env vars (not hardcoded)

**Expected outcome**: Push to main → CI runs tests → Docker image builds → deploys to Render/Railway. Your app is live at a public URL.

---

## Summary

| Phase | What you get | Approx time |
|-------|-------------|-------------|
| 1 | All models in DB, first Alembic migration | 1 session |
| 2 | Posts CRUD working | 1 session |
| 3 | Comments on posts | 1 session |
| 4 | Like/unlike posts | 1 session |
| 5 | Follows + your feed | 1 session |
| 6 | Profiles with Redis caching | 1 session |
| 7 | Real-time WebSocket chat | 1-2 sessions |
| 8 | Test coverage | 1 session |
| 9 | CI/CD + Docker + live deployment | 1 session |

**Total: ~9-10 coding sessions.**
