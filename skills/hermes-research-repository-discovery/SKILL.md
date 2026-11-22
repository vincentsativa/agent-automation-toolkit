---
name: repository-discovery
description: Use when the exact GitHub repo owner or name is unknown.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [GitHub, repository, discovery, API, research]
    related_skills: []
    homepage: https://docs.github.com/en/rest/search
prerequisites:
  commands: [curl]
---

# Repository Discovery

## When to Use

You need to find a GitHub repository but don't know the exact owner or repo name.

Find repositories on GitHub when you don't know the exact owner or repo name. Use the GitHub REST API directly, do not guess usernames, do not use web_search as a substitute for the API, and do not keep trying variations when a search returns nothing.

## Procedure

0. **Check for a local token first.** Anonymous search cannot see private repos, so if the machine holds a GitHub token (`GITHUB_TOKEN` in `~/.hermes/.env` or `~/.env`, or an authenticated `gh`), enumerate everything that token can see before searching anything:

   ```bash
   TOK=$(grep -m1 '^GITHUB_TOKEN=' ~/.hermes/.env | cut -d= -f2-)
   curl -s -H "Authorization: Bearer $TOK" \
     "https://api.github.com/user/repos?per_page=100&affiliation=owner,collaborator,organization_member&sort=updated" \
     | python3 -c "import sys,json;[print(('PRIV' if r['private'] else 'pub '), r['full_name'], '|', r.get('description')) for r in json.load(sys.stdin)]"
   ```

   The authenticated account is the owner, so the repo is on this list whenever it is his own. One call usually ends the search, and it also tells you the real login, which is often nothing like the handle the person uses publicly.

1. **Search repositories.** Query `api.github.com/search/repositories?q=<keywords>&per_page=10` with `curl`. Review the `full_name` and `description` fields of each result.

2. **Search users.** If repository search doesn't surface it, query `api.github.com/search/users?q=<name>&per_page=10` to find the owner, then list that user's repos: `api.github.com/users/<login>/repos?per_page=100`.

3. **Search code.** If still not found, use `api.github.com/search/code?q=<term>` to find repositories containing distinctive terms.

4. **Ask only after authenticated enumeration.** If anonymous searches return nothing AND no local token exists, stop guessing and ask for the username or repo URL. Wrong guesses waste turns and frustrate the user. If a token does exist, a failed anonymous search is not a reason to ask anything: run step 0.

5. **Verify before acting.** Confirm the repository matches before cloning, reading files, or making changes. Check the description, recent activity, and owner.

## Pitfalls

- **Don't guess the owner or repo name.** A wrong guess costs a full turn and erodes trust. If one guess fails, do not try another variation, search or ask.
- **Use the GitHub API, not web_search.** `web_search` returns partial, SEO-optimized results; the API returns structured, complete data. `curl` to `api.github.com` is faster and more reliable than scraping search pages.
- **Three failed approaches is the signal to stop guessing handles, not to ask.** Handle guessing (`phantombyte`, `phantombyte-ai`, `winnybarreca`, and so on) is a dead end: each miss is a full turn and the real login is often unrelated to the public brand. Do authenticated enumeration (step 0) or ask, and never a fourth handle.
- **A 404 on a private repo is not proof it does not exist.** The API returns 404 rather than 403 so it does not leak existence. Authenticate before concluding anything, and do not report a repo as missing based on an anonymous request.
- **A person's GitHub login often differs from their brand, site domain and social handles.** Scraping `github.com` links off their site or dev.to profile can return nothing at all; that is common and does not mean the repos are absent. The token owner's `/user` endpoint gives the real login.

## Example

```bash
curl -s "https://api.github.com/search/repositories?q=hermes+agent+windows&per_page=20" | python3 -c "import sys,json; d=json.load(sys.stdin); [print(r['full_name'], '|', r.get('description')) for r in d.get('items',[])]"
```
