# AndemtaBot — Detailed Execution Plan & Implementation Roadmap

**Version:** 1.0  
**Date:** 2026-08-27 12:20 UTC+03:00  
**Status:** Ready for Development Kickoff  
**Estimated Timeline:** 12–16 weeks (MVP) / 24–32 weeks (Full Platform)  
**Target Stack:** Python (FastAPI) + PostgreSQL + Redis + python-telegram-bot + React Dashboard  
**Hosting:** VPS / Cloud (Hetzner / AWS / GCP)  
**CI/CD:** GitHub Actions  
**Monitoring:** Sentry + Grafana + Prometheus  
**Backup:** Daily automated snapshots  
**Security:** HTTPS, JWT, RBAC, rate limiting, input sanitization  
**Scalability:** Horizontal scaling ready via Docker Compose / Kubernetes  
**Compliance:** GDPR-ready data handling  

> *"Each of you should use whatever gift you have received to serve others, as faithful stewards of God's grace in its various forms."*  
> — 1 Peter 4:10

---

# Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Architecture & Tech Stack](#2-architecture--tech-stack)
3. [Database Schema Design](#3-database-schema-design)
4. [Telegram Bot Core](#4-telegram-bot-core)
5. [Workbook & Quiz Engine](#5-workbook--quiz-engine)
6. [Permission & RBAC System](#6-permission--rbac-system)
7. [Analytics & Ranking Engine](#7-analytics--ranking-engine)
8. [Dashboard & Visualization](#8-dashboard--visualization)
9. [Data Export Pipeline](#9-data-export-pipeline)
10. [User Experience & Flows](#10-user-experience--flows)
11. [Security & Compliance](#11-security--compliance)
12. [Infrastructure & DevOps](#12-infrastructure--devops)
13. [Testing Strategy](#13-testing-strategy)
14. [Development Phases & Milestones](#14-development-phases--milestones)
15. [Post-MVP Roadmap](#15-post-mvp-roadmap)
- [Appendices](#appendices)

---

# 1. Executive Summary

**AndemtaBot** is a Telegram-native collaborative Bible-study and quiz management platform. It enables individuals, study groups, churches, and organizations to create workbooks (containers of quizzes), share them with granular permissions, collect responses, and derive actionable analytics — all without leaving Telegram.

This document provides a **comprehensive, actionable execution plan** covering every layer from database schema to deployment pipeline. It is designed to guide a team of 2–3 developers through a 12–16 week MVP and a 24–32 week full platform release.

## Key Architectural Decisions

- **Backend:** Python 3.11+ with FastAPI (async, high-performance, auto-generated OpenAPI docs)
- **Bot Framework:** `python-telegram-bot` v20+ (async, mature, extensible)
- **Database:** PostgreSQL 14+ (relational integrity, JSONB flexibility, full-text search)
- **Cache & Queue:** Redis 7+ (sessions, leaderboards, Celery broker)
- **Dashboard:** React 18 + Vite + Recharts (lightweight, embeddable) served via FastAPI static files
- **Task Queue:** Celery (background jobs: exports, heavy analytics, notifications)
- **Deployment:** Docker Compose (MVP), Kubernetes (scale)
- **Monitoring:** Sentry (errors), Grafana + Prometheus (metrics), UptimeRobot (availability)

## Success Criteria (MVP)

1. Users can create workbooks and quizzes via Telegram
2. Quizzes support multiple question types (MCQ, T/F, fill-in-blank)
3. Permission system supports Viewer, Contributor, Editor, Admin roles
4. Real-time leaderboard and basic analytics
5. CSV/Parquet export
6. 99.5% uptime, <2s median response time
7. Support for Amharic and English

---

# 2. Architecture & Tech Stack

## 2.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              CLIENT LAYER                                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │  Telegram App │  │  Telegram App │  │  Telegram App │  │  Web Browser  │  │
│  │   (User)      │  │   (Admin)     │  │ (Study Group) │  │  (Dashboard)  │  │
│  │  Mobile/Web   │  │  Mobile/Web   │  │  Mobile/Web   │  │   Desktop     │  │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         TELEGRAM BOT API                                     │
│                    (Webhook / Long Polling)                                  │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         APPLICATION LAYER                                    │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │                         FastAPI Application                              │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │ │
│  │  │   Bot Router  │  │  API Router   │  │  Auth Router  │  │ Export Router │ │
│  │  │  (Telegram)   │  │  (REST JSON)  │  │  (JWT/OAuth2) │  │  (Async Jobs) │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘ │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │ │
│  │  │  Workbook   │  │    Quiz     │  │  Analytics  │  │  Dashboard  │ │
│  │  │   Service   │  │   Service   │  │   Service   │  │   Service   │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘ │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │ │
│  │  │  Permission │  │   Ranking   │  │  Notification │  │   Export    │ │
│  │  │   Service   │  │   Engine    │  │   Service   │  │   Engine    │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘ │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │ │
│  │  │   Bible     │  │   Search    │  │   Cache     │  │   Audit     │ │
│  │  │   Service   │  │   Service   │  │   Service   │  │   Logger    │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘ │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         TASK QUEUE LAYER                                     │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │                    Celery + Redis (Broker + Backend)                     │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │ │
│  │  │  Export Jobs  │  │ Analytics   │  │ Notification│  │  Cleanup    │    │ │
│  │  │  (CSV/PQ)   │  │  (Aggregations)│  │  (Telegram) │  │  (Old data) │    │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘    │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         DATA LAYER                                           │
│  ┌─────────────────────┐  ┌─────────────────────┐  ┌─────────────────────┐ │
│  │    PostgreSQL       │  │       Redis         │  │   File Storage      │ │
│  │  (Primary DB)       │  │   (Cache/Session)   │  │   (Exports/Assets)  │ │
│  │  - Users              │  │   - User sessions     │  │   - CSV files       │ │
│  │  - Workbooks          │  │   - Leaderboards      │  │   - Parquet files   │ │
│  │  - Quizzes            │  │   - Rate limits       │  │   - Dashboard images│ │
│  │  - Questions          │  │   - Quiz state        │  │   - User uploads    │ │
│  │  - Responses          │  │   - Hot data          │  │                     │ │
│  │  - Permissions        │  │                     │  │                     │ │
│  │  - Audit logs         │  │                     │  │                     │ │
│  └─────────────────────┘  └─────────────────────┘  └─────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 2.2 Technology Stack Detail

| Layer | Technology | Version | Rationale |
|-------|------------|---------|-----------|
| **Language** | Python | 3.11+ | Native async, type hints, mature ecosystem |
| **Web Framework** | FastAPI | 0.110+ | Async, auto-docs, Pydantic validation, performance |
| **Bot SDK** | python-telegram-bot | 20.8+ | Official, async, extensible handlers, type-safe |
| **ORM** | SQLAlchemy | 2.0+ | Async support, PostgreSQL-optimized, migration-ready |
| **Migrations** | Alembic | 1.13+ | SQLAlchemy-native, version-controlled schema |
| **Database** | PostgreSQL | 14+ | ACID, JSONB, full-text search, CTEs, window functions |
| **Cache** | Redis | 7.0+ | Pub/sub, sorted sets (leaderboards), TTL, sessions |
| **Task Queue** | Celery | 5.3+ | Distributed, retry logic, monitoring (Flower) |
| **Message Broker** | Redis | 7.0+ | Already in stack, zero additional infra |
| **Dashboard FE** | React | 18.2+ | Component-based, Vite build, Recharts viz |
| **Dashboard BE** | FastAPI static | — | Serve built React app, API proxy |
| **Auth** | JWT (PyJWT) | 2.8+ | Stateless, Telegram WebApp compatible |
| **Validation** | Pydantic | 2.5+ | FastAPI native, strict typing, JSON schema |
| **Testing** | pytest | 7.4+ | Async support, fixtures, coverage |
| **Linting** | ruff | 0.1+ | Fast, unified linter/formatter |
| **Type Checking** | mypy | 1.7+ | Static analysis, catch runtime errors early |
| **CI/CD** | GitHub Actions | — | Free, integrated, matrix builds |
| **Container** | Docker | 24+ | Consistent environments, easy deploy |
| **Orchestration** | Docker Compose | 2.20+ | MVP simplicity, single-machine deploy |
| **Reverse Proxy** | Traefik | 2.10+ | Auto-HTTPS, load balancing, middleware |
| **Monitoring** | Sentry | — | Error tracking, performance profiling |
| **Metrics** | Prometheus + Grafana | — | Time-series metrics, customizable dashboards |
| **Logging** | structlog | 23.2+ | Structured JSON logs, correlation IDs |
| **Export** | pandas + pyarrow | 2.1+ / 14+ | DataFrame operations, Parquet/CSV export |
| **Bible Data** | SQLite (embedded) | 3.40+ | Read-only scripture DB, zero network dependency |
| **i18n** | Babel | 2.13+ | gettext, ICU message formatting |
| **Docs** | MkDocs | 1.5+ | Markdown-based, Material theme, search |

## 2.3 Project Structure

```
andemta-bot/
├── .github/                  # CI/CD workflows
│   └── workflows/
│       ├── ci.yml              # Lint, type-check, test
│       ├── deploy-staging.yml  # Auto-deploy to staging
│       └── deploy-prod.yml     # Manual deploy to prod
├── alembic/                  # Database migrations
│   ├── versions/
│   └── env.py
├── app/                      # Main application
│   ├── __init__.py
│   ├── main.py               # FastAPI app factory
│   ├── config.py             # Pydantic settings (env vars)
│   ├── dependencies.py       # FastAPI dependencies (DB, cache, auth)
│   ├── bot/                  # Telegram bot layer
│   │   ├── __init__.py
│   │   ├── application.py    # Bot application setup
│   │   ├── handlers/         # Command & callback handlers
│   │   │   ├── __init__.py
│   │   │   ├── start.py      # /start, /help
│   │   │   ├── workbooks.py  # Workbook CRUD via bot
│   │   │   ├── quizzes.py    # Quiz taking flow
│   │   │   ├── admin.py      # Admin commands
│   │   │   └── callbacks.py  # Inline button callbacks
│   │   ├── keyboards.py      # Telegram inline keyboards
│   │   ├── messages.py       # Localized message templates
│   │   ├── middleware.py     # Logging, rate limiting, i18n
│   │   └── states.py         # Conversation states (FSM)
│   ├── api/                  # REST API (for dashboard, webhooks)
│   │   ├── __init__.py
│   │   ├── v1/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py       # JWT login, Telegram WebApp auth
│   │   │   ├── workbooks.py
│   │   │   ├── quizzes.py
│   │   │   ├── questions.py
│   │   │   ├── responses.py
│   │   │   ├── analytics.py
│   │   │   ├── exports.py
│   │   │   ├── users.py
│   │   │   └── permissions.py
│   │   └── deps.py           # API dependencies
│   ├── core/                 # Business logic
│   │   ├── __init__.py
│   │   ├── workbook_service.py
│   │   ├── quiz_service.py
│   │   ├── permission_service.py
│   │   ├── analytics_service.py
│   │   ├── ranking_engine.py
│   │   ├── export_engine.py
│   │   ├── notification_service.py
│   │   └── bible_service.py
│   ├── models/               # SQLAlchemy ORM models
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── workbook.py
│   │   ├── quiz.py
│   │   ├── question.py
│   │   ├── response.py
│   │   ├── permission.py
│   │   ├── audit_log.py
│   │   └── enums.py
│   ├── schemas/              # Pydantic request/response models
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── workbook.py
│   │   ├── quiz.py
│   │   ├── question.py
│   │   ├── response.py
│   │   ├── analytics.py
│   │   └── export.py
│   ├── db/                   # Database utilities
│   │   ├── __init__.py
│   │   ├── session.py        # Async session factory
│   │   └── base.py           # Base model, metadata
│   ├── cache/                # Redis utilities
│   │   ├── __init__.py
│   │   ├── redis_client.py
│   │   └── keys.py           # Key naming conventions
│   ├── tasks/                # Celery tasks
│   │   ├── __init__.py
│   │   ├── export_tasks.py
│   │   ├── analytics_tasks.py
│   │   └── notification_tasks.py
│   ├── utils/                # Shared utilities
│   │   ├── __init__.py
│   │   ├── validators.py
│   │   ├── formatters.py
│   │   ├── pagination.py
│   │   └── exceptions.py
│   └── static/               # Dashboard build output
│       └── dashboard/        # React build files
├── dashboard/                # React frontend (separate build)
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   ├── services/
│   │   ├── types/
│   │   ├── utils/
│   │   └── App.tsx
│   ├── package.json
│   └── vite.config.ts
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── e2e/
│   └── conftest.py
├── scripts/                  # Utility scripts
│   ├── init_db.py
│   ├── seed_bible.py
│   └── backup.sh
├── docs/                     # MkDocs documentation
├── docker/                   # Docker configs
│   ├── Dockerfile.app
│   ├── Dockerfile.worker
│   └── Dockerfile.dashboard
├── docker-compose.yml
├── docker-compose.prod.yml
├── pyproject.toml
├── poetry.lock
├── .env.example
├── .env.staging
├── .env.production
└── README.md
```

---

# 3. Database Schema Design

## 3.1 Entity Relationship Overview

```
┌─────────────┐       ┌─────────────┐       ┌─────────────┐
│    users    │◄──────┤  workbooks  │◄──────┤   quizzes   │
└──────┬──────┘       └──────┬──────┘       └──────┬──────┘
       │                     │                     │
       │              ┌──────┴──────┐              │
       │              │permissions  │              │
       │              └─────────────┘              │
       │                                         │
       │              ┌─────────────┐              │
       └─────────────►│  responses  │◄─────────────┘
                      └─────────────┘
                             │
                      ┌──────┴──────┐
                      │  questions  │
                      └─────────────┘
```

## 3.2 Table Specifications

### 3.2.1 `users`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | BIGINT | PK, auto-increment | Internal ID |
| `telegram_id` | BIGINT | UNIQUE, NOT NULL | Telegram user ID |
| `username` | VARCHAR(32) | — | Telegram username |
| `first_name` | VARCHAR(64) | NOT NULL | Telegram first name |
| `last_name` | VARCHAR(64) | — | Telegram last name |
| `language_code` | VARCHAR(10) | DEFAULT 'en' | Preferred language |
| `is_bot` | BOOLEAN | DEFAULT FALSE | Is this a bot account |
| `is_admin` | BOOLEAN | DEFAULT FALSE | System-wide admin |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | Account creation |
| `updated_at` | TIMESTAMPTZ | DEFAULT now() | Last update |
| `last_active_at` | TIMESTAMPTZ | — | Last interaction |

**Indexes:** `telegram_id` (UNIQUE), `is_admin`, `last_active_at`  
**Triggers:** `updated_at` auto-update

### 3.2.2 `workbooks`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | BIGINT | PK, auto-increment | Internal ID |
| `title` | VARCHAR(255) | NOT NULL | Workbook name |
| `description` | TEXT | — | Description |
| `creator_id` | BIGINT | FK -> users.id, NOT NULL | Owner |
| `is_public` | BOOLEAN | DEFAULT FALSE | Public visibility |
| `share_code` | VARCHAR(16) | UNIQUE | Invite code |
| `status` | ENUM | DEFAULT 'active' | active, archived, deleted |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | Creation time |
| `updated_at` | TIMESTAMPTZ | DEFAULT now() | Last update |

**Indexes:** `creator_id`, `share_code` (UNIQUE), `status`, `is_public`  
**Triggers:** `updated_at` auto-update, `share_code` auto-generate on insert

### 3.2.3 `quizzes`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | BIGINT | PK, auto-increment | Internal ID |
| `workbook_id` | BIGINT | FK -> workbooks.id, NOT NULL | Parent workbook |
| `title` | VARCHAR(255) | NOT NULL | Quiz name |
| `description` | TEXT | — | Quiz description |
| `quiz_type` | ENUM | DEFAULT 'standard' | standard, timed, practice |
| `time_limit_seconds` | INT | — | Per-question or total (configurable) |
| `shuffle_questions` | BOOLEAN | DEFAULT FALSE | Randomize question order |
| `shuffle_options` | BOOLEAN | DEFAULT FALSE | Randomize option order |
| `show_correct_after` | BOOLEAN | DEFAULT TRUE | Show correct answer after attempt |
| `max_attempts` | INT | DEFAULT 1 | Max attempts per user |
| `passing_score` | DECIMAL(5,2) | DEFAULT 70.00 | Percentage to pass |
| `status` | ENUM | DEFAULT 'draft' | draft, published, archived |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | Creation time |
| `updated_at` | TIMESTAMPTZ | DEFAULT now() | Last update |

**Indexes:** `workbook_id`, `status`, `quiz_type`

### 3.2.4 `questions`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | BIGINT | PK, auto-increment | Internal ID |
| `quiz_id` | BIGINT | FK -> quizzes.id, NOT NULL | Parent quiz |
| `question_text` | TEXT | NOT NULL | Question content |
| `question_type` | ENUM | NOT NULL | mcq_single, mcq_multiple, true_false, fill_blank, matching, ordering |
| `options` | JSONB | — | Array of options for MCQ/matching |
| `correct_answer` | JSONB | NOT NULL | Correct answer(s) |
| `explanation` | TEXT | — | Explanation shown after answer |
| `points` | DECIMAL(5,2) | DEFAULT 1.00 | Points for correct answer |
| `order_index` | INT | NOT NULL | Display order |
| `media_url` | VARCHAR(500) | — | Optional image/audio/video |
| `reference_verse` | VARCHAR(100) | — | Bible verse reference |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | Creation time |

**Indexes:** `quiz_id`, `question_type`, `order_index`  
**Check:** `options` must be valid JSON array when `question_type` requires it

### 3.2.5 `quiz_attempts`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | BIGINT | PK, auto-increment | Internal ID |
| `quiz_id` | BIGINT | FK -> quizzes.id, NOT NULL | Quiz taken |
| `user_id` | BIGINT | FK -> users.id, NOT NULL | User who took it |
| `started_at` | TIMESTAMPTZ | NOT NULL | Start time |
| `completed_at` | TIMESTAMPTZ | — | End time (NULL = in-progress) |
| `score` | DECIMAL(5,2) | — | Final score (percentage) |
| `total_points` | DECIMAL(8,2) | — | Points earned |
| `max_points` | DECIMAL(8,2) | — | Total possible points |
| `status` | ENUM | DEFAULT 'in_progress' | in_progress, completed, abandoned, timed_out |
| `attempt_number` | INT | NOT NULL | Which attempt (1, 2, 3...) |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | Record creation |

**Indexes:** `quiz_id`, `user_id`, `status`, `attempt_number`  
**Unique:** `(quiz_id, user_id, attempt_number)`

### 3.2.6 `responses`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | BIGINT | PK, auto-increment | Internal ID |
| `attempt_id` | BIGINT | FK -> quiz_attempts.id, NOT NULL | Parent attempt |
| `question_id` | BIGINT | FK -> questions.id, NOT NULL | Question answered |
| `answer_given` | JSONB | NOT NULL | User's answer |
| `is_correct` | BOOLEAN | — | Grading result |
| `points_earned` | DECIMAL(8,2) | DEFAULT 0.00 | Points for this response |
| `time_taken_seconds` | INT | — | Time spent on question |
| `answered_at` | TIMESTAMPTZ | DEFAULT now() | When answered |

**Indexes:** `attempt_id`, `question_id`  
**Unique:** `(attempt_id, question_id)`

### 3.2.7 `permissions`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | BIGINT | PK, auto-increment | Internal ID |
| `workbook_id` | BIGINT | FK -> workbooks.id, NOT NULL | Target workbook |
| `user_id` | BIGINT | FK -> users.id, NOT NULL | Granted user |
| `role` | ENUM | NOT NULL | viewer, contributor, editor, admin |
| `granted_by` | BIGINT | FK -> users.id, NOT NULL | Who granted |
| `granted_at` | TIMESTAMPTZ | DEFAULT now() | When granted |
| `expires_at` | TIMESTAMPTZ | — | Optional expiration |

**Indexes:** `workbook_id`, `user_id`  
**Unique:** `(workbook_id, user_id)`  
**Check:** `granted_by` must have admin role on workbook

### 3.2.8 `ranking_configs`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | BIGINT | PK, auto-increment | Internal ID |
| `workbook_id` | BIGINT | FK -> workbooks.id, NOT NULL | Target workbook |
| `name` | VARCHAR(100) | NOT NULL | Config name |
| `accuracy_weight` | DECIMAL(3,2) | DEFAULT 0.50 | Accuracy component |
| `consistency_weight` | DECIMAL(3,2) | DEFAULT 0.30 | Consistency component |
| `speed_weight` | DECIMAL(3,2) | DEFAULT 0.20 | Speed component |
| `participation_weight` | DECIMAL(3,2) | DEFAULT 0.00 | Participation component |
| `is_default` | BOOLEAN | DEFAULT FALSE | Default for workbook |
| `created_by` | BIGINT | FK -> users.id, NOT NULL | Creator |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | Creation time |

**Indexes:** `workbook_id`, `is_default`  
**Check:** `accuracy_weight + consistency_weight + speed_weight + participation_weight = 1.00`

### 3.2.9 `audit_logs`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | BIGINT | PK, auto-increment | Internal ID |
| `user_id` | BIGINT | FK -> users.id | Actor (NULL = system) |
| `action` | VARCHAR(50) | NOT NULL | Action type |
| `entity_type` | VARCHAR(50) | NOT NULL | workbook, quiz, question, permission, etc. |
| `entity_id` | BIGINT | — | Target entity ID |
| `old_value` | JSONB | — | Before state |
| `new_value` | JSONB | — | After state |
| `ip_address` | INET | — | Request IP |
| `user_agent` | TEXT | — | Request UA |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | When logged |

**Indexes:** `user_id`, `action`, `entity_type`, `created_at`  
**Partitioning:** Range partition by `created_at` (monthly)

### 3.2.10 `bible_verses` (Read-Only Reference)

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | BIGINT | PK | Internal ID |
| `book` | VARCHAR(50) | NOT NULL | Book name (e.g., Genesis) |
| `book_abbr` | VARCHAR(10) | NOT NULL | Abbreviation (e.g., Gen) |
| `chapter` | INT | NOT NULL | Chapter number |
| `verse` | INT | NOT NULL | Verse number |
| `text` | TEXT | NOT NULL | Verse text |
| `translation` | VARCHAR(20) | DEFAULT 'AMH' | Translation code |

**Indexes:** `(book, chapter, verse)`, `translation`, `book_abbr`  
**Full-text search:** GIN index on `text` (Amharic/English)

## 3.3 Database Design Decisions

1. **JSONB for flexible answers:** `questions.options`, `questions.correct_answer`, and `responses.answer_given` use JSONB to support multiple question types without schema migration.
2. **Composite unique constraints:** Prevent duplicate attempts and duplicate responses.
3. **Soft deletes:** `status` enums instead of hard deletes for data integrity and audit trails.
4. **Partitioned audit logs:** Monthly partitions prevent table bloat.
5. **Decimal for scores:** `DECIMAL(5,2)` ensures precise percentage calculations.
6. **Separate `quiz_attempts` table:** Distinguishes attempt metadata from individual responses, enabling retry logic and analytics.

---

# 4. Telegram Bot Core

## 4.1 Bot Configuration

### 4.1.1 Environment Variables

```bash
# Bot
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrSTUvwxyz
TELEGRAM_WEBHOOK_URL=https://api.andemta.bot/webhook
TELEGRAM_WEBHOOK_SECRET=super_secret_webhook_token
TELEGRAM_ADMIN_USER_IDS=123456789,987654321
TELEGRAM_BOT_USERNAME=AndemtaBot

# Database
DATABASE_URL=postgresql+asyncpg://user:pass@db:5432/andemta
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=10

# Redis
REDIS_URL=redis://redis:6379/0
REDIS_POOL_SIZE=50

# Security
JWT_SECRET_KEY=your-256-bit-secret-key-here-min-32-chars-long
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
JWT_REFRESH_TOKEN_EXPIRE_DAYS=30

# Application
APP_ENV=production
APP_DEBUG=false
APP_LOG_LEVEL=INFO
APP_HOST=0.0.0.0
APP_PORT=8000
APP_WORKERS=4

# Features
ENABLE_DASHBOARD=true
ENABLE_EXPORTS=true
MAX_WORKBOOKS_PER_USER=50
MAX_QUIZZES_PER_WORKBOOK=100
MAX_QUESTIONS_PER_QUIZ=200
RATE_LIMIT_PER_MINUTE=30
```

## 4.2 Bot Command Registry

| Command | Description | Access | Handler |
|---------|-------------|--------|---------|
| `/start` | Welcome message, language selection | All | `start_handler` |
| `/help` | Show available commands | All | `help_handler` |
| `/language` | Change language (Amharic/English) | All | `language_handler` |
| `/workbooks` | List my workbooks | All | `list_workbooks` |
| `/workbook_new` | Create new workbook | All | `create_workbook` |
| `/workbook_share` | Share workbook (generate link/code) | Owner/Admin | `share_workbook` |
| `/workbook_edit` | Edit workbook title/description | Owner/Admin | `edit_workbook` |
| `/workbook_delete` | Archive workbook | Owner/Admin | `delete_workbook` |
| `/workbook_analytics` | View workbook stats | Owner/Admin/Editor | `workbook_analytics` |
| `/quizzes` | List quizzes in current workbook | All (with view) | `list_quizzes` |
| `/quiz_new` | Add quiz to workbook | Editor/Admin | `create_quiz` |
| `/quiz_edit` | Edit quiz settings | Editor/Admin | `edit_quiz` |
| `/quiz_delete` | Archive quiz | Editor/Admin | `delete_quiz` |
| `/quiz_take` | Start taking a quiz | All (with view) | `take_quiz` |
| `/quiz_results` | View my results for a quiz | All | `quiz_results` |
| `/quiz_leaderboard` | View quiz leaderboard | All (with view) | `quiz_leaderboard` |
| `/questions` | List questions in quiz | Editor/Admin | `list_questions` |
| `/question_add` | Add question to quiz | Editor/Admin | `add_question` |
| `/question_edit` | Edit question | Editor/Admin | `edit_question` |
| `/question_delete` | Remove question | Editor/Admin | `delete_question` |
| `/permissions` | Manage workbook permissions | Owner/Admin | `manage_permissions` |
| `/ranking_config` | Configure ranking formula | Owner/Admin | `ranking_config` |
| `/export` | Export workbook/quiz data | Owner/Admin/Editor | `export_data` |
| `/dashboard` | Get dashboard link | Owner/Admin/Editor | `get_dashboard` |
| `/my_stats` | View my personal statistics | All | `my_stats` |
| `/settings` | Bot settings | All | `settings` |
| `/feedback` | Send feedback to developers | All | `feedback` |
| `/support` | Get support information | All | `support` |
| `/admin_stats` | System-wide statistics | System Admin | `admin_stats` |
| `/admin_broadcast` | Broadcast message to all users | System Admin | `admin_broadcast` |
| `/admin_users` | List all users | System Admin | `admin_users` |
| `/cancel` | Cancel current operation | All | `cancel_handler` |

## 4.3 Conversation Flows (Finite State Machines)

### 4.3.1 Creating a Workbook

```
[User] /workbook_new
   |
[Bot] "Please enter the title for your new workbook:"
   |
[User] "Book of Romans Study"
   |
[Bot] "Great! Now enter a description (or /skip):"
   |
[User] "A comprehensive study of the Book of Romans"
   |
[Bot] "Workbook created! 📖
        Title: Book of Romans Study
        ID: wb_12345
        Share code: ROMANS2026
        Use /workbooks to see all your workbooks."
```

**States:** `AWAITING_WORKBOOK_TITLE` -> `AWAITING_WORKBOOK_DESCRIPTION` -> `COMPLETE`

### 4.3.2 Taking a Quiz

```
[User] /quiz_take
   |
[Bot] "Select a quiz:" [Inline keyboard: Quiz 1, Quiz 2, Quiz 3]
   |
[User] Clicks "Quiz 1 — Genesis"
   |
[Bot] "📋 Quiz: Genesis
        ⏱ Time limit: 10 minutes
        ❓ Questions: 20
        📝 Attempts allowed: 1
        Ready to start?" [Start] [Cancel]
   |
[User] Clicks [Start]
   |
[Bot] "Question 1/20
        What is the first book of the Bible?
        A) Genesis
        B) Exodus
        C) Leviticus
        D) Numbers"
   |
[User] Replies "A" (or clicks inline button)
   |
[Bot] "✅ Correct! (+1 point)
        Explanation: Genesis means 'origin' or 'beginning'.
        Next question in 2 seconds..."
   |
... (continues through all questions) ...
   |
[Bot] "🎉 Quiz Complete!
        Score: 18/20 (90%)
        Time: 8m 32s
        Rank: #3 this week
        /quiz_results for details
        /quiz_leaderboard to see standings"
```

**States:** `SELECTING_QUIZ` -> `CONFIRM_START` -> `IN_PROGRESS` -> `QUESTION_N` -> `COMPLETE`

### 4.3.3 Adding a Question (MCQ)

```
[User] /question_add
   |
[Bot] "Select quiz:" [Inline keyboard]
   |
[User] Selects quiz
   |
[Bot] "Select question type:"
        [Multiple Choice] [True/False] [Fill Blank] [Matching]
   |
[User] Clicks [Multiple Choice]
   |
[Bot] "Enter the question text:"
   |
[User] "Who was the first king of Israel?"
   |
[Bot] "Enter option A:"
   |
[User] "Saul"
   |
[Bot] "Enter option B:"
   |
[User] "David"
   |
[Bot] "Enter option C:"
   |
[User] "Samuel"
   |
[Bot] "Enter option D:"
   |
[User] "Solomon"
   |
[Bot] "Which option is correct?" [A] [B] [C] [D]
   |
[User] Clicks [A]
   |
[Bot] "Enter explanation (or /skip):"
   |
[User] "Saul was anointed by Samuel as the first king."
   |
[Bot] "Enter Bible reference (e.g., 1 Samuel 10:1) or /skip:"
   |
[User] "1 Samuel 10:1"
   |
[Bot] "✅ Question added!
        Q: Who was the first king of Israel?
        Correct: A) Saul
        Points: 1.00
        Reference: 1 Samuel 10:1"
```

**States:** `SELECTING_QUIZ` -> `SELECTING_TYPE` -> `AWAITING_QUESTION_TEXT` -> `AWAITING_OPTIONS` -> `AWAITING_CORRECT_ANSWER` -> `AWAITING_EXPLANATION` -> `AWAITING_REFERENCE` -> `COMPLETE`

## 4.4 Inline Keyboards & UI Patterns

### 4.4.1 Workbook List

```
📖 My Workbooks (Page 1/3)
[Book of Romans Study] [Edit] [Share]
[Genesis Overview] [Edit] [Share]
[Psalms Deep Dive] [Edit] [Share]
[⬅ Prev] [➡ Next] [+ New]
```

### 4.4.2 Quiz Taking (Inline)

```
Question 5/20
What is the first book of the Bible?
[A) Genesis]
[B) Exodus]
[C) Leviticus]
[D) Numbers]
[⏹ Quit] [⏸ Pause]
```

### 4.4.3 Permission Management

```
👥 Permissions: Book of Romans Study
@alice — Editor [Change] [Remove]
@bob — Viewer [Change] [Remove]
@charlie — Admin [Change] [Remove]
[+ Add User] [⬅ Back]
```

## 4.5 Webhook vs. Polling

| Mode | Use Case | Configuration |
|------|----------|---------------|
| **Webhook** (Production) | High traffic, real-time | Set via Telegram API, HTTPS endpoint, secret token |
| **Polling** (Development) | Local dev, low traffic | `python-telegram-bot` Updater with polling |
| **Fallback** | Webhook failure | Auto-switch to polling with exponential backoff |

**Implementation:**

```python
# app/bot/application.py
from telegram.ext import Application, CommandHandler, CallbackQueryHandler
from app.config import settings

def create_bot_application() -> Application:
    application = (
        Application.builder()
        .token(settings.TELEGRAM_BOT_TOKEN)
        .build()
    )
    # Register handlers
    application.add_handler(CommandHandler('start', start_handler))
    application.add_handler(CommandHandler('help', help_handler))
    application.add_handler(CallbackQueryHandler(handle_callback))
    # ... more handlers
    return application

async def setup_webhook(application: Application):
    await application.bot.set_webhook(
        url=settings.TELEGRAM_WEBHOOK_URL,
        secret_token=settings.TELEGRAM_WEBHOOK_SECRET
    )

async def process_update(update: dict, application: Application):
    telegram_update = Update.de_json(update, application.bot)
    await application.process_update(telegram_update)
```

---

# 5. Workbook & Quiz Engine

## 5.1 Workbook Service

### 5.1.1 Core Operations

```python
# app/core/workbook_service.py
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.workbook import Workbook
from app.schemas.workbook import WorkbookCreate, WorkbookUpdate

class WorkbookService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_workbook(
        self,
        creator_id: int,
        data: WorkbookCreate
    ) -> Workbook:
        # Generate unique share code
        share_code = await self._generate_share_code()
        workbook = Workbook(
            title=data.title,
            description=data.description,
            creator_id=creator_id,
            share_code=share_code,
            is_public=data.is_public or False
        )
        self.db.add(workbook)
        await self.db.commit()
        await self.db.refresh(workbook)
        # Auto-grant creator admin permission
        await self._grant_creator_admin(workbook.id, creator_id)
        # Audit log
        await self._log_action("workbook_created", workbook.id, creator_id)
        return workbook

    async def get_workbooks_for_user(
        self,
        user_id: int,
        include_shared: bool = True
    ) -> List[Workbook]:
        # Owned workbooks + shared workbooks (via permissions)
        query = select(Workbook).where(
            or_(
                Workbook.creator_id == user_id,
                and_(
                    include_shared,
                    Workbook.permissions.any(user_id=user_id)
                )
            ),
            Workbook.status == "active"
        ).order_by(Workbook.updated_at.desc())
        result = await self.db.execute(query)
        return result.scalars().all()

    async def share_workbook(
        self,
        workbook_id: int,
        shared_by: int,
        target_username: Optional[str] = None,
        role: str = "viewer"
    ) -> str:
        # Validate shared_by has admin rights
        await self._require_permission(workbook_id, shared_by, "admin")
        if target_username:
            # Direct share to user
            target_user = await self._get_user_by_username(target_username)
            await self._grant_permission(workbook_id, target_user.id, role, shared_by)
            return f"Workbook shared with @{target_username} as {role}"
        else:
            # Generate/return share code
            workbook = await self._get_workbook(workbook_id)
            return f"Share code: `{workbook.share_code}`"

    async def join_workbook_by_code(
        self,
        share_code: str,
        user_id: int
    ) -> Workbook:
        workbook = await self._get_workbook_by_code(share_code)
        if workbook.is_public or share_code:
            await self._grant_permission(
                workbook.id, user_id, "viewer",
                granted_by=workbook.creator_id
            )
            return workbook
        raise PermissionError("Invalid or expired share code")
```

## 5.2 Quiz Service

### 5.2.1 Quiz Lifecycle

```
DRAFT -> PUBLISHED -> ARCHIVED
  ^       |           |
  |       v           v
  +-------+-----------+
       (can revert)
```

### 5.2.2 Taking a Quiz — Core Logic

```python
# app/core/quiz_service.py
class QuizService:
    async def start_quiz_attempt(
        self,
        quiz_id: int,
        user_id: int
    ) -> QuizAttempt:
        # Check permissions
        quiz = await self._get_quiz(quiz_id)
        await self._require_workbook_permission(quiz.workbook_id, user_id, "viewer")
        # Check max attempts
        attempt_count = await self._count_attempts(quiz_id, user_id)
        if attempt_count >= quiz.max_attempts:
            raise AttemptLimitExceeded(f"Max {quiz.max_attempts} attempts reached")
        # Check for in-progress attempt
        existing = await self._get_in_progress_attempt(quiz_id, user_id)
        if existing:
            return existing  # Resume
        # Create new attempt
        attempt = QuizAttempt(
            quiz_id=quiz_id,
            user_id=user_id,
            started_at=datetime.utcnow(),
            attempt_number=attempt_count + 1,
            status="in_progress"
        )
        self.db.add(attempt)
        await self.db.commit()
        # Cache attempt state in Redis
        await self._cache_attempt_state(attempt.id, {
            "current_question": 0,
            "answers": {},
            "start_time": attempt.started_at.isoformat()
        })
        return attempt

    async def submit_answer(
        self,
        attempt_id: int,
        question_id: int,
        answer: dict,
        user_id: int
    ) -> ResponseResult:
        # Validate attempt ownership
        attempt = await self._get_attempt(attempt_id)
        if attempt.user_id != user_id:
            raise PermissionError("Not your attempt")
        if attempt.status != "in_progress":
            raise QuizAlreadyCompleted("Attempt already finished")
        # Get question
        question = await self._get_question(question_id)
        if question.quiz_id != attempt.quiz_id:
            raise ValueError("Question does not belong to this quiz")
        # Grade answer
        is_correct, points = self._grade_answer(question, answer)
        # Record response
        response = Response(
            attempt_id=attempt_id,
            question_id=question_id,
            answer_given=answer,
            is_correct=is_correct,
            points_earned=points,
            time_taken_seconds=await self._calculate_time_taken(attempt_id)
        )
        self.db.add(response)
        # Update cached state
        await self._update_attempt_state(attempt_id, question_id, answer)
        # Check if quiz complete
        total_questions = await self._count_questions(attempt.quiz_id)
        answered = await self._count_responses(attempt_id)
        if answered >= total_questions:
            await self._complete_attempt(attempt)
        await self.db.commit()
        return ResponseResult(
            is_correct=is_correct,
            points_earned=points,
            correct_answer=question.correct_answer if quiz.show_correct_after else None,
            explanation=question.explanation if quiz.show_correct_after else None
        )

    def _grade_answer(self, question: Question, answer: dict) -> tuple[bool, Decimal]:
        match question.question_type:
            case "mcq_single":
                is_correct = answer.get("choice") == question.correct_answer.get("choice")
            case "mcq_multiple":
                user_choices = set(answer.get("choices", []))
                correct_choices = set(question.correct_answer.get("choices", []))
                is_correct = user_choices == correct_choices
            case "true_false":
                is_correct = answer.get("answer") == question.correct_answer.get("answer")
            case "fill_blank":
                user_answer = answer.get("text", "").strip().lower()
                correct = question.correct_answer.get("text", "").strip().lower()
                # Allow fuzzy matching (configurable)
                is_correct = user_answer == correct or self._fuzzy_match(user_answer, correct)
            case "matching":
                user_pairs = answer.get("pairs", {})
                correct_pairs = question.correct_answer.get("pairs", {})
                is_correct = user_pairs == correct_pairs
            case "ordering":
                user_order = answer.get("order", [])
                correct_order = question.correct_answer.get("order", [])
                is_correct = user_order == correct_order
            case _:
                raise ValueError(f"Unknown question type: {question.question_type}")
        points = question.points if is_correct else Decimal("0.00")
        return is_correct, points
```

## 5.3 Question Types Specification

| Type | `question_type` | `options` JSON Schema | `correct_answer` JSON Schema | UI in Telegram |
|------|-----------------|----------------------|---------------------------|----------------|
| **MCQ Single** | `mcq_single` | `[{id: "A", text: "..."}, ...]` | `{choice: "A"}` | Inline buttons A-D |
| **MCQ Multiple** | `mcq_multiple` | `[{id: "A", text: "..."}, ...]` | `{choices: ["A", "C"]}` | Toggle buttons + Submit |
| **True/False** | `true_false` | `[]` | `{answer: true}` | [True] [False] buttons |
| **Fill Blank** | `fill_blank` | `[]` | `{text: "expected answer"}` | Free text reply |
| **Matching** | `matching` | `{left: [...], right: [...]}` | `{pairs: {L1: "R2", L2: "R1"}}` | Paired inline buttons |
| **Ordering** | `ordering` | `[{id: "1", text: "..."}, ...]` | `{order: ["3", "1", "2"]}` | Reorderable list (web fallback) |

## 5.4 Redis Caching Strategy

| Key Pattern | TTL | Purpose |
|------------|-----|---------|
| `attempt:{attempt_id}:state` | 24h | Active quiz attempt state |
| `leaderboard:{workbook_id}:default` | 5m | Cached leaderboard |
| `leaderboard:{quiz_id}:default` | 5m | Quiz-specific leaderboard |
| `user:{user_id}:session` | 30m | Active conversation state |
| `workbook:{workbook_id}:permissions` | 10m | Permission cache |
| `rate_limit:{user_id}` | 1m | Rate limiting counter |
| `export:{export_id}:status` | 24h | Export job status |
| `hot_data:workbooks:{user_id}` | 10m | Frequently accessed workbook list |

---

# 6. Permission & RBAC System

## 6.1 Role Hierarchy

```
System Admin (is_admin=true in users table)
    |
    +-- Can manage ALL workbooks
    +-- Can broadcast messages
    +-- Can view system analytics
    +-- Can manage users

Workbook Owner (creator_id in workbooks table)
    |
    +-- Full CRUD on workbook
    +-- Can manage permissions
    +-- Can delete workbook
    +-- Can configure rankings

Workbook Admin (role="admin" in permissions table)
    |
    +-- Can edit workbook
    +-- Can manage quizzes
    +-- Can manage permissions (except owner)
    +-- Can view analytics

Editor (role="editor" in permissions table)
    |
    +-- Can create/edit quizzes
    +-- Can add/edit questions
    +-- Can view analytics
    +-- Cannot manage permissions

Contributor (role="contributor" in permissions table)
    |
    +-- Can add questions (with approval)
    +-- Can suggest quiz edits
    +-- Can view workbook

Viewer (role="viewer" in permissions table)
    |
    +-- Can view workbook
    +-- Can take quizzes
    +-- Can view own results
    +-- Can view leaderboards
```

## 6.2 Permission Enforcement

```python
# app/core/permission_service.py
from enum import Enum
from functools import wraps

class PermissionLevel(Enum):
    VIEWER = 1
    CONTRIBUTOR = 2
    EDITOR = 3
    ADMIN = 4
    OWNER = 5
    SYSTEM_ADMIN = 6

PERMISSION_MATRIX = {
    "view_workbook": {PermissionLevel.VIEWER},
    "take_quiz": {PermissionLevel.VIEWER},
    "view_results": {PermissionLevel.VIEWER},
    "add_question": {PermissionLevel.CONTRIBUTOR, PermissionLevel.EDITOR, PermissionLevel.ADMIN, PermissionLevel.OWNER},
    "edit_quiz": {PermissionLevel.EDITOR, PermissionLevel.ADMIN, PermissionLevel.OWNER},
    "delete_quiz": {PermissionLevel.ADMIN, PermissionLevel.OWNER},
    "manage_permissions": {PermissionLevel.ADMIN, PermissionLevel.OWNER},
    "view_analytics": {PermissionLevel.EDITOR, PermissionLevel.ADMIN, PermissionLevel.OWNER},
    "export_data": {PermissionLevel.EDITOR, PermissionLevel.ADMIN, PermissionLevel.OWNER},
    "configure_ranking": {PermissionLevel.ADMIN, PermissionLevel.OWNER},
    "delete_workbook": {PermissionLevel.OWNER},
}

class PermissionService:
    def __init__(self, db: AsyncSession, cache: Redis):
        self.db = db
        self.cache = cache

    async def get_user_permission_level(
        self,
        workbook_id: int,
        user_id: int
    ) -> PermissionLevel:
        # Check cache first
        cache_key = f"workbook:{workbook_id}:permissions:{user_id}"
        cached = await self.cache.get(cache_key)
        if cached:
            return PermissionLevel(int(cached))
        # Check if system admin
        user = await self.db.get(User, user_id)
        if user and user.is_admin:
            return PermissionLevel.SYSTEM_ADMIN
        # Check if owner
        workbook = await self.db.get(Workbook, workbook_id)
        if workbook and workbook.creator_id == user_id:
            return PermissionLevel.OWNER
        # Check permissions table
        query = select(Permission).where(
            Permission.workbook_id == workbook_id,
            Permission.user_id == user_id
        )
        result = await self.db.execute(query)
        perm = result.scalar_one_or_none()
        if perm:
            level = PermissionLevel[perm.role.upper()]
            await self.cache.set(cache_key, level.value, ex=600)
            return level
        if workbook.is_public:
            return PermissionLevel.VIEWER
        raise PermissionError("No access to this workbook")

    async def require_permission(
        self,
        workbook_id: int,
        user_id: int,
        action: str
    ) -> bool:
        level = await self.get_user_permission_level(workbook_id, user_id)
        required = PERMISSION_MATRIX.get(action, set())
        if level not in required and level != PermissionLevel.SYSTEM_ADMIN:
            raise PermissionError(
                f"Action `{action}` requires {required}, you have {level.name}"
            )
        return True

# Decorator for bot handlers
def require_workbook_permission(action: str):
    def decorator(handler):
        @wraps(handler)
        async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
            user_id = update.effective_user.id
            workbook_id = context.user_data.get("current_workbook_id")
            if not workbook_id:
                await update.message.reply_text("Please select a workbook first.")
                return
            service = PermissionService(context.bot_data["db"], context.bot_data["cache"])
            await service.require_permission(workbook_id, user_id, action)
            return await handler(update, context, *args, **kwargs)
        return wrapper
    return decorator
```

## 6.3 Permission Change Audit

Every permission change is logged:

```python
async def log_permission_change(
    self,
    workbook_id: int,
    target_user_id: int,
    old_role: Optional[str],
    new_role: str,
    changed_by: int
):
    audit = AuditLog(
        user_id=changed_by,
        action="permission_changed",
        entity_type="permission",
        entity_id=target_user_id,
        old_value={"role": old_role},
        new_value={"role": new_role, "workbook_id": workbook_id}
    )
    self.db.add(audit)
    await self.db.commit()
    # Invalidate cache
    await self.cache.delete(f"workbook:{workbook_id}:permissions:{target_user_id}")
```

---

# 7. Analytics & Ranking Engine

## 7.1 Analytics Data Model

### 7.1.1 Materialized Views (PostgreSQL)

```sql
-- User quiz performance summary
CREATE MATERIALIZED VIEW mv_user_quiz_stats AS
SELECT
    qa.user_id,
    qa.quiz_id,
    COUNT(*) AS total_attempts,
    MAX(qa.score) AS best_score,
    AVG(qa.score) AS average_score,
    MIN(qa.score) AS worst_score,
    AVG(EXTRACT(EPOCH FROM (qa.completed_at - qa.started_at))) AS avg_time_seconds,
    COUNT(CASE WHEN qa.status = "completed" THEN 1 END) AS completed_attempts,
    COUNT(CASE WHEN qa.status = "abandoned" THEN 1 END) AS abandoned_attempts
FROM quiz_attempts qa
WHERE qa.status IN ("completed", "abandoned")
GROUP BY qa.user_id, qa.quiz_id;

-- Workbook-level aggregated stats
CREATE MATERIALIZED VIEW mv_workbook_stats AS
SELECT
    q.workbook_id,
    COUNT(DISTINCT qa.user_id) AS unique_participants,
    COUNT(qa.id) AS total_attempts,
    AVG(qa.score) AS average_score,
    MAX(qa.score) AS highest_score,
    MIN(qa.score) AS lowest_score,
    AVG(EXTRACT(EPOCH FROM (qa.completed_at - qa.started_at))) AS avg_completion_time,
    COUNT(CASE WHEN qa.score >= q.passing_score THEN 1 END) AS passed_count,
    COUNT(CASE WHEN qa.score < q.passing_score THEN 1 END) AS failed_count
FROM quizzes q
JOIN quiz_attempts qa ON q.id = qa.quiz_id
WHERE qa.status = "completed"
GROUP BY q.workbook_id;

-- Refresh strategy: every 5 minutes via Celery beat
```

### 7.1.2 Real-Time Leaderboard (Redis Sorted Sets)

```python
# app/core/ranking_engine.py
class RankingEngine:
    def __init__(self, db: AsyncSession, cache: Redis):
        self.db = db
        self.cache = cache

    async def calculate_ranking_score(
        self,
        user_id: int,
        workbook_id: int,
        config: RankingConfig
    ) -> float:
        """
        Ranking Score =
            accuracy_weight * accuracy_score +
            consistency_weight * consistency_score +
            speed_weight * speed_score +
            participation_weight * participation_score
        """
        stats = await self._get_user_workbook_stats(user_id, workbook_id)

        # Accuracy: percentage of correct answers across all attempts
        accuracy = stats["correct_answers"] / stats["total_questions"] * 100 if stats["total_questions"] > 0 else 0

        # Consistency: coefficient of variation inverse (lower variance = higher consistency)
        scores = stats["all_scores"]
        if len(scores) > 1:
            mean_score = sum(scores) / len(scores)
            variance = sum((s - mean_score) ** 2 for s in scores) / len(scores)
            std_dev = variance ** 0.5
            cv = std_dev / mean_score if mean_score > 0 else 1
            consistency = max(0, 100 - cv * 100)
        else:
            consistency = accuracy  # Single attempt = accuracy as consistency

        # Speed: inverse of average time (normalized)
        avg_time = stats["avg_time_seconds"]
        benchmark_time = 300  # 5 minutes benchmark
        speed = max(0, (benchmark_time - avg_time) / benchmark_time * 100) if avg_time else 50

        # Participation: number of quizzes attempted / total available
        total_quizzes = await self._count_workbook_quizzes(workbook_id)
        attempted = stats["unique_quizzes_attempted"]
        participation = (attempted / total_quizzes * 100) if total_quizzes > 0 else 0

        # Weighted sum
        score = (
            config.accuracy_weight * accuracy +
            config.consistency_weight * consistency +
            config.speed_weight * speed +
            config.participation_weight * participation
        )
        return round(score, 2)

    async def update_leaderboard(
        self,
        workbook_id: int,
        config_id: Optional[int] = None
    ):
        """Rebuild leaderboard in Redis sorted set."""
        config = await self._get_ranking_config(workbook_id, config_id)
        users = await self._get_workbook_participants(workbook_id)

        redis_key = f"leaderboard:{workbook_id}:{config.id}"
        pipe = self.cache.pipeline()
        pipe.delete(redis_key)

        for user_id in users:
            score = await self.calculate_ranking_score(user_id, workbook_id, config)
            pipe.zadd(redis_key, {str(user_id): score})

        pipe.expire(redis_key, 300)  # 5 min TTL
        await pipe.execute()

    async def get_leaderboard(
        self,
        workbook_id: int,
        config_id: Optional[int] = None,
        top_n: int = 10
    ) -> List[LeaderboardEntry]:
        redis_key = f"leaderboard:{workbook_id}:{config_id or "default"}"
        # Try cache first
        cached = await self.cache.zrevrange(redis_key, 0, top_n - 1, withscores=True)
        if cached:
            return [LeaderboardEntry(user_id=int(uid), score=score) for uid, score in cached]
        # Rebuild if missing
        await self.update_leaderboard(workbook_id, config_id)
        cached = await self.cache.zrevrange(redis_key, 0, top_n - 1, withscores=True)
        return [LeaderboardEntry(user_id=int(uid), score=score) for uid, score in cached]
```

## 7.2 Analytics Service

### 7.2.1 Available Metrics

| Metric | Description | SQL Approach | Cache Strategy |
|--------|-------------|--------------|----------------|
| **Leaderboard** | Top N participants | Redis ZSET | 5 min TTL |
| **Average Score** | Mean score across attempts | Materialized view | 5 min refresh |
| **Accuracy** | % correct answers | Real-time calculation | Per-attempt |
| **Completion Rate** | Completed / Total attempts | Materialized view | 5 min refresh |
| **Average Time** | Mean completion time | Materialized view | 5 min refresh |
| **Participation** | Unique users / total invited | Real-time query | 10 min TTL |
| **Consistency** | Score variance over time | Window function | On-demand |
| **Progress Over Time** | Score trend per user | Time-series | 1 hour TTL |
| **Quiz Difficulty** | Failure rate per quiz | Materialized view | 5 min refresh |
| **Workbook Engagement** | Attempts per workbook | Aggregate query | 10 min TTL |

### 7.2.2 Analytics API Endpoints

```python
# app/api/v1/analytics.py
from fastapi import APIRouter, Depends
from app.core.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.get("/workbooks/{workbook_id}/summary")
async def workbook_summary(
    workbook_id: int,
    service: AnalyticsService = Depends()
):
    """High-level workbook analytics."""
    return await service.get_workbook_summary(workbook_id)

@router.get("/workbooks/{workbook_id}/leaderboard")
async def workbook_leaderboard(
    workbook_id: int,
    config_id: Optional[int] = None,
    top_n: int = 10,
    service: AnalyticsService = Depends()
):
    """Ranked participants for a workbook."""
    return await service.get_leaderboard(workbook_id, config_id, top_n)

@router.get("/quizzes/{quiz_id}/stats")
async def quiz_statistics(
    quiz_id: int,
    service: AnalyticsService = Depends()
):
    """Detailed quiz statistics."""
    return await service.get_quiz_stats(quiz_id)

@router.get("/users/{user_id}/progress")
async def user_progress(
    user_id: int,
    workbook_id: Optional[int] = None,
    service: AnalyticsService = Depends()
):
    """User's learning progress over time."""
    return await service.get_user_progress(user_id, workbook_id)

@router.get("/system/overview")
async def system_overview(
    service: AnalyticsService = Depends(),
    current_user: User = Depends(require_admin)
):
    """System-wide statistics (admin only)."""
    return await service.get_system_overview()
```

## 7.3 Celery Beat Schedule for Analytics Refresh

```python
# app/tasks/analytics_tasks.py
from celery import shared_task
from app.core.ranking_engine import RankingEngine

@shared_task
def refresh_materialized_views():
    """Refresh all analytics materialized views."""
    with db_session() as db:
        db.execute(text("REFRESH MATERIALIZED VIEW CONCURRENTLY mv_user_quiz_stats"))
        db.execute(text("REFRESH MATERIALIZED VIEW CONCURRENTLY mv_workbook_stats"))
        db.commit()

@shared_task
def rebuild_leaderboards():
    """Rebuild all active leaderboards."""
    with db_session() as db:
        engine = RankingEngine(db, redis_client)
        workbooks = db.query(Workbook).filter(Workbook.status == "active").all()
        for workbook in workbooks:
            engine.update_leaderboard(workbook.id)

# celery beat schedule
celery_beat_schedule = {
    "refresh-views": {
        "task": "app.tasks.analytics_tasks.refresh_materialized_views",
        "schedule": 300.0,  # 5 minutes
    },
    "rebuild-leaderboards": {
        "task": "app.tasks.analytics_tasks.rebuild_leaderboards",
        "schedule": 300.0,  # 5 minutes
    },
}
```

---

# 8. Dashboard & Visualization

## 8.1 Dashboard Architecture

The dashboard is a **React 18 SPA** built with Vite, served as static files from FastAPI. It is designed to be lightweight, embeddable, and accessible primarily via Telegram WebApp or direct browser access.

### 8.1.1 Tech Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| **Build Tool** | Vite 5+ | Fast HMR, optimized builds |
| **Framework** | React 18.2+ | Component-based UI |
| **Language** | TypeScript 5+ | Type safety |
| **Styling** | Tailwind CSS 3.4+ | Utility-first CSS |
| **Charts** | Recharts 2.10+ | Responsive charts |
| **Tables** | TanStack Table 8+ | Sortable, filterable tables |
| **State** | Zustand 4.4+ | Lightweight state management |
| **HTTP** | Axios 1.6+ | API requests with interceptors |
| **Router** | React Router 6+ | Client-side routing |
| **Icons** | Lucide React | Consistent icon set |
| **Build Output** | `dist/` | Served via FastAPI static files |

### 8.1.2 Dashboard Pages

| Route | Description | Access |
|-------|-------------|--------|
| `/` | Landing / Login via Telegram | Public |
| `/workbooks` | List accessible workbooks | Authenticated |
| `/workbooks/:id` | Workbook detail + quizzes | Workbook access |
| `/workbooks/:id/analytics` | Workbook analytics dashboard | Editor+ |
| `/workbooks/:id/leaderboard` | Full leaderboard view | All |
| `/quizzes/:id` | Quiz detail + results | Quiz access |
| `/quizzes/:id/analytics` | Quiz-specific analytics | Editor+ |
| `/users/:id/profile` | User profile & stats | Self or Admin |
| `/admin/system` | System admin dashboard | System Admin |
| `/export/:id/status` | Export job status page | Export owner |

### 8.1.3 Dashboard Component Hierarchy

```
App
├── Layout
│   ├── Sidebar (workbook navigation)
│   ├── Header (user info, language, logout)
│   └── Main Content
│       ├── WorkbookListPage
│       │   └── WorkbookCard[]
│       ├── WorkbookDetailPage
│       │   ├── WorkbookHeader
│       │   ├── QuizList
│       │   │   └── QuizCard[]
│       │   └── PermissionPanel
│       ├── AnalyticsDashboard
│       │   ├── KPI Cards (participants, avg score, completion rate)
│       │   ├── ScoreDistributionChart (histogram)
│       │   ├── ParticipationTrendChart (line)
│       │   ├── QuizPerformanceChart (bar)
│       │   ├── LeaderboardTable
│       │   └── TimeAnalysisChart
│       ├── QuizAnalyticsPage
│       │   ├── QuestionDifficultyChart
│       │   ├── AnswerDistributionChart
│       │   └── AttemptTimelineChart
│       └── LeaderboardPage
│           ├── RankingConfigSelector
│           ├── LeaderboardTable (paginated)
│           └── UserDetailModal
```

### 8.1.4 Sample Dashboard Code

```tsx
// dashboard/src/pages/WorkbookAnalytics.tsx
import { useParams } from "react-router-dom";
import { useWorkbookAnalytics } from "../hooks/useAnalytics";
import { KPICard } from "../components/KPICard";
import { ScoreDistributionChart } from "../components/charts/ScoreDistribution";
import { LeaderboardTable } from "../components/LeaderboardTable";

export function WorkbookAnalyticsPage() {
  const { id } = useParams<{ id: string }>();
  const { data, isLoading } = useWorkbookAnalytics(Number(id));

  if (isLoading) return <SkeletonLoader />;

  return (
    <div className="space-y-6 p-6">
      <h1 className="text-2xl font-bold">{data.workbook_title} — Analytics</h1>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <KPICard
          title="Participants"
          value={data.unique_participants}
          icon="Users"
        />
        <KPICard
          title="Avg Score"
          value={`${data.average_score.toFixed(1)}%`}
          icon="Target"
          trend={data.score_trend}
        />
        <KPICard
          title="Completion Rate"
          value={`${data.completion_rate.toFixed(1)}%`}
          icon="CheckCircle"
        />
        <KPICard
          title="Avg Time"
          value={formatDuration(data.avg_completion_time)}
          icon="Clock"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <ScoreDistributionChart data={data.score_distribution} />
        <ParticipationTrendChart data={data.daily_participation} />
      </div>

      <LeaderboardTable
        workbookId={Number(id)}
        configId={data.default_ranking_config_id}
      />
    </div>
  );
}
```

### 8.1.5 Telegram WebApp Integration

```tsx
// dashboard/src/utils/telegram.ts
import { TelegramWebApp } from "@vkruglikov/react-telegram-web-app";

export function initTelegramWebApp() {
  const tg = window.Telegram?.WebApp;
  if (!tg) return null;

  tg.ready();
  tg.expand();
  tg.setHeaderColor("#1a1a2e");
  tg.setBackgroundColor("#1a1a2e");

  // Extract initData for authentication
  const initData = tg.initData;
  const initDataUnsafe = tg.initDataUnsafe;

  return {
    user: initDataUnsafe.user,
    initData,
    authDate: initDataUnsafe.auth_date,
    hash: initDataUnsafe.hash,
    close: tg.close,
    showPopup: tg.showPopup,
    showConfirm: tg.showConfirm,
  };
}

// Auth hook
export function useTelegramAuth() {
  const [authToken, setAuthToken] = useState<string | null>(null);

  useEffect(() => {
    const tg = initTelegramWebApp();
    if (!tg) return;

    // Validate initData with backend
    axios.post("/api/v1/auth/telegram", {
      init_data: tg.initData,
      user: tg.user,
    }).then(res => {
      setAuthToken(res.data.access_token);
      localStorage.setItem("andemta_token", res.data.access_token);
    });
  }, []);

  return authToken;
}
```

## 8.2 Dashboard API Endpoints

```python
# app/api/v1/dashboard.py
from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

router = APIRouter(tags=["dashboard"])

@router.get("/", include_in_schema=False)
async def serve_dashboard():
    """Serve the React dashboard SPA."""
    return FileResponse("app/static/dashboard/index.html")

@router.get("/dashboard/data/workbook/{workbook_id}")
async def workbook_dashboard_data(
    workbook_id: int,
    service: DashboardService = Depends(),
    current_user: User = Depends(get_current_user)
):
    """Aggregated data for workbook analytics dashboard."""
    return await service.get_workbook_dashboard_data(workbook_id, current_user.id)

@router.get("/dashboard/data/quiz/{quiz_id}")
async def quiz_dashboard_data(
    quiz_id: int,
    service: DashboardService = Depends(),
    current_user: User = Depends(get_current_user)
):
    """Aggregated data for quiz analytics dashboard."""
    return await service.get_quiz_dashboard_data(quiz_id, current_user.id)

@router.get("/dashboard/data/user/{user_id}")
async def user_dashboard_data(
    user_id: int,
    workbook_id: Optional[int] = None,
    service: DashboardService = Depends(),
    current_user: User = Depends(get_current_user)
):
    """User progress dashboard data."""
    return await service.get_user_dashboard_data(user_id, workbook_id)
```

## 8.3 Chart Specifications

| Chart | Library | Data Source | Refresh |
|-------|---------|-------------|---------|
| **Score Distribution** | Recharts BarChart | `mv_workbook_stats` | 5 min |
| **Participation Trend** | Recharts LineChart | Daily aggregation | 1 hour |
| **Quiz Performance** | Recharts BarChart | Per-quiz averages | 5 min |
| **Question Difficulty** | Recharts BarChart | Per-question correct % | On-demand |
| **Time Analysis** | Recharts ScatterChart | Attempt duration vs score | 5 min |
| **Progress Over Time** | Recharts AreaChart | User attempt history | On-demand |
| **Leaderboard** | TanStack Table | Redis ZSET | Real-time |

---

# 9. Data Export Pipeline

## 9.1 Export Architecture

Exports are handled asynchronously via Celery to avoid blocking the bot/API. Large datasets (100k+ rows) are processed in the background and delivered via Telegram when ready.

### 9.1.1 Supported Formats

| Format | Extension | Library | Use Case |
|--------|-----------|---------|----------|
| **CSV** | .csv | pandas | Universal compatibility |
| **Parquet** | .parquet | pyarrow | Big data, analytics |
| **Excel** | .xlsx | openpyxl | Business users |
| **JSON** | .json | stdlib | API integration |

### 9.1.2 Export Service

```python
# app/core/export_engine.py
from enum import Enum
import pandas as pd
import pyarrow.parquet as pq
from celery import shared_task

class ExportFormat(Enum):
    CSV = "csv"
    PARQUET = "parquet"
    EXCEL = "xlsx"
    JSON = "json"

class ExportEngine:
    def __init__(self, db: AsyncSession, storage: FileStorage):
        self.db = db
        self.storage = storage

    async def request_export(
        self,
        entity_type: str,  # workbook, quiz, user
        entity_id: int,
        format: ExportFormat,
        filters: Optional[dict] = None,
        requested_by: int
    ) -> ExportJob:
        # Validate permissions
        await self._validate_export_permission(entity_type, entity_id, requested_by)

        # Create job record
        job = ExportJob(
            entity_type=entity_type,
            entity_id=entity_id,
            format=format.value,
            filters=filters or {},
            requested_by=requested_by,
            status="pending",
            created_at=datetime.utcnow()
        )
        self.db.add(job)
        await self.db.commit()

        # Queue background task
        process_export_task.delay(job.id)

        return job

    async def _export_workbook_data(
        self,
        workbook_id: int,
        format: ExportFormat
    ) -> pd.DataFrame:
        # Fetch all related data
        query = """
        SELECT 
            u.telegram_id,
            u.first_name,
            u.last_name,
            w.title as workbook_title,
            q.title as quiz_title,
            qa.attempt_number,
            qa.score,
            qa.total_points,
            qa.max_points,
            qa.started_at,
            qa.completed_at,
            qa.status,
            qu.question_text,
            qu.question_type,
            r.answer_given,
            r.is_correct,
            r.points_earned,
            r.time_taken_seconds
        FROM workbooks w
        JOIN quizzes q ON w.id = q.workbook_id
        JOIN quiz_attempts qa ON q.id = qa.quiz_id
        JOIN users u ON qa.user_id = u.id
        JOIN responses r ON qa.id = r.attempt_id
        JOIN questions qu ON r.question_id = qu.id
        WHERE w.id = :workbook_id
        ORDER BY q.id, qa.user_id, qa.attempt_number, qu.order_index
        """
        result = await self.db.execute(text(query), {"workbook_id": workbook_id})
        df = pd.DataFrame(result.mappings().all())
        return df

    async def _save_export(
        self,
        job: ExportJob,
        df: pd.DataFrame
    ) -> str:
        filename = f"andemta_export_{job.entity_type}_{job.entity_id}_{job.id}.{job.format}"
        filepath = f"/tmp/exports/{filename}"

        os.makedirs("/tmp/exports", exist_ok=True)

        match ExportFormat(job.format):
            case ExportFormat.CSV:
                df.to_csv(filepath, index=False, encoding="utf-8-sig")
            case ExportFormat.PARQUET:
                df.to_parquet(filepath, index=False, engine="pyarrow")
            case ExportFormat.EXCEL:
                df.to_excel(filepath, index=False, engine="openpyxl")
            case ExportFormat.JSON:
                df.to_json(filepath, orient="records", force_ascii=False)

        # Upload to storage (local or S3)
        storage_path = await self.storage.upload(filepath, filename)

        # Cleanup temp file
        os.remove(filepath)

        return storage_path

@shared_task(bind=True, max_retries=3)
def process_export_task(self, job_id: int):
    """Celery task to process export in background."""
    with db_session() as db:
        engine = ExportEngine(db, file_storage)
        job = db.get(ExportJob, job_id)

        try:
            job.status = "processing"
            db.commit()

            df = asyncio.run(engine._export_workbook_data(job.entity_id, ExportFormat(job.format)))
            storage_path = asyncio.run(engine._save_export(job, df))

            job.status = "completed"
            job.file_path = storage_path
            job.completed_at = datetime.utcnow()
            job.row_count = len(df)
            db.commit()

            # Notify user via Telegram
            notify_export_ready.delay(job.requested_by, job.id, storage_path)

        except Exception as exc:
            job.status = "failed"
            job.error_message = str(exc)
            db.commit()
            raise self.retry(exc=exc, countdown=60)
```

### 9.1.3 Export API

```python
# app/api/v1/exports.py
from fastapi import APIRouter, BackgroundTasks

router = APIRouter(prefix="/exports", tags=["exports"])

@router.post("/workbook/{workbook_id}")
async def export_workbook(
    workbook_id: int,
    request: ExportRequest,
    background_tasks: BackgroundTasks,
    engine: ExportEngine = Depends(),
    current_user: User = Depends(get_current_user)
):
    """Request a workbook data export."""
    job = await engine.request_export(
        entity_type="workbook",
        entity_id=workbook_id,
        format=ExportFormat(request.format),
        filters=request.filters,
        requested_by=current_user.id
    )
    return {"job_id": job.id, "status": job.status, "estimated_time": "2-5 minutes"}

@router.get("/jobs/{job_id}")
async def get_export_status(
    job_id: int,
    engine: ExportEngine = Depends(),
    current_user: User = Depends(get_current_user)
):
    """Check export job status."""
    job = await engine.get_job(job_id)
    if job.requested_by != current_user.id and not current_user.is_admin:
        raise HTTPException(403, "Not authorized")
    return {
        "id": job.id,
        "status": job.status,
        "format": job.format,
        "row_count": job.row_count,
        "created_at": job.created_at,
        "completed_at": job.completed_at,
        "download_url": job.file_path if job.status == "completed" else None
    }

@router.get("/jobs/{job_id}/download")
async def download_export(
    job_id: int,
    engine: ExportEngine = Depends(),
    current_user: User = Depends(get_current_user)
):
    """Download completed export file."""
    job = await engine.get_job(job_id)
    if job.status != "completed":
        raise HTTPException(400, "Export not ready")
    if job.requested_by != current_user.id and not current_user.is_admin:
        raise HTTPException(403, "Not authorized")
    return await engine.serve_file(job.file_path)
```

### 9.1.4 Export Notification

```python
# app/tasks/notification_tasks.py
@shared_task
def notify_export_ready(user_id: int, job_id: int, file_path: str):
    """Send Telegram message when export is ready."""
    bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)
    user = get_user_by_id(user_id)

    # Send message with download link
    message = (
        f"📊 Your export is ready!

"
        f"Job ID: {job_id}
"
        f"Download: {settings.APP_URL}/exports/jobs/{job_id}/download

"
        f"The link expires in 24 hours."
    )

    bot.send_message(chat_id=user.telegram_id, text=message)

    # Optionally send file directly if small (< 20MB Telegram limit)
    file_size = os.path.getsize(file_path)
    if file_size < 20 * 1024 * 1024:
        with open(file_path, "rb") as f:
            bot.send_document(chat_id=user.telegram_id, document=f)
```

---

# 10. User Experience & Flows

## 10.1 Onboarding Flow

```
[New User] /start
    |
[Bot] "Welcome to AndemtaBot! 📖
"
        "Your collaborative Bible study companion.

"
        "Choose your language:"
        [English] [Amharic]
    |
[User] Clicks [English]
    |
[Bot] "Great! Let's get you started.

"
        "AndemtaBot helps you:
"
        "- Create Bible study workbooks
"
        "- Build quizzes with multiple question types
"
        "- Share with your study group
"
        "- Track progress and analytics

"
        "What would you like to do first?"
        [Create Workbook] [Join Workbook] [Take a Tour]
    |
[User] Clicks [Take a Tour]
    |
[Bot] "Tour Step 1/5: Workbooks 📚
"
        "A workbook is like a folder for your Bible study.
"
        "It can contain multiple quizzes on different topics.

"
        "[Next] [Skip Tour]"
    |
... (5 steps) ...
    |
[Bot] "Tour complete! You're ready to start.

"
        "Quick commands:
"
        "/workbook_new — Create a workbook
"
        "/workbooks — List your workbooks
"
        "/help — Show all commands

"
        "May your studies be blessed! 🙏"
```

## 10.2 Typical User Journeys

### 10.2.1 Bible Study Leader (Creator)

```
Day 1: Create workbook "Book of Romans Study"
    + Add quiz "Romans Chapter 1-4"
    + Add 20 questions (MCQ, T/F, fill blank)
    + Set passing score to 70%
    + Publish quiz

Day 2: Share workbook
    + /workbook_share -> Generate code ROMANS2026
    + Share code in study group Telegram chat
    + Set 2 members as Editors
    + Set 1 member as Admin

Day 3: Monitor participation
    + /workbook_analytics -> See 15 participants
    + Check average score: 78%
    + Notice Quiz 3 has low scores -> Add study material

Day 4: Export results
    + /export -> Request CSV export
    + Receive file with all responses
    + Share insights with group leader

Week 2: Configure ranking
    + /ranking_config -> Set: 50% accuracy, 30% consistency, 20% speed
    + View updated leaderboard
    + Announce top 3 participants in group
```

### 10.2.2 Study Group Member (Participant)

```
Day 1: Join workbook
    + Receive share code ROMANS2026 from leader
    + /start -> Enter code -> Joined as Viewer
    + See workbook with 3 quizzes

Day 2: Take first quiz
    + /quiz_take -> Select "Romans Chapter 1-4"
    + Complete 20 questions in 12 minutes
    + Score: 16/20 (80%) -> Rank #5
    + Review incorrect answers with explanations

Day 3: Check progress
    + /my_stats -> See personal dashboard
    + Accuracy: 80%, Speed: above average
    + /quiz_leaderboard -> See standing #5 of 15

Week 2: Take remaining quizzes
    + Complete all 3 quizzes
    + Overall workbook score: 82%
    + Climb to Rank #3 on leaderboard
    + Receive encouragement message from bot
```

### 10.2.3 Church Administrator (System Admin)

```
Weekly: Monitor system health
    + /admin_stats -> 45 workbooks, 320 users, 1,200 attempts
    + Check error rates in Sentry -> 0.1% error rate
    + Review growth metrics -> +15% users this week

Monthly: Community management
    + /admin_broadcast -> Announce new features
    + Review feedback from /feedback command
    + Check export usage -> 23 exports this month
    + Plan content partnerships with Bible societies
```

## 10.3 Error Handling & User Feedback

### 10.3.1 Common Error Patterns

| Error | Bot Response | Action |
|-------|------------|--------|
| **Permission Denied** | "You don't have permission to [action]. Contact the workbook owner." | Log audit, suggest /permissions |
| **Quiz Not Found** | "Quiz not found. Use /quizzes to see available quizzes." | Offer list |
| **Max Attempts Reached** | "You've used all {N} attempts for this quiz." | Show previous results |
| **Invalid Share Code** | "Invalid or expired share code. Ask the owner for a new one." | Log attempt |
| **Rate Limited** | "Please slow down. You can send {N} messages per minute." | Redis counter |
| **Export Too Large** | "This export has {N} rows and may take 5-10 minutes. You'll be notified when ready." | Queue job |
| **Database Error** | "Something went wrong. Our team has been notified. Please try again in a moment." | Sentry alert |
| **Timeout** | "The quiz timed out. Your progress was saved up to question {N}." | Auto-save state |

### 10.3.2 Confirmation Patterns

```
Destructive actions require confirmation:

[User] /workbook_delete
[Bot] "Are you sure you want to delete 'Book of Romans Study'?
"
        "This will archive the workbook and all its quizzes.
"
        "This action cannot be undone.

"
        "[Yes, Delete] [Cancel]"

[User] Clicks [Yes, Delete]
[Bot] "Workbook 'Book of Romans Study' has been archived.
"
        "You can restore it within 30 days from /workbooks."
```

## 10.4 Localization (i18n)

### 10.4.1 Supported Languages (MVP)

| Language | Code | Status | Translator |
|----------|------|--------|------------|
| **English** | `en` | Primary | Native |
| **Amharic** | `am` | Primary | Native speaker review |
| **Tigrinya** | `ti` | Future | Community |
| **Oromo** | `om` | Future | Community |

### 10.4.2 Message Structure

```python
# app/bot/messages.py
from babel.support import Translations
from app.config import settings

def get_translations(lang: str) -> Translations:
    return Translations.load("locales", [lang, "en"])

def _(key: str, lang: str = "en", **kwargs) -> str:
    translations = get_translations(lang)
    return translations.gettext(key).format(**kwargs)

# Usage in handlers
async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    lang = user.language_code or "en"

    message = _(
        "welcome_message",
        lang=lang,
        name=user.first_name
    )
    await update.message.reply_text(message)
```

### 10.4.3 PO File Structure (Amharic Example)

```po
# locales/am/LC_MESSAGES/messages.po
msgid "welcome_message"
msgstr "እንኳን ወደ AndemtaBot በደህና መጡ፣ {name}! 📖"

msgid "workbook_created"
msgstr "የስራ መጽሐፍ ተፈጥሯል!
"
       "ርዕስ፡ {title}
"
       "ኮድ፡ {share_code}"

msgid "quiz_complete"
msgstr "ፈተናውን ጨርሰዋል! 🎉
"
       "ውጤት፡ {score}/{total} ({percentage}%)
"
       "ሰዓት፡ {time}
"
       "ደረጃ፡ #{rank}"

msgid "permission_denied"
msgstr "ይህንን ድርጊት ለመፈፀም ፍቃድ የለዎትም።"
```

---

# 11. Security & Compliance

## 11.1 Threat Model

| Threat | Likelihood | Impact | Mitigation |
|--------|------------|--------|------------|
| **Telegram Webhook spoofing** | Medium | High | Secret token validation, IP whitelist |
| **JWT token theft** | Medium | High | Short expiry, refresh tokens, HTTPS only |
| **Rate limit abuse** | High | Medium | Redis-based per-user throttling, CAPTCHA (future) |
| **SQL Injection** | Low | Critical | SQLAlchemy ORM, parameterized queries |
| **XSS via dashboard** | Low | High | React auto-escaping, CSP headers, input sanitization |
| **Data export abuse** | Medium | Medium | Permission checks, row limits, audit logging |
| **Bot token exposure** | Low | Critical | Environment variables, secret management, rotation |
| **DDoS on webhook** | Medium | High | Rate limiting, Cloudflare (future), auto-scaling |
| **Privilege escalation** | Low | Critical | RBAC enforcement at every layer, audit logs |
| **Data breach** | Low | Critical | Encryption at rest, least privilege DB access, backups |

## 11.2 Authentication & Authorization

### 11.2.1 Telegram WebApp Auth

```python
# app/api/v1/auth.py
from hmac import new as hmac_new
from hashlib import sha256
from urllib.parse import parse_qsl

def validate_telegram_init_data(init_data: str, bot_token: str) -> bool:
    """
    Validate Telegram WebApp initData according to official docs.
    https://core.telegram.org/bots/webapps#validating-data-received-via-the-web-app
    """
    parsed = dict(parse_qsl(init_data))
    received_hash = parsed.pop("hash", "")

    # Create data_check_string
    data_check_string = "
".join(
        f"{k}={v}" for k, v in sorted(parsed.items())
    )

    # Calculate secret key
    secret_key = hmac_new(
        key=b"WebAppData",
        msg=bot_token.encode(),
        digestmod=sha256
    ).digest()

    # Calculate hash
    calculated_hash = hmac_new(
        key=secret_key,
        msg=data_check_string.encode(),
        digestmod=sha256
    ).hexdigest()

    return hmac.compare_digest(calculated_hash, received_hash)

@router.post("/auth/telegram")
async def telegram_auth(request: TelegramAuthRequest):
    if not validate_telegram_init_data(request.init_data, settings.TELEGRAM_BOT_TOKEN):
        raise HTTPException(401, "Invalid Telegram authentication")

    user_data = request.user
    user = await get_or_create_user(
        telegram_id=user_data.id,
        username=user_data.username,
        first_name=user_data.first_name,
        last_name=user_data.last_name,
        language_code=user_data.language_code
    )

    # Generate JWT
    access_token = create_access_token(
        data={"sub": str(user.id), "telegram_id": user.telegram_id},
        expires_delta=timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    refresh_token = create_refresh_token(
        data={"sub": str(user.id)},
        expires_delta=timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)
    )

    return {"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"}
```

### 11.2.2 API Authentication Middleware

```python
# app/dependencies.py
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        user_id = int(payload.get("sub"))
        if user_id is None:
            raise HTTPException(401, "Invalid token")
    except JWTError:
        raise HTTPException(401, "Invalid or expired token")

    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(401, "User not found")

    # Check token blacklist (Redis)
    if await redis_client.get(f"blacklist:token:{token}"):
        raise HTTPException(401, "Token revoked")

    return user

async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if not current_user.is_admin:
        raise HTTPException(403, "Admin access required")
    return current_user
```

## 11.3 Rate Limiting

```python
# app/bot/middleware.py
from telegram.ext import BaseHandler
import time

class RateLimitMiddleware(BaseHandler):
    def __init__(self, cache: Redis, limit: int = 30, window: int = 60):
        self.cache = cache
        self.limit = limit
        self.window = window

    async def handle(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        key = f"rate_limit:{user_id}"

        current = await self.cache.get(key)
        if current and int(current) >= self.limit:
            await update.message.reply_text(
                "You're sending messages too quickly. Please wait a moment."
            )
            return

        pipe = self.cache.pipeline()
        pipe.incr(key)
        pipe.expire(key, self.window)
        await pipe.execute()

# API rate limiting (slowapi)
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@router.get("/workbooks")
@limiter.limit("30/minute")
async def list_workbooks(...):
    ...
```

## 11.4 Data Protection

### 11.4.1 Encryption

| Layer | Method | Key Management |
|-------|--------|---------------|
| **Database** | PostgreSQL native encryption (TDE) | Cloud provider KMS |
| **Backups** | AES-256-GCM | Dedicated backup key |
| **JWT Secrets** | HS256 with 256-bit key | Environment variable, rotation quarterly |
| **Bot Token** | Environment variable only | Docker secrets / AWS Secrets Manager |
| **Export Files** | AES-256 encrypted at rest | Per-export temporary key |

### 11.4.2 GDPR Compliance

| Requirement | Implementation |
|-------------|---------------|
| **Right to Access** | `/my_stats` shows all user data; admin can export user record |
| **Right to Erasure** | `/delete_account` soft-deletes user; 30-day purge job |
| **Data Minimization** | Only store Telegram ID, name, language; no phone/email |
| **Purpose Limitation** | Data used only for quiz functionality; no marketing |
| **Consent** | Implicit via /start; explicit for data export |
| **Breach Notification** | Automated alerts; 72-hour notification process |
| **DPO Contact** | `/support` -> privacy@andemta.bot |

### 11.4.3 Audit Logging

All sensitive actions are logged:

```python
# app/core/audit_logger.py
class AuditLogger:
    async def log(
        self,
        action: str,
        entity_type: str,
        entity_id: Optional[int],
        user_id: Optional[int],
        old_value: Optional[dict],
        new_value: Optional[dict],
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        log_entry = AuditLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            old_value=old_value,
            new_value=new_value,
            ip_address=ip_address,
            user_agent=user_agent,
            created_at=datetime.utcnow()
        )
        self.db.add(log_entry)
        await self.db.commit()

        # Also send to external SIEM if configured
        if settings.SIEM_WEBHOOK:
            await self._send_to_siem(log_entry)
```

**Logged Actions:**
- `user_created`, `user_deleted`, `user_banned`
- `workbook_created`, `workbook_deleted`, `workbook_archived`
- `quiz_created`, `quiz_published`, `quiz_deleted`
- `question_added`, `question_edited`, `question_deleted`
- `permission_granted`, `permission_revoked`, `permission_changed`
- `quiz_attempt_started`, `quiz_attempt_completed`, `quiz_attempt_abandoned`
- `export_requested`, `export_completed`, `export_downloaded`
- `ranking_config_changed`, `admin_broadcast_sent`

---

# 12. Infrastructure & DevOps

## 12.1 Docker Configuration

### 12.1.1 docker-compose.yml (Development)

```yaml
version: "3.8"

services:
  app:
    build:
      context: .
      dockerfile: docker/Dockerfile.app
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/andemta
      - REDIS_URL=redis://redis:6379/0
      - TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN}
      - JWT_SECRET_KEY=${JWT_SECRET_KEY}
    volumes:
      - ./app:/app/app
      - exports:/app/exports
    depends_on:
      - db
      - redis
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  worker:
    build:
      context: .
      dockerfile: docker/Dockerfile.worker
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/andemta
      - REDIS_URL=redis://redis:6379/0
      - TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN}
    volumes:
      - ./app:/app/app
      - exports:/app/exports
    depends_on:
      - db
      - redis
    command: celery -A app.tasks worker -l info

  beat:
    build:
      context: .
      dockerfile: docker/Dockerfile.worker
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/andemta
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - db
      - redis
    command: celery -A app.tasks beat -l info

  db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=postgres
      - POSTGRES_DB=andemta
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"

  dashboard:
    build:
      context: ./dashboard
      dockerfile: ../docker/Dockerfile.dashboard
    ports:
      - "3000:3000"
    volumes:
      - ./dashboard/src:/app/src
    environment:
      - VITE_API_URL=http://localhost:8000

volumes:
  postgres_data:
  redis_data:
  exports:
```

### 12.1.2 Dockerfile.app

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y     gcc     libpq-dev     && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY pyproject.toml poetry.lock ./
RUN pip install poetry &&     poetry config virtualenvs.create false &&     poetry install --no-dev

# Copy application
COPY app/ ./app/
COPY alembic/ ./alembic/
COPY alembic.ini ./

# Build dashboard static files
COPY dashboard/dist/ ./app/static/dashboard/

# Run migrations and start
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
```

## 12.2 Production Deployment

### 12.2.1 Infrastructure (Hetzner Cloud Example)

```
┌─────────────────────────────────────────┐
│           Hetzner Cloud (VPS)            │
│  ┌─────────────────────────────────┐    │
│  │         Traefik (Reverse Proxy)  │    │
│  │  - Auto HTTPS (Let's Encrypt)    │    │
│  │  - Rate limiting                 │    │
│  │  - Request routing               │    │
│  └─────────────────────────────────┘    │
│              │                          │
│  ┌───────────┴───────────┐             │
│  │                       │             │
│  ▼                       ▼             │
│  ┌─────────┐      ┌─────────┐        │
│  │ FastAPI │      │ FastAPI │        │
│  │ App #1  │      │ App #2  │        │
│  │ (Docker)│      │ (Docker)│        │
│  └────┬────┘      └────┬────┘        │
│       │                │              │
│  ┌────┴────────────────┴────┐        │
│  │      PostgreSQL 15        │        │
│  │      (Docker Volume)      │        │
│  └───────────────────────────┘        │
│  ┌───────────────────────────┐        │
│  │      Redis 7 (Docker)     │        │
│  └───────────────────────────┘        │
│  ┌───────────────────────────┐        │
│  │   Celery Worker (Docker)  │        │
│  └───────────────────────────┘        │
└─────────────────────────────────────────┘
```

### 12.2.2 Traefik Configuration

```yaml
# docker-compose.prod.yml
services:
  traefik:
    image: traefik:v2.10
    command:
      - "--api.insecure=false"
      - "--providers.docker=true"
      - "--providers.docker.exposedbydefault=false"
      - "--entrypoints.web.address=:80"
      - "--entrypoints.websecure.address=:443"
      - "--certificatesresolvers.letsencrypt.acme.tlschallenge=true"
      - "--certificatesresolvers.letsencrypt.acme.email=admin@andemta.bot"
      - "--certificatesresolvers.letsencrypt.acme.storage=/letsencrypt/acme.json"
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
      - letsencrypt:/letsencrypt

  app:
    build:
      context: .
      dockerfile: docker/Dockerfile.app
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.andemta.rule=Host(`api.andemta.bot`)"
      - "traefik.http.routers.andemta.tls=true"
      - "traefik.http.routers.andemta.tls.certresolver=letsencrypt"
      - "traefik.http.services.andemta.loadbalancer.server.port=8000"
    environment:
      - APP_ENV=production
      - DATABASE_URL=${DATABASE_URL}
      - REDIS_URL=${REDIS_URL}
    deploy:
      replicas: 2
      update_config:
        parallelism: 1
        delay: 10s
      restart_policy:
        condition: on-failure
```

## 12.3 CI/CD Pipeline

### 12.3.1 GitHub Actions Workflow

```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_PASSWORD: postgres
          POSTGRES_DB: andemta_test
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 5432:5432
      redis:
        image: redis:7
        ports:
          - 6379:6379

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Install Poetry
        uses: snok/install-poetry@v1

      - name: Install dependencies
        run: poetry install --with dev

      - name: Run linting
        run: |
          poetry run ruff check .
          poetry run ruff format --check .
          poetry run mypy app/

      - name: Run tests
        env:
          DATABASE_URL: postgresql+asyncpg://postgres:postgres@localhost:5432/andemta_test
          REDIS_URL: redis://localhost:6379/1
        run: poetry run pytest --cov=app --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          files: ./coverage.xml

  deploy-staging:
    needs: test
    if: github.ref == 'refs/heads/develop'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Deploy to staging
        run: |
          ssh ${{ secrets.STAGING_SSH }} "cd /opt/andemta && git pull && docker-compose -f docker-compose.prod.yml up -d --build"

  deploy-production:
    needs: test
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    environment: production
    steps:
      - uses: actions/checkout@v4
      - name: Deploy to production
        run: |
          ssh ${{ secrets.PROD_SSH }} "cd /opt/andemta && git pull && docker-compose -f docker-compose.prod.yml up -d --build"
```

## 12.4 Monitoring & Alerting

### 12.4.1 Sentry Integration

```python
# app/main.py
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

if settings.APP_ENV == "production":
    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        integrations=[
            FastApiIntegration(),
            SqlalchemyIntegration(),
        ],
        traces_sample_rate=0.1,
        profiles_sample_rate=0.1,
        environment=settings.APP_ENV,
        release=settings.GIT_COMMIT_SHA,
    )
```

### 12.4.2 Prometheus Metrics

```python
# app/middleware/metrics.py
from prometheus_client import Counter, Histogram, Gauge

request_count = Counter("andemta_requests_total", "Total requests", ["method", "endpoint", "status"])
request_duration = Histogram("andemta_request_duration_seconds", "Request duration", ["method", "endpoint"])
active_users = Gauge("andemta_active_users", "Currently active users")
quiz_attempts = Counter("andemta_quiz_attempts_total", "Total quiz attempts", ["quiz_id", "status"])

@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = time.time() - start

    request_count.labels(
        method=request.method,
        endpoint=request.url.path,
        status=response.status_code
    ).inc()

    request_duration.labels(
        method=request.method,
        endpoint=request.url.path
    ).observe(duration)

    return response
```

### 12.4.3 Alerting Rules

| Alert | Condition | Severity | Action |
|-------|-----------|----------|--------|
| **High Error Rate** | > 5% errors in 5 min | Critical | PagerDuty + Slack |
| **High Latency** | P95 > 2s for 10 min | Warning | Slack |
| **DB Connection Pool** | > 80% utilized | Warning | Slack |
| **Redis Memory** | > 85% used | Warning | Slack |
| **Disk Space** | > 90% full | Critical | PagerDuty + Slack |
| **Bot Down** | Webhook failing for 2 min | Critical | PagerDuty + Email |
| **Export Queue** | > 100 jobs pending | Warning | Slack |
| **Failed Login** | > 10/min from single IP | Warning | Auto-block IP |

## 12.5 Backup & Disaster Recovery

### 12.5.1 Backup Strategy

| Component | Frequency | Method | Retention |
|-----------|-----------|--------|-----------|
| **PostgreSQL** | Daily 02:00 UTC | `pg_dump` + compress | 30 days |
| **PostgreSQL** | Hourly (WAL) | WAL archiving | 7 days |
| **Redis** | Daily | `redis-cli SAVE` + copy | 7 days |
| **Export Files** | Daily | rsync to backup server | 30 days |
| **Config/Secrets** | On change | Git + encrypted backup | Indefinite |

### 12.5.2 Disaster Recovery Runbook

```
RPO (Recovery Point Objective): 1 hour
RTO (Recovery Time Objective): 4 hours

Scenario 1: Database Corruption
1. Stop application containers
2. Restore from latest pg_dump: pg_restore -d andemta backup.sql
3. Replay WAL logs if needed
4. Verify data integrity
5. Restart application
6. Notify users via /admin_broadcast

Scenario 2: Complete Server Failure
1. Provision new server (Terraform/ansible)
2. Restore Docker Compose config from Git
3. Restore PostgreSQL from S3 backup
4. Restore Redis (or accept cache loss)
5. Update DNS to new IP
6. Verify webhook endpoint
7. Notify users

Scenario 3: Bot Token Compromised
1. Revoke token via @BotFather
2. Generate new token
3. Update environment variable
4. Redeploy containers
5. Update webhook URL if changed
```

---

# 13. Testing Strategy

## 13.1 Testing Pyramid

```
        /       /        / E2E \      <- 5% (Playwright, Telegram test bot)
     /________    /             / Integration \   <- 15% (API tests, DB tests, Redis tests)
  /______________ /                /    Unit Tests    \ <- 80% (pytest, mocked dependencies)
/____________________```

## 13.2 Unit Testing

### 13.2.1 Test Structure

```python
# tests/unit/test_quiz_service.py
import pytest
from unittest.mock import AsyncMock, MagicMock
from app.core.quiz_service import QuizService
from app.models import Quiz, Question, QuizAttempt

@pytest.fixture
def mock_db():
    return AsyncMock()

@pytest.fixture
def quiz_service(mock_db):
    return QuizService(mock_db)

class TestQuizService:
    @pytest.mark.asyncio
    async def test_start_quiz_attempt_success(self, quiz_service, mock_db):
        # Arrange
        quiz = MagicMock(id=1, workbook_id=1, max_attempts=3)
        mock_db.get.return_value = quiz
        mock_db.execute.return_value.scalar.return_value = 0  # No previous attempts

        # Act
        attempt = await quiz_service.start_quiz_attempt(quiz_id=1, user_id=1)

        # Assert
        assert attempt.status == "in_progress"
        assert attempt.attempt_number == 1
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_start_quiz_attempt_max_reached(self, quiz_service, mock_db):
        # Arrange
        quiz = MagicMock(id=1, workbook_id=1, max_attempts=1)
        mock_db.get.return_value = quiz
        mock_db.execute.return_value.scalar.return_value = 1  # Already attempted

        # Act & Assert
        with pytest.raises(AttemptLimitExceeded):
            await quiz_service.start_quiz_attempt(quiz_id=1, user_id=1)

    @pytest.mark.asyncio
    async def test_grade_answer_mcq_single_correct(self, quiz_service):
        question = MagicMock(
            question_type="mcq_single",
            correct_answer={"choice": "A"},
            points=1.0
        )
        answer = {"choice": "A"}

        is_correct, points = quiz_service._grade_answer(question, answer)

        assert is_correct is True
        assert points == 1.0

    @pytest.mark.asyncio
    async def test_grade_answer_fill_blank_fuzzy(self, quiz_service):
        question = MagicMock(
            question_type="fill_blank",
            correct_answer={"text": "Saul"},
            points=1.0
        )
        answer = {"text": "saul "}  # Lowercase + trailing space

        is_correct, points = quiz_service._grade_answer(question, answer)

        assert is_correct is True
```

### 13.2.2 Test Coverage Targets

| Layer | Target | Tools |
|-------|--------|-------|
| **Business Logic** | > 90% | pytest + pytest-asyncio |
| **API Endpoints** | > 85% | pytest + TestClient |
| **Bot Handlers** | > 80% | pytest + mock updates |
| **Database Models** | > 75% | pytest + test DB |
| **Dashboard (FE)** | > 70% | Vitest + React Testing Library |

## 13.3 Integration Testing

### 13.3.1 API Integration Tests

```python
# tests/integration/test_api_workbooks.py
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_create_workbook(client: AsyncClient, auth_headers):
    response = await client.post(
        "/api/v1/workbooks",
        json={"title": "Test Workbook", "description": "Test desc"},
        headers=auth_headers
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Test Workbook"
    assert data["share_code"] is not None

@pytest.mark.asyncio
async def test_workbook_permissions_enforced(client: AsyncClient, auth_headers):
    # Create workbook as user 1
    wb = await client.post("/api/v1/workbooks", json={"title": "Private"}, headers=auth_headers)
    wb_id = wb.json()["id"]

    # Try to access as user 2 (different auth)
    other_auth = {"Authorization": "Bearer other_user_token"}
    response = await client.get(f"/api/v1/workbooks/{wb_id}", headers=other_auth)
    assert response.status_code == 403
```

### 13.3.2 Database Integration Tests

```python
# tests/integration/test_db.py
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

@pytest.mark.asyncio
async def test_quiz_attempt_cascade_delete(db: AsyncSession):
    # Create workbook -> quiz -> attempt -> responses
    workbook = await create_test_workbook(db)
    quiz = await create_test_quiz(db, workbook.id)
    attempt = await create_test_attempt(db, quiz.id)
    response = await create_test_response(db, attempt.id)

    # Delete attempt
    await db.delete(attempt)
    await db.commit()

    # Verify responses are deleted (cascade)
    result = await db.execute(select(Response).where(Response.attempt_id == attempt.id))
    assert result.scalar_one_or_none() is None
```

## 13.4 E2E Testing

### 13.4.1 Telegram Bot E2E

```python
# tests/e2e/test_bot_flows.py
import pytest
from telegram import Update, Message, User as TelegramUser

@pytest.mark.asyncio
async def test_full_quiz_flow(bot_app, test_db):
    # Simulate user /start
    update = create_update("/start", user_id=123, username="testuser")
    await bot_app.process_update(update)

    # Create workbook
    update = create_update("/workbook_new", user_id=123)
    await bot_app.process_update(update)

    # Enter title
    update = create_update("Test Workbook", user_id=123)
    await bot_app.process_update(update)

    # Verify workbook created
    wb = await test_db.execute(select(Workbook).where(Workbook.creator_id == 123))
    assert wb.scalar_one_or_none() is not None
```

### 13.4.2 Dashboard E2E (Playwright)

```typescript
// tests/e2e/dashboard.spec.ts
import { test, expect } from "@playwright/test";

test("user can view workbook analytics", async ({ page }) => {
  // Login via mock Telegram WebApp
  await page.goto("/");
  await page.evaluate(() => {
    window.Telegram = {
      WebApp: {
        initData: "mock_init_data",
        initDataUnsafe: { user: { id: 123, first_name: "Test" } },
        ready: () => {},
        expand: () => {},
      },
    };
  });

  await page.goto("/workbooks/1/analytics");

  await expect(page.locator("text=Participants")).toBeVisible();
  await expect(page.locator("text=Avg Score")).toBeVisible();
  await expect(page.locator("[data-testid='score-chart']")).toBeVisible();
});
```

## 13.5 Load Testing

### 13.5.1 k6 Load Test Script

```javascript
// tests/load/quiz_taking.js
import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  stages: [
    { duration: "2m", target: 100 },   // Ramp up
    { duration: "5m", target: 100 },   // Steady state
    { duration: "2m", target: 200 },   // Spike
    { duration: "5m", target: 200 },   // Sustained load
    { duration: "2m", target: 0 },     // Ramp down
  ],
  thresholds: {
    http_req_duration: ["p(95)<2000"], // 95% under 2s
    http_req_failed: ["rate<0.01"],    // < 1% errors
  },
};

export default function () {
  const token = __ENV.API_TOKEN;

  const res = http.post("${__ENV.API_URL}/quizzes/1/attempts", null, {
    headers: { Authorization: `Bearer ${token}` },
  });

  check(res, {
    "status is 201": (r) => r.status === 201,
    "response time < 2s": (r) => r.timings.duration < 2000,
  });

  sleep(1);
}
```

### 13.5.2 Load Test Targets

| Metric | Target | Test Scenario |
|--------|--------|---------------|
| **Concurrent Users** | 200 | Simultaneous quiz attempts |
| **Requests/sec** | 100 | Mixed API workload |
| **P95 Latency** | < 2s | Quiz start endpoint |
| **Error Rate** | < 0.1% | All endpoints |
| **DB Connections** | < 50 | Under max load |
| **Redis Memory** | < 1GB | Leaderboard cache |

---

# 14. Development Phases & Milestones

## 14.1 Phase 1: Foundation (Weeks 1–4)

### Sprint 1: Project Setup & Core Infrastructure

**Goal:** Development environment, CI/CD, database, basic bot skeleton

| Task | Owner | Est. Hours | Status |
|------|-------|------------|--------|
| Initialize GitHub repo with project structure | Dev Lead | 4 | Todo |
| Set up Docker Compose (app, db, redis, worker) | DevOps | 8 | Todo |
| Configure Poetry + pyproject.toml with all deps | Dev Lead | 4 | Todo |
| Set up Alembic migrations framework | Backend | 4 | Todo |
| Create base SQLAlchemy models (User, Workbook, Quiz, Question) | Backend | 8 | Todo |
| Implement Pydantic settings (env vars) | Backend | 4 | Todo |
| Set up pytest + async test fixtures | Backend | 4 | Todo |
| Configure GitHub Actions CI (lint, test, type-check) | DevOps | 4 | Todo |
| Create bot application skeleton with /start, /help | Backend | 6 | Todo |
| Set up Sentry error tracking | DevOps | 2 | Todo |
| **Deliverable:** Bot responds to /start and /help, CI passes | — | — | — |

### Sprint 2: Workbook & Quiz CRUD

**Goal:** Users can create, read, update, delete workbooks and quizzes via bot

| Task | Owner | Est. Hours | Status |
|------|-------|------------|--------|
| Implement WorkbookService (create, list, share, delete) | Backend | 10 | Todo |
| Implement workbook conversation handlers | Backend | 10 | Todo |
| Implement QuizService (create, edit, publish, archive) | Backend | 8 | Todo |
| Implement quiz conversation handlers | Backend | 8 | Todo |
| Add inline keyboards for workbook/quiz navigation | Backend | 6 | Todo |
| Write unit tests for WorkbookService | Backend | 6 | Todo |
| Write unit tests for QuizService | Backend | 6 | Todo |
| Implement Redis caching for workbook lists | Backend | 4 | Todo |
| **Deliverable:** Full workbook/quiz CRUD via Telegram commands | — | — | — |

## 14.2 Phase 2: Quiz Engine (Weeks 5–8)

### Sprint 3: Question Management & Quiz Taking

**Goal:** Full quiz creation and taking experience with multiple question types

| Task | Owner | Est. Hours | Status |
|------|-------|------------|--------|
| Implement Question model with JSONB options/answers | Backend | 6 | Todo |
| Implement question add/edit/delete handlers (all types) | Backend | 12 | Todo |
| Implement quiz attempt lifecycle (start, resume, complete) | Backend | 10 | Todo |
| Implement answer grading engine (all 6 question types) | Backend | 10 | Todo |
| Add quiz timer functionality | Backend | 6 | Todo |
| Implement Redis-based attempt state caching | Backend | 6 | Todo |
| Add quiz result summary with explanations | Backend | 6 | Todo |
| Write integration tests for full quiz flow | Backend | 8 | Todo |
| **Deliverable:** Users can create quizzes with all question types and take them | — | — | — |

### Sprint 4: Permissions & Collaboration

**Goal:** Workbook sharing with role-based access control

| Task | Owner | Est. Hours | Status |
|------|-------|------------|--------|
| Implement Permission model and service | Backend | 8 | Todo |
| Implement role hierarchy and permission matrix | Backend | 6 | Todo |
| Add permission decorators for bot handlers | Backend | 6 | Todo |
| Implement /permissions management UI | Backend | 8 | Todo |
| Implement share code generation and joining | Backend | 6 | Todo |
| Add permission audit logging | Backend | 4 | Todo |
| Write tests for permission enforcement | Backend | 6 | Todo |
| **Deliverable:** Workbooks can be shared with Viewer/Contributor/Editor/Admin roles | — | — | — |

## 14.3 Phase 3: Analytics & Dashboard (Weeks 9–12)

### Sprint 5: Analytics Engine

**Goal:** Real-time and aggregated analytics with leaderboards

| Task | Owner | Est. Hours | Status |
|------|-------|------------|--------|
| Create materialized views for analytics | Backend | 6 | Todo |
| Implement AnalyticsService with all metrics | Backend | 10 | Todo |
| Implement RankingEngine with configurable weights | Backend | 10 | Todo |
| Set up Redis sorted sets for leaderboards | Backend | 6 | Todo |
| Implement Celery beat for view refresh | Backend | 4 | Todo |
| Add /workbook_analytics and /quiz_leaderboard bot commands | Backend | 8 | Todo |
| Write tests for analytics calculations | Backend | 6 | Todo |
| **Deliverable:** Leaderboards, stats, and rankings work in bot | — | — | — |

### Sprint 6: Dashboard Frontend

**Goal:** React dashboard with charts and data visualization

| Task | Owner | Est. Hours | Status |
|------|-------|------------|--------|
| Initialize React + Vite + Tailwind project | Frontend | 4 | Todo |
| Set up React Router and Zustand state | Frontend | 4 | Todo |
| Implement Telegram WebApp auth integration | Frontend | 6 | Todo |
| Create reusable chart components (Recharts) | Frontend | 8 | Todo |
| Build Workbook Analytics page | Frontend | 10 | Todo |
| Build Quiz Analytics page | Frontend | 8 | Todo |
| Build Leaderboard page with ranking config | Frontend | 8 | Todo |
| Build User Profile/Stats page | Frontend | 6 | Todo |
| Integrate dashboard API endpoints | Frontend | 6 | Todo |
| Build and serve static files from FastAPI | DevOps | 4 | Todo |
| **Deliverable:** Dashboard accessible via /dashboard command | — | — | — |

## 14.4 Phase 4: Export & Polish (Weeks 13–16)

### Sprint 7: Data Export Pipeline

**Goal:** Async export to CSV/Parquet with background processing

| Task | Owner | Est. Hours | Status |
|------|-------|------------|--------|
| Implement ExportEngine with pandas/pyarrow | Backend | 8 | Todo |
| Create Celery tasks for export processing | Backend | 6 | Todo |
| Implement export API endpoints | Backend | 6 | Todo |
| Add export notification via Telegram | Backend | 4 | Todo |
| Build export status page in dashboard | Frontend | 6 | Todo |
| Write tests for export pipeline | Backend | 6 | Todo |
| **Deliverable:** Users can request and download exports | — | — | — |

### Sprint 8: Localization, Testing & Launch Prep

**Goal:** Production-ready with Amharic/English support

| Task | Owner | Est. Hours | Status |
|------|-------|------------|--------|
| Set up Babel i18n framework | Backend | 6 | Todo |
| Extract all strings to .po files | Backend | 8 | Todo |
| Translate all messages to Amharic | Translator | 12 | Todo |
| Implement language switching (/language command) | Backend | 4 | Todo |
| Achieve > 80% test coverage | QA | 16 | Todo |
| Run load tests with k6 | DevOps | 6 | Todo |
| Security audit (dependency check, code review) | DevOps | 8 | Todo |
| Set up production infrastructure (Hetzner/AWS) | DevOps | 10 | Todo |
| Configure monitoring (Sentry, Grafana) | DevOps | 6 | Todo |
| Write deployment runbook | DevOps | 4 | Todo |
| Create user onboarding tutorial | Product | 6 | Todo |
| **Deliverable:** MVP live on production, ready for beta users | — | — | — |

## 14.5 Milestone Summary

| Milestone | Date | Criteria | Status |
|-----------|------|----------|--------|
| **M0: Project Kickoff** | Week 0 | Repo created, team aligned, requirements finalized | Planned |
| **M1: Core Bot** | Week 2 | Bot responds, CI green, DB schema stable | Planned |
| **M2: Workbook/Quiz CRUD** | Week 4 | Full CRUD via Telegram, tests passing | Planned |
| **M3: Quiz Engine** | Week 6 | All question types, grading, timer working | Planned |
| **M4: Permissions** | Week 8 | RBAC enforced, sharing functional | Planned |
| **M5: Analytics** | Week 10 | Leaderboards, stats, rankings operational | Planned |
| **M6: Dashboard** | Week 12 | React dashboard with charts live | Planned |
| **M7: Export** | Week 14 | CSV/Parquet export working | Planned |
| **M8: MVP Launch** | Week 16 | Production deployed, 100 beta users | Planned |

## 14.6 Resource Allocation

| Role | Count | Phase 1 | Phase 2 | Phase 3 | Phase 4 |
|------|-------|---------|---------|---------|---------|
| **Backend Developer** | 2 | 100% | 100% | 60% | 40% |
| **Frontend Developer** | 1 | 20% | 20% | 100% | 80% |
| **DevOps Engineer** | 1 | 50% | 20% | 20% | 100% |
| **QA Engineer** | 1 | 20% | 40% | 60% | 100% |
| **Product Owner** | 1 | 30% | 20% | 20% | 40% |
| **Translator (Amharic)** | 1 | 0% | 0% | 0% | 50% |

---

# 15. Post-MVP Roadmap

## 15.1 Version 1.1 (Months 5–6): Enhanced Collaboration

| Feature | Description | Effort |
|---------|-------------|--------|
| **Real-time Collaboration** | Multiple editors editing quiz simultaneously | 2 weeks |
| **Comment System** | Comments on questions and quizzes | 1 week |
| **Version History** | Track changes to quizzes with diff view | 2 weeks |
| **Question Bank** | Reusable question library across workbooks | 1 week |
| **Bulk Import** | Import questions from CSV/Excel | 1 week |
| **Quiz Templates** | Pre-built quiz templates (Genesis, Exodus, etc.) | 1 week |

## 15.2 Version 1.2 (Months 7–8): Advanced Features

| Feature | Description | Effort |
|---------|-------------|--------|
| **Timed Quizzes** | Per-question timer with auto-advance | 1 week |
| **Practice Mode** | Unlimited attempts with hints | 1 week |
| **Study Mode** | Flashcard-style review before quiz | 2 weeks |
| **Bible Integration** | Auto-lookup verses, verse-of-day | 2 weeks |
| **Audio Questions** | Support for audio-based questions | 1 week |
| **Image Questions** | Support for image-based questions | 1 week |
| **Quiz Scheduling** | Schedule quiz availability windows | 1 week |

## 15.3 Version 1.3 (Months 9–10): Scale & Intelligence

| Feature | Description | Effort |
|---------|-------------|--------|
| **AI-Powered Insights** | GPT-based study recommendations | 2 weeks |
| **Adaptive Quizzing** | Difficulty adjusts based on performance | 2 weeks |
| **Spaced Repetition** | Review scheduling based on forgetting curve | 2 weeks |
| **Multi-language Support** | Tigrinya, Oromo, Ge'ez | 2 weeks |
| **White-label Option** | Custom branding for churches | 2 weeks |
| **API Webhooks** | External integrations (Zapier, etc.) | 1 week |

## 15.4 Version 2.0 (Months 11–12): Platform Expansion

| Feature | Description | Effort |
|---------|-------------|--------|
| **Mobile App** | Native iOS/Android app | 8 weeks |
| **Web Platform** | Full web app independent of Telegram | 6 weeks |
| **Video Study** | Integration with video Bible studies | 3 weeks |
| **Live Sessions** | Real-time group quiz sessions | 3 weeks |
| **Certificates** | PDF completion certificates | 1 week |
| **Monetization** | Freemium tiers, church subscriptions | 2 weeks |

## 15.5 Technical Debt & Infrastructure (Ongoing)

| Initiative | Timeline | Description |
|------------|----------|-------------|
| **Kubernetes Migration** | Month 6 | Move from Docker Compose to K8s |
| **Elasticsearch** | Month 7 | Full-text search for Bible verses |
| **ClickHouse** | Month 8 | Time-series analytics database |
| **CDN** | Month 5 | Cloudflare for static assets |
| **Multi-region** | Month 10 | Deploy to EU + US regions |
| **SOC 2 Compliance** | Month 12 | Security certification |

---

# Appendices

## Appendix A: Entity Relationship Diagram (Detailed)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                                   users                                     │
│  ┌─────────┐ ┌─────────────┐ ┌──────────┐ ┌───────────┐ ┌──────────────┐ │
│  │ id (PK) │ │ telegram_id │ │ username │ │ is_admin  │ │ created_at   │ │
│  └────┬────┘ └─────────────┘ └──────────┘ └───────────┘ └──────────────┘ │
│       │                                                                     │
│       │ 1                          *                                        │
│       ├─────────────────────────────┐                                       │
│       │                             │                                       │
│       │                    ┌────────┴────────┐                              │
│       │                    │   workbooks     │                              │
│       │                    │  ┌───────────┐  │                              │
│       │                    │  │ id (PK)   │  │                              │
│       │                    │  │ creator_id│◄─┘                              │
│       │                    │  │ share_code│  │                              │
│       │                    │  └───────────┘  │                              │
│       │                    └────────┬────────┘                              │
│       │                             │                                       │
│       │                             │ 1    *                                │
│       │                             ├──────────────┐                        │
│       │                             │              │                        │
│       │                    ┌────────┴─────┐ ┌────┴────────┐               │
│       │                    │   quizzes    │ │ permissions │               │
│       │                    │  ┌────────┐  │ │ ┌────────┐  │               │
│       │                    │  │ id(PK) │  │ │ │id(PK)  │  │               │
│       │                    │  │workbook│◄─┘ │ │workbook│◄─┘               │
│       │                    │  │ status │  │  │ │ user_id│◄────────────────┤
│       │                    │  └────────┘  │  │ │ role   │  │               │
│       │                    └──────┬───────┘  │ └────────┘  │               │
│       │                           │ 1   *    └─────────────┘               │
│       │                           ├──────────────┐                          │
│       │                           │              │                          │
│       │                  ┌────────┴──────┐ ┌───┴───────────┐              │
│       │                  │   questions   │ │ quiz_attempts │              │
│       │                  │  ┌────────┐   │ │ ┌──────────┐  │              │
│       │                  │  │ id(PK) │   │ │ │ id (PK)  │  │              │
│       │                  │  │ quiz_id│◄──┘ │ │ quiz_id  │◄─┘              │
│       │                  │  │ type   │   │  │ │ user_id  │◄───────────────┤
│       │                  │  │ options│   │  │ │ status   │  │              │
│       │                  │  └────────┘   │  │ └──────────┘  │              │
│       │                  └───────────────┘  └───────┬───────┘              │
│       │                                             │ 1   *                │
│       │                                             ├──────────────┐      │
│       │                                             │              │      │
│       │                                    ┌────────┴──────┐       │      │
│       │                                    │   responses   │       │      │
│       │                                    │  ┌──────────┐ │       │      │
│       │                                    │  │ id (PK)  │ │       │      │
│       │                                    │  │attempt_id│◄─┘       │      │
│       │                                    │  │question_id│◄────────┘      │
│       │                                    │  │is_correct │  │              │
│       │                                    │  └──────────┘  │              │
│       │                                    └─────────────────┘              │
│       │                                                                     │
│       │ 1                          *                                        │
│       ├─────────────────────────────┐                                       │
│       │                             │                                       │
│       │                    ┌────────┴────────┐                              │
│       │                    │   audit_logs    │                              │
│       │                    │  ┌───────────┐  │                              │
│       │                    │  │ id (PK)   │  │                              │
│       │                    │  │ user_id   │◄─┘                              │
│       │                    │  │ action    │  │                              │
│       │                    │  │ entity    │  │                              │
│       │                    │  └───────────┘  │                              │
│       │                    └─────────────────┘                              │
│       │                                                                     │
│       │ 1                          *                                        │
│       ├─────────────────────────────┐                                       │
│       │                             │                                       │
│       │                    ┌────────┴────────┐                              │
│       │                    │ ranking_configs │                              │
│       │                    │  ┌───────────┐  │                              │
│       │                    │  │ id (PK)   │  │                              │
│       │                    │  │created_by │◄─┘                              │
│       │                    │  │ weights   │  │                              │
│       │                    │  └───────────┘  │                              │
│       │                    └─────────────────┘                              │
└───────┴─────────────────────────────────────────────────────────────────────┘
```

## Appendix B: API Specification (OpenAPI Snippets)

### B.1 Authentication

```yaml
/api/v1/auth/telegram:
  post:
    summary: Authenticate via Telegram WebApp
    requestBody:
      content:
        application/json:
          schema:
            type: object
            properties:
              init_data:
                type: string
                description: Telegram WebApp initData
              user:
                type: object
                properties:
                  id: { type: integer }
                  first_name: { type: string }
                  username: { type: string }
    responses:
      200:
        description: JWT tokens
        content:
          application/json:
            schema:
              type: object
              properties:
                access_token: { type: string }
                refresh_token: { type: string }
                token_type: { type: string, default: bearer }
```

### B.2 Workbooks

```yaml
/api/v1/workbooks:
  get:
    summary: List accessible workbooks
    parameters:
      - name: include_shared
        in: query
        schema: { type: boolean, default: true }
    responses:
      200:
        description: List of workbooks
        content:
          application/json:
            schema:
              type: array
              items:
                $ref: '#/components/schemas/Workbook'

  post:
    summary: Create new workbook
    requestBody:
      content:
        application/json:
          schema:
            type: object
            required: [title]
            properties:
              title: { type: string, maxLength: 255 }
              description: { type: string }
              is_public: { type: boolean, default: false }
    responses:
      201:
        description: Created workbook
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/Workbook'

/api/v1/workbooks/{workbook_id}:
  get:
    summary: Get workbook details
    parameters:
      - name: workbook_id
        in: path
        required: true
        schema: { type: integer }
    responses:
      200:
        description: Workbook with quizzes
        content:
          application/json:
            schema:
              allOf:
                - $ref: '#/components/schemas/Workbook'
                - type: object
                  properties:
                    quizzes: { type: array, items: { $ref: '#/components/schemas/Quiz' } }
                    permissions: { type: array, items: { $ref: '#/components/schemas/Permission' } }
```

### B.3 Quiz Attempts

```yaml
/api/v1/quizzes/{quiz_id}/attempts:
  post:
    summary: Start a new quiz attempt
    parameters:
      - name: quiz_id
        in: path
        required: true
        schema: { type: integer }
    responses:
      201:
        description: Attempt created
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/QuizAttempt'

  post:
    summary: Submit an answer
    parameters:
      - name: attempt_id
        in: path
        required: true
        schema: { type: integer }
    requestBody:
      content:
        application/json:
          schema:
            type: object
            required: [question_id, answer]
            properties:
              question_id: { type: integer }
              answer: { type: object }
    responses:
      200:
        description: Grading result
        content:
          application/json:
            schema:
              type: object
              properties:
                is_correct: { type: boolean }
                points_earned: { type: number }
                correct_answer: { type: object }
                explanation: { type: string }
                next_question: { $ref: '#/components/schemas/Question' }
                is_complete: { type: boolean }
```

## Appendix C: Environment Configuration Templates

### C.1 .env.example (Development)

```bash
# Application
APP_ENV=development
APP_DEBUG=true
APP_LOG_LEVEL=DEBUG
APP_HOST=0.0.0.0
APP_PORT=8000

# Telegram
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_WEBHOOK_URL=
TELEGRAM_WEBHOOK_SECRET=dev_secret
TELEGRAM_BOT_USERNAME=AndemtaDevBot

# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/andemta_dev
DATABASE_POOL_SIZE=10
DATABASE_MAX_OVERFLOW=5

# Redis
REDIS_URL=redis://localhost:6379/0
REDIS_POOL_SIZE=20

# Security
JWT_SECRET_KEY=dev-secret-key-change-in-production-min-32-chars
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# Features
ENABLE_DASHBOARD=true
ENABLE_EXPORTS=true
MAX_WORKBOOKS_PER_USER=10
MAX_QUIZZES_PER_WORKBOOK=20
MAX_QUESTIONS_PER_QUIZ=50
RATE_LIMIT_PER_MINUTE=60

# Monitoring
SENTRY_DSN=
ENABLE_PROMETHEUS=false

# Storage
EXPORT_STORAGE_PATH=./exports
MAX_EXPORT_ROWS=10000
```

### C.2 .env.production

```bash
# Application
APP_ENV=production
APP_DEBUG=false
APP_LOG_LEVEL=INFO
APP_HOST=0.0.0.0
APP_PORT=8000
APP_WORKERS=4

# Telegram
TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN}
TELEGRAM_WEBHOOK_URL=https://api.andemta.bot/webhook
TELEGRAM_WEBHOOK_SECRET=${TELEGRAM_WEBHOOK_SECRET}
TELEGRAM_BOT_USERNAME=AndemtaBot

# Database
DATABASE_URL=${DATABASE_URL}
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=10

# Redis
REDIS_URL=${REDIS_URL}
REDIS_POOL_SIZE=50

# Security
JWT_SECRET_KEY=${JWT_SECRET_KEY}
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
JWT_REFRESH_TOKEN_EXPIRE_DAYS=30

# Features
ENABLE_DASHBOARD=true
ENABLE_EXPORTS=true
MAX_WORKBOOKS_PER_USER=50
MAX_QUIZZES_PER_WORKBOOK=100
MAX_QUESTIONS_PER_QUIZ=200
RATE_LIMIT_PER_MINUTE=30

# Monitoring
SENTRY_DSN=${SENTRY_DSN}
ENABLE_PROMETHEUS=true
PROMETHEUS_PORT=9090

# Storage
EXPORT_STORAGE_PATH=/app/exports
MAX_EXPORT_ROWS=100000

# Backup
BACKUP_S3_BUCKET=andemta-backups
BACKUP_S3_REGION=eu-central-1
BACKUP_ENCRYPTION_KEY=${BACKUP_ENCRYPTION_KEY}
```

## Appendix D: Operational Runbooks

### D.1 Deploying a New Release

```bash
# 1. Ensure all tests pass locally
poetry run pytest

# 2. Update version in pyproject.toml
poetry version patch  # or minor/major

# 3. Tag release
git tag -a v1.0.1 -m "Release v1.0.1"
git push origin v1.0.1

# 4. GitHub Actions auto-deploys to staging
# Verify staging: https://staging-api.andemta.bot/health

# 5. Run smoke tests on staging
poetry run pytest tests/e2e --env=staging

# 6. Approve production deployment in GitHub Actions
# (Manual approval gate)

# 7. Monitor production for 30 minutes
# - Sentry error rate
# - Grafana response times
# - Telegram bot responsiveness

# 8. Announce release in admin channel
```

### D.2 Handling a Production Incident

```
1. DETECT (via alert)
   - Acknowledge alert in PagerDuty
   - Create incident channel: #incident-YYYY-MM-DD

2. ASSESS
   - Check Sentry for error spikes
   - Check Grafana for resource metrics
   - Check bot status: curl https://api.andemta.bot/health
   - Identify scope: single user, single workbook, or system-wide

3. MITIGATE
   - If bot unresponsive: Switch to polling mode temporarily
   - If DB overloaded: Scale connection pool, enable read replica
   - If specific feature broken: Toggle feature flag off
   - If data corruption: Stop writes, restore from backup

4. RESOLVE
   - Apply fix
   - Verify fix with test user
   - Monitor for 1 hour

5. COMMUNICATE
   - Update status page
   - Post in #incident-YYYY-MM-DD
   - If > 1 hour downtime: Notify users via /admin_broadcast

6. POST-MORTEM (within 24 hours)
   - Document timeline
   - Identify root cause
   - Create action items
   - Update runbooks
```

### D.3 Database Migration Procedure

```bash
# 1. Create migration
poetry run alembic revision --autogenerate -m "add_user_preferences"

# 2. Review generated migration
# - Check for data loss risks
# - Check for long-running operations
# - Ensure backward compatibility

# 3. Test migration locally
poetry run alembic upgrade head
poetry run pytest

# 4. Test rollback
poetry run alembic downgrade -1
poetry run alembic upgrade head

# 5. Deploy to staging
# GitHub Actions auto-runs migration

# 6. Verify staging
# - Check schema version: SELECT version_num FROM alembic_version
# - Run integration tests

# 7. Schedule production migration
# - Prefer low-traffic window (02:00–04:00 UTC)
# - For large tables: Use pt-online-schema-change or similar

# 8. Execute production migration
ssh prod-server "cd /opt/andemta && docker-compose exec app alembic upgrade head"

# 9. Verify production
# - Check schema version
# - Monitor error rates for 30 min
# - Confirm application functionality
```

### D.4 Rotating Secrets

```bash
# 1. Generate new secret
NEW_JWT_KEY=$(openssl rand -hex 32)

# 2. Update secret in vault (AWS Secrets Manager / HashiCorp Vault)
aws secretsmanager put-secret-value   --secret-id andemta/jwt-secret   --secret-string "$NEW_JWT_KEY"

# 3. Rolling restart (zero-downtime)
# Update env var on one app instance
# Restart instance
# Verify health
# Repeat for other instances

# 4. Verify old tokens still work (dual validation period)
# During transition, accept both old and new signatures
# After 24 hours, remove old key support

# 5. Rotate Telegram bot token (if compromised)
# @BotFather -> /revoke -> /token
# Update env var
# Update webhook URL if needed
# Restart bot application
```

---

# Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-08-27 | Development Team | Initial comprehensive execution plan |

---


> "Each of you should use whatever gift you have received to serve others, as faithful stewards of God's grace in its various forms." — 1 Peter 4:10
