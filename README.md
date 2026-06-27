# 🤠 Wild West Bounty Board API

> *"Wanted: Dead or Alive. No questions asked. Rewards paid in gold."*

A Django REST API for managing a frontier town's bounty board. Every outlaw in the territory has a price on their head — and every sheriff in town has their own private ledger.

---

# Name - Sugandh Kumar
# Roll - 24B0357

## 🎯 Frontier Chosen — Bounty Board

You run the **official bounty office** of a frontier town deep in the Wild West. Outlaws are posted on the board with a reward for whoever brings them in. Only you can see your own postings — this isn't a public noticeboard. Each bounty tracks the outlaw's name, the reward on their head, whether they're still `wanted` or already `captured`, their threat level, and whether they can be brought in dead or alive.

---

## 🚀 How to Run

**From a fresh clone, all it takes is:**

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Apply database migrations
python manage.py migrate

# 3. Start the dev server
python manage.py runserver
```

The API is then available at `http://localhost:8000/`.

> **Note:** SQLite is used — no database server setup required.

---

## 📡 API Endpoints

| Method | Path | Auth Required | Description |
|--------|------|:-------------:|-------------|
| `POST` | `/api/auth/register/` | ❌ | Register a new user |
| `POST` | `/api/auth/login/` | ❌ | Get JWT access + refresh tokens |
| `POST` | `/api/auth/refresh/` | ❌ | Refresh an expired access token |
| `GET` | `/api/bounties/` | ✅ | List **your** bounties (cached, filterable) |
| `POST` | `/api/bounties/` | ✅ | Post a new bounty |
| `GET` | `/api/bounties/summary/` | ✅ | Sheriff's aggregate stats |
| `GET` | `/api/bounties/<id>/` | ✅ | Retrieve a single bounty (ownership enforced) |
| `PUT` | `/api/bounties/<id>/` | ✅ | Full update (ownership enforced) |
| `PATCH` | `/api/bounties/<id>/` | ✅ | Partial update (ownership enforced) |
| `DELETE` | `/api/bounties/<id>/` | ✅ | Delete a bounty (ownership enforced) |

### Authentication

All bounty endpoints require a **JWT Bearer token** in the `Authorization` header:

```
Authorization: Bearer <your_access_token>
```

---

## 🎁 Bonus Features

### ⏱️ Rate Limiting

DRF's built-in throttle classes are configured with custom scopes:

| Scope | Limit | Applied To |
|-------|-------|------------|
| `bounty_anon` | 20 requests / minute | Unauthenticated IPs (register/login) |
| `bounty_user` | 60 requests / minute | Authenticated users (all bounty endpoints) |

When the limit is breached, the API returns HTTP `429` with a Wild West-flavoured error:

```json
{
  "error": "Slow down, partner. The sheriff's watching — you're riding too fast.",
  "status_code": 429
}
```

Configured in `settings.py` under `DEFAULT_THROTTLE_RATES` — easy to adjust.

### 💾 Caching (Bounty List)

The `GET /api/bounties/` endpoint uses **Django's local-memory cache** (no Redis or Memcached required to boot):

- **Cache key**: per-user + per-query-string — so `?status=wanted` and `?status=captured` get separate cache entries.
- **TTL**: 5 minutes (configurable via `BOUNTY_LIST_CACHE_TIMEOUT` in settings).
- **Cache hit/miss**: visible via the `X-Cache: HIT` or `X-Cache: MISS` response header.

**Cache invalidation**: Any write operation (`POST`, `PUT`, `PATCH`, `DELETE`) **immediately invalidates the entire cache** for that user via a registry-based system (`cache_utils.py`). The next `GET` is guaranteed to serve fresh data from the database.

---

## ✨ Creative Additions

### 🔴 Danger Level (`danger_level`)

Each bounty carries a threat rating:

| Value | Meaning |
|-------|---------|
| `low` | A pickpocket or petty thief |
| `medium` | Armed and unpredictable |
| `high` | Known killer |
| `legendary` | The most dangerous outlaw alive |

**Why it fits:** Real-world bounties varied enormously in danger. A cattle rustler is not the same as Billy the Kid. This field lets sheriffs prioritise which outlaws to chase first.

### 💀 Dead or Alive (`dead_or_alive`)

A boolean flag (`true`/`false`) indicating whether the bounty hunter may bring the outlaw in by any means, or must deliver them alive for trial.

**Why it fits:** This is a classic Wild West distinction — some outlaws were too dangerous to risk a live capture, while others needed to testify or face the hangman publicly.

### ⏰ Bounty Expiry (`expires_at`)

An optional `datetime` field. When a bounty's expiry date has passed:

- `is_expired` field returns `true`
- `expiry_note` returns a human-readable message like *"This bounty lapsed on June 30, 2026. The outlaw may have rode off into the sunset."*
- The record is **not deleted** — historical records stay on the books.
- For bounties expiring soon, `expiry_note` warns *"This bounty expires in 2 day(s)."*

