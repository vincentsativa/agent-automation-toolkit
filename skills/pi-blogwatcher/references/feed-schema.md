# BlogWatcher Database Schema

The BlogWatcher skill uses a SQLite database to store feeds and articles. This document describes the schema for reference.

**Database location:** `data\blogwatcher.db` (relative to skill directory)

---

## `feeds` Table

Stores the list of RSS/Atom feeds being monitored.

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER PRIMARY KEY AUTOINCREMENT | Unique feed identifier |
| `url` | TEXT UNIQUE NOT NULL | The RSS/Atom feed URL |
| `name` | TEXT | Human-readable name (optional, can be NULL) |
| `category` | TEXT | Category tag for grouping feeds (optional) |
| `last_scanned` | TEXT | ISO 8601 datetime of last successful scan |
| `added_at` | TEXT | ISO 8601 datetime when feed was added |

**Example row:**
```
id: 1
url: https://techcrunch.com/feed/
name: TechCrunch
category: Tech
last_scanned: 2026-04-18T19:30:00
added_at: 2026-04-15T10:00:00
```

---

## `articles` Table

Stores articles ingested from feeds.

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER PRIMARY KEY AUTOINCREMENT | Unique article identifier |
| `feed_id` | INTEGER | Foreign key → `feeds.id` |
| `guid` | TEXT UNIQUE | Feed-provided unique identifier (can be NULL) |
| `title` | TEXT | Article title |
| `link` | TEXT | URL to the full article |
| `published` | TEXT | Publication date (ISO 8601 or raw string from feed) |
| `summary` | TEXT | Article summary/description (first 500 chars) |
| `is_read` | INTEGER DEFAULT 0 | Read state: `0` = unread, `1` = read |
| `ingested_at` | TEXT | ISO 8601 datetime when article was added to database |
| `content_hash` | TEXT | SHA256 hash of title+link+published (fallback dedup key) |

**Example row:**
```
id: 1234
feed_id: 1
guid: https://techcrunch.com/?p=123456
title: How transformers work
link: https://techcrunch.com/2026/04/18/how-transformers-work/
published: 2026-04-18T14:00:00Z
summary: A deep dive into transformer architecture...
is_read: 0
ingested_at: 2026-04-18T19:30:00
content_hash: a1b2c3d4e5f6...
```

---

## Indexes

The following indexes are created for query performance:

| Index Name | Column(s) | Purpose |
|------------|-----------|---------|
| `idx_articles_content_hash` | `content_hash` | Fast deduplication lookups |
| `idx_articles_is_read` | `is_read` | Fast unread article queries |
| `idx_articles_feed_id` | `feed_id` | Fast feed-based queries |

---

## Deduplication Logic

Articles are deduplicated using a two-tier approach:

1. **Primary key: `guid`**
   - Most RSS/Atom feeds provide a unique GUID for each article
   - This is the most reliable deduplication method
   - Stored in the `guid` column

2. **Fallback key: `content_hash`**
   - If no GUID is provided by the feed, a SHA256 hash is computed
   - Hash input: `title + link + published` (concatenated)
   - Stored in the `content_hash` column
   - Ensures articles are not duplicated even without GUIDs

**Deduplication query:**
```sql
SELECT id FROM articles 
WHERE guid = ? OR content_hash = ?
```

If either match is found, the article is considered a duplicate and not inserted.

---

## Read State (`is_read`)

The `is_read` column tracks whether an article has been read:

| Value | Meaning |
|-------|---------|
| `0` | Unread (default for new articles) |
| `1` | Read (marked by user) |

**Query for unread articles:**
```sql
SELECT * FROM articles WHERE is_read = 0
```

**Mark article as read:**
```sql
UPDATE articles SET is_read = 1 WHERE id = ?
```

---

## Relationships

```
feeds (1) ──────< articles (N)
  │                  │
  │ id               │ feed_id
  │                  │
  └──────────────────┘
```

- Each feed can have many articles
- Each article belongs to one feed
- When a feed is deleted, all its articles are deleted (cascade behavior implemented in scripts)

---

## Date/Time Format

All datetime fields use **ISO 8601 format**:

```
2026-04-18T19:30:00
2026-04-18T19:30:00.123456  (with microseconds)
```

The `published` field may contain raw date strings from feeds if they cannot be parsed. These are stored as-is for reference.
