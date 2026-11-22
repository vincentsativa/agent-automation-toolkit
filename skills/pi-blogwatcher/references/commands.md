# BlogWatcher Command Reference

Complete reference for all BlogWatcher scripts. Use these commands to manage RSS/Atom feed monitoring.

## Windows Path Convention

On Windows, use backslashes in paths:
```
python scripts\feed_scan.py --all
```

---

## 1. db_init.py

Initialize the SQLite database and create all required tables.

**Usage:**
```
python scripts\db_init.py [--log]
```

| Flag | Description |
|------|-------------|
| `--log` | Enable logging to `data\blogwatcher.log` |

**Output:**
```
[blogwatcher] Database ready.
```

**Example:**
```
python scripts\db_init.py
```

---

## 2. feed_add.py

Add a new RSS/Atom feed to the watchlist.

**Usage:**
```
python scripts\feed_add.py --url <feed_url> [--name <display_name>] [--category <tag>] [--log]
```

| Flag | Description |
|------|-------------|
| `--url` | Feed URL (required, must start with `http://` or `https://`) |
| `--name` | Human-readable name for the feed (optional) |
| `--category` | Category tag for grouping feeds (optional) |
| `--log` | Enable logging to `data\blogwatcher.log` |

**Output:**
```
[blogwatcher] Feed added: TechCrunch (https://techcrunch.com/feed/) [category: Tech]
```

**Example:**
```
python scripts\feed_add.py --url https://techcrunch.com/feed/ --name "TechCrunch" --category Tech
```

---

## 3. feed_remove.py

Remove a feed and all its articles from the watchlist.

**Usage:**
```
python scripts\feed_remove.py --id <feed_id> [--log]
python scripts\feed_remove.py --url <feed_url> [--log]
```

| Flag | Description |
|------|-------------|
| `--id` | Feed ID to remove |
| `--url` | Feed URL to remove (alternative to `--id`) |
| `--log` | Enable logging to `data\blogwatcher.log` |

**Output:**
```
[blogwatcher] Removed feed: TechCrunch (https://techcrunch.com/feed/)
```

**Error (not found):**
```
[blogwatcher] Feed not found: 999
```

**Example:**
```
python scripts\feed_remove.py --id 5
```

---

## 4. feed_scan.py

Fetch and ingest new articles from RSS/Atom feeds.

**Usage:**
```
python scripts\feed_scan.py --all [--log]
python scripts\feed_scan.py --id <feed_id> [--log]
```

| Flag | Description |
|------|-------------|
| `--id` | Scan a specific feed by ID |
| `--all` | Scan all feeds in the watchlist |
| `--log` | Enable logging to `data\blogwatcher.log` |

**Output:**
```
[blogwatcher] Scanned: TechCrunch, 5 new articles
[blogwatcher] Scanned: The Verge, 3 new articles
```

**Network error (continues to next feed):**
```
[blogwatcher] Network error for Example Feed: [Errno 11001] getaddrinfo failed
[blogwatcher] Scanned: TechCrunch, 2 new articles
```

**Example:**
```
python scripts\feed_scan.py --all
```

---

## 5. feed_list.py

List feeds or unread articles.

**Usage:**
```
python scripts\feed_list.py --feeds [--json]
python scripts\feed_list.py --unread [--category <tag>] [--json] [--export json]
python scripts\feed_list.py --all-articles [--json]
```

| Flag | Description |
|------|-------------|
| `--feeds` | List all watched feeds |
| `--unread` | List all unread articles grouped by feed |
| `--all-articles` | List all articles (read + unread) |
| `--category` | Filter by category (use with `--unread`) |
| `--json` | Output as JSON instead of plain text |
| `--export json` | Export unread articles for pipeline integration |

**Plain text output (`--feeds`):**
```
=== Watched Feeds (3) ===

--- Tech ---
[1] TechCrunch
    URL: https://techcrunch.com/feed/
    Last scanned: 2026-04-18T19:30:00

--- AI ---
[2] AI Blog
    URL: https://ai.example.com/feed
```

**Plain text output (`--unread`):**
```
=== TechCrunch (3 unread) ===
[1234] How transformers work
    https://example.com/post
    Published: 2026-04-18T14:00:00

[1235] New model released
    https://example.com/post2
```

**JSON export (`--unread --export json`):**
```json
{
  "exported_at": "2026-04-18T19:30:00Z",
  "total_unread": 4,
  "articles": [
    {
      "id": 1234,
      "feed_name": "TechCrunch",
      "feed_category": "Tech",
      "title": "How transformers work",
      "link": "https://example.com/post",
      "published": "2026-04-18T14:00:00Z",
      "summary": "..."
    }
  ]
}
```

**Example:**
```
python scripts\feed_list.py --unread --category Tech
```

---

## 6. feed_mark_read.py

Mark articles as read.

**Usage:**
```
python scripts\feed_mark_read.py --id <article_id> [--log]
python scripts\feed_mark_read.py --feed-id <feed_id> [--log]
python scripts\feed_mark_read.py --all --confirm [--log]
```

