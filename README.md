# Social Media Backend API

A fully async social media backend built from scratch — no tutorials, no boilerplate, no hand-holding. Every architectural decision was reasoned through independently, with documentation and source material consulted only to understand the underlying concepts.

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

> **Note:** The project was initially started with SQLAlchemy before migrating to Tortoise ORM for full async compatibility.

---

## Project Scaffolding — Prototyper

This project was bootstrapped using **Prototyper**, a custom-built CLI tool developed to automate the tedious parts of spinning up a FastAPI project. It handles project structure generation, authentication scaffolding, and other boilerplate that would otherwise slow down project initialization.

---

## Features

### Authentication & User Management
- User registration and login
- JWT-based authentication with **access tokens** and **refresh tokens**
- **Cookie-based auth** using HTTP-only cookies for improved security
- **Token blacklisting** via Redis to invalidate tokens on logout
- Secure session handling

### Posts
- Full CRUD operations for posts
- Like and unlike posts
- Personalized feed for following activity

### Users & Social Graph
- Follow and unfollow users
- User recommendations
- Profile management

### Comments
- Create and manage comments on posts
- Like and unlike comments
- View comment threads

### Real-Time Chat
- One-on-one direct messaging
- Group chat support
- Real-time delivery via **WebSockets**

### Caching (Redis)
- Profile page caching to reduce repeated database hits
- Feed page caching for high-traffic read optimization

---

## Architecture Notes

- Fully **async** from the ground up — FastAPI + Tortoise ORM + asyncpg
- Redis is used for two distinct purposes: **token blacklisting** and **response caching**
- WebSocket connections are managed per-chat session to support real-time messaging
- The project intentionally avoids heavy abstractions — logic is kept close to the route handlers for transparency and ease of reasoning

---

## What I Learned / How It Was Built

This project was designed without following any course or tutorial. The approach was:

1. Think through the architecture independently
2. Identify concepts needed to implement each feature
3. Research those specific concepts through official documentation and targeted searches
4. Implement from understanding, not from copying

This meant slower progress in some areas, but a much deeper understanding of every layer of the stack.

---

## Known Limitations

- Redis caching is implemented on profile and feed endpoints; other routes may benefit from caching in future iterations
- Some edge cases in the real-time chat may surface under load — the core functionality is stable
- Background task processing (e.g. for notifications or async jobs) is not yet implemented

---

## Running the Project

> Setup instructions coming soon. The project uses PostgreSQL and Redis — both must be running locally or via Docker before starting the server.

```bash
# Install dependencies
pip install -r requirements.txt

# Run the development server
uvicorn app.main:app --reload
```

---

## Status

Core features are complete and functional. The project is actively being refined.
