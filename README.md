# Social Media Backend API

Async social media backend in FastAPI. Auth, posts, follows, comments, realtime chat, and Redis caching.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Framework | FastAPI |
| ORM | Tortoise ORM (async) |
| Database | PostgreSQL |
| Cache | Redis |
| Auth Tokens | JWT (access + refresh) |
| Real-time | WebSockets |
| Project Scaffolding | Prototyper (custom CLI tool) |

> **Note:** Started with SQLAlchemy, migrated to Tortoise ORM for full async support.

---

## Project Scaffolding — Prototyper

Bootstrapped with **Prototyper**, a CLI tool I built to generate FastAPI project structure and auth scaffolding.

---

## Features

### Authentication & User Management
- User registration and login
- JWT auth with **access tokens** and **refresh tokens**
- **Cookie-based auth** using HTTP-only cookies
- **Token blacklisting** via Redis on logout

### Posts
- Full CRUD for posts
- Like and unlike posts
- Feed based on following activity

### Users & Social Graph
- Follow and unfollow users
- User recommendations
- Profile management

### Comments
- Create and manage comments on posts
- Like and unlike comments
- Comment threads

### Real-Time Chat
- One-on-one direct messaging
- Group chat support
- Delivery via **WebSockets**

### Caching (Redis)
- Profile page caching
- Feed page caching

---

## Architecture Notes

- Fully **async**. FastAPI + Tortoise ORM + asyncpg
- Redis covers **token blacklisting** and **response caching**
- WebSocket connections are managed per chat session
- Logic stays close to route handlers, no heavy abstractions

---

## How It Was Built

I designed the architecture first, then researched each piece in the official docs as I implemented it. Slower than following a tutorial, but I can explain every layer.

---

## Known Limitations

- Redis caching covers profile and feed endpoints, other routes may follow
- Chat edge cases may surface under load, core flow is stable
- No background task processing yet (notifications, async jobs)

---

## Running the Project

> Requires PostgreSQL and Redis, locally or via Docker.

```bash
# Install dependencies
pip install -r requirements.txt

# Run the development server
uvicorn app.main:app --reload
```

---

## Status

Core features work. Actively refining.