| Flag | Description |
|------|-------------|
| `--id` | Mark a single article as read |
| `--feed-id` | Mark all articles in a feed as read |
| `--all` | Mark ALL unread articles as read |
| `--confirm` | Confirm non-interactive operation (required for `--all`) |
| `--log` | Enable logging to `data\blogwatcher.log` |

**Output (single article):**
```
[blogwatcher] Marked read: 1 article(s)
```

**Output (all articles):**
```
[blogwatcher] Marked read: 47 article(s)
```

**Interactive confirmation (without `--confirm`):**
```
WARNING: This will mark ALL unread articles as read.
Continue? (y/n):
```

**Example:**
```
python scripts\feed_mark_read.py --id 1234
python scripts\feed_mark_read.py --all --confirm
```

---

## 7. opml_import.py

Import feeds from an OPML file (standard export from Feedly, Inoreader, etc.).

**Usage:**
```
python scripts\opml_import.py --file <path_to_opml.xml> [--category <tag>] [--confirm] [--log]
```

| Flag | Description |
|------|-------------|
| `--file` | Path to OPML file (required) |
| `--category` | Apply this category to all imported feeds |
| `--confirm` | Skip interactive confirmation (non-interactive mode) |
| `--log` | Enable logging to `data\blogwatcher.log` |

**Preview output:**
```
[blogwatcher] Found 15 feeds in OPML file:

  1. TechCrunch [Tech]
     https://techcrunch.com/feed/
  2. The Verge [Tech]
     https://www.theverge.com/rss/index.xml
  ... and 13 more

Import 15 feeds? (y/n):
```

**Success output:**
```
[blogwatcher] Imported: 12 feeds added, 3 skipped (duplicates)
```

**Example:**
```
python scripts\opml_import.py --file C:\Users\<user>\Downloads\feeds.opml --category Imported
```

---

## 8. opml_export.py

Export feeds to an OPML file (compatible with Feedly, Inoreader, etc.).

**Usage:**
```
python scripts\opml_export.py --output <path_to_output.opml> [--category <tag>] [--log]
```

| Flag | Description |
|------|-------------|
| `--output` | Path to output OPML file (required) |
| `--category` | Only export feeds with this category |
| `--log` | Enable logging to `data\blogwatcher.log` |

**Output:**
```
[blogwatcher] Exported: 12 feeds to C:\Users\<user>\Documents\myfeeds.opml
```

**Example:**
```
python scripts\opml_export.py --output C:\Users\<user>\Documents\myfeeds.opml
python scripts\opml_export.py --output C:\Users\<user>\Documents\techfeeds.opml --category Tech
```

---

## 9. n8n_backup.py

Backup blogwatcher data to n8n or trigger workflows.

**Usage**:
```
python scripts\n8n_backup.py --feeds [--log]
python scripts\n8n_backup.py --unread [--log]
python scripts\n8n_backup.py --all [--log]
python scripts\n8n_backup.py --test [--log]
python scripts\n8n_backup.py --trigger-workflow <name> [--data <json>] [--log]
```

| Flag | Description |
|------|-------------|
| `--feeds` | Backup all feeds to n8n webhook |
| `--unread` | Backup unread articles to n8n webhook |
| `--all` | Backup feeds + unread articles |
| `--test` | Test n8n API connection |
| `--trigger-workflow` | Trigger a specific n8n workflow by name |
| `--data` | JSON data to send with workflow trigger |
| `--log` | Enable logging to `data\blogwatcher.log` |

**Output **(feeds backup)
```
[n8n] Backing up 3 feeds to n8n...
[n8n] Backup successful: 3 feeds sent
```

**Output **(unread backup)
```
[n8n] Backing up 20 unread articles to n8n...
[n8n] Backup successful: 20 unread articles sent
```

**Output **(trigger workflow)
```
[n8n] Triggering workflow: process-article...
[n8n] Workflow 'process-article' triggered successfully
[n8n] Workflow response: {"executionId": "12345", "status": "success"}
```

**Example**:
```
python scripts\n8n_backup.py --all
python scripts\n8n_backup.py --trigger-workflow notify-new-articles --data "{\"priority\": \"high\"}"
```

**Configuration**:

Edit `config\n8n.env` to set:
- `N8N_API_URL` - Your n8n instance URL
- `N8N_API_KEY` - Your n8n API key
- `N8N_WEBHOOK_BACKUP` - Webhook URL for feed backups
- `N8N_WEBHOOK_NEW_ARTICLE` - Webhook URL for new article notifications

---

## Exit Codes

All scripts follow this convention:
- `0` - Success
- `1` - Error (details printed to stderr)

---

## Logging

When `--log` flag is provided, actions are logged to:
```
C:\Users\<user>\workspace\skills\blogwatcher\data\blogwatcher.log
```

Log format:
```
[2026-04-18T19:30:00.123456] [blogwatcher] Feed added: TechCrunch (https://techcrunch.com/feed/)
```