**Why it fits:** Posting authorities sometimes had time-limited warrants. An expired bounty is still a record — it just means the reward is no longer claimable.

### 📊 Sheriff's Summary (`GET /api/bounties/summary/`)

A custom read-only endpoint returning aggregate stats **scoped to the requesting user**:

```json
{
  "sheriff": "wyatt_earp",
  "total_bounties": 12,
  "total_reward_pool": "15500.00",
  "wanted_count": 8,
  "captured_count": 4,
  "expired_count": 1,
  "highest_value_target": {
    "id": 7,
    "target_name": "Black Bart",
    "reward": "5000.00",
    "status": "wanted",
    "danger_level": "legendary"
  },
  "summary": "Sheriff wyatt_earp has 12 bounty/ies posted. 8 outlaw(s) still wanted, 4 brought in."
}
```

**Why it fits:** Every sheriff's office kept a running ledger. This endpoint is the digital equivalent — an at-a-glance view of your board.

### 🤠 Themed Error Messages

All DRF error responses are intercepted by a custom exception handler (`exceptions.py`) and translated into Wild West language:

| Status | Message |
|--------|---------|
| `400` | *"Whoa there, partner — your request don't make a lick of sense."* |
| `401` | *"This town don't recognize you, stranger. Show your badge (JWT token)."* |
| `403` | *"That bounty ain't yours to claim, partner. Move along."* |
| `404` | *"Outlaw's gone — no record found in these parts."* |
| `429` | *"Slow down, partner. The sheriff's watching — you're riding too fast."* |
| `500` | *"Something's spooked the horses. The server's thrown a shoe."* |

Original DRF detail is preserved in the `detail` field for debugging.

### 🔍 Filtering & Ordering

`GET /api/bounties/` supports the following query parameters:

| Parameter | Type | Example |
|-----------|------|---------|
| `status` | `wanted` \| `captured` | `?status=wanted` |
| `danger_level` | `low` \| `medium` \| `high` \| `legendary` | `?danger_level=legendary` |
| `ordering` | `reward` \| `-reward` \| `created_at` \| `-created_at` | `?ordering=-reward` |
| `min_reward` | number | `?min_reward=500` |
| `max_reward` | number | `?max_reward=2000` |
| `dead_or_alive` | `true` \| `false` | `?dead_or_alive=true` |

Combine params freely: `?status=wanted&ordering=-reward&danger_level=high`

---

## 📋 Field Reference

A complete bounty object (all fields):

```json
{
  "id": 1,
  "target_name": "Black Bart",
  "reward": "5000.00",
  "status": "wanted",
  "danger_level": "legendary",
  "dead_or_alive": true,
  "expires_at": "2026-12-31T23:59:59Z",
  "is_expired": false,
  "expiry_note": "This bounty expires in 186 day(s).",
  "description": "Last seen near the Silver Gulch mine. Wanted for stagecoach robbery.",
  "owner": "wyatt_earp",
  "created_at": "2026-06-28T00:00:00Z",
  "updated_at": "2026-06-28T00:00:00Z"
}
```

| Field | Type | Required | Notes |
|-------|------|:--------:|-------|
| `id` | integer | auto | Primary key |
| `target_name` | string | ✅ | The outlaw's name or alias |
| `reward` | decimal | ✅ | Gold coins offered for capture |
| `status` | string | ✅ | `wanted` or `captured` |
| `danger_level` | string | — | `low`, `medium` (default), `high`, `legendary` |
| `dead_or_alive` | boolean | — | `true` = either way (default), `false` = alive only |
| `expires_at` | datetime (ISO 8601) | — | Optional bounty expiry |
| `is_expired` | boolean | read-only | Auto-computed |
| `expiry_note` | string \| null | read-only | Human-readable expiry status |
| `description` | string | — | Free-text notes |
| `owner` | string | read-only | Username of the posting sheriff |
| `created_at` | datetime | read-only | Auto-set |
| `updated_at` | datetime | read-only | Auto-updated |

---

## 🏗️ Project Structure

```
week3_WEBDEV_LS/
├── manage.py
├── requirements.txt
├── db.sqlite3              ← created on first migrate
├── bounty_project/         ← Django project config
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
└── bounty_board/           ← Django app
    ├── models.py           ← Bounty model
    ├── serializers.py      ← DRF serializers
    ├── views.py            ← All API views
    ├── urls.py             ← App-level URL routing
    ├── throttles.py        ← Rate limiting classes
    ├── cache_utils.py      ← Caching + invalidation helpers
    ├── exceptions.py       ← Wild West error handler
    └── admin.py            ← Admin site registration
```

---

## 🛡️ Security Notes

- **Ownership isolation**: Users can only see, edit, and delete their own bounties. Attempting to access another user's bounty by ID returns `404` (not `403`) to prevent ID enumeration attacks — the existence of the record is never revealed.
- **JWT authentication**: Access tokens expire in 60 minutes; refresh tokens in 7 days. Token rotation and blacklisting are enabled via `rest_framework_simplejwt`.
- **Rate limiting**: Protects against brute-force and abuse on all endpoints.
