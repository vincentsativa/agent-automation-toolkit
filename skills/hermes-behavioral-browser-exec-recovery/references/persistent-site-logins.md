# Persistent Site Logins in the Automation Chrome

How to give the agent a durable, authenticated session on a site the user owns,
using the dedicated automation profile at `$LOCALAPPDATA/chrome-kw`.

Core fact: the automation profile is a normal Chrome profile stored on disk.
Cookies and localStorage persist there exactly as in any Chrome profile. Once
the user signs in once, every future `browser_exec` session that launches with
the same `--user-data-dir` starts authenticated, with no credential handling by
the agent.

## Verification recipe (run both, do not skip the restart)

1. Confirm the profile directory exists before promising anything:

   ```bash
   ls -d "$LOCALAPPDATA/chrome-kw"
   ls -d "$LOCALAPPDATA/Google/Chrome/User Data"   # the everyday profile, separate
   ```

2. Confirm the signed-out state first, so the signed-in state means something.
   Navigate to an account-only URL and read the DOM; a sign-in page lists OAuth
   buttons and "No account? Create one".

3. After the user signs in, re-read an authenticated page and capture the
   account identity from it: the profile handle from a sidebar link
   (`a[href^="/@"]`) and the email from the settings page. Record the handle in
   your reply so the user can confirm it is the right account.

4. Persistence probe: run the kill script, confirm `remaining: 0` and
   `port 9223 dead`, relaunch the same `--user-data-dir`, then re-read the
   authenticated page. If it still shows the account sidebar, the login is
   durable. If it bounces to sign-in, the cookies did not flush, which is the
   signal that the kill happened before Chrome wrote them; sign in again and
   close the window normally before killing.

## Medium specifics

- Account-only pages: `https://medium.com/me/stats` (Stories and Audience
  sidebar) and `https://medium.com/me/settings` (account, profile, publishing,
  membership, security).
- Signed out, `/me/*` redirects to `https://medium.com/m/signin` and the body
  reads "Welcome back." followed by the OAuth button list.
- Signed in, `document.title` on the stats page is the user's own tab title and
  `location.href` is `https://medium.com/me/stats?publishedAt=DESC`.
- The profile handle and the sign-in email are readable from
  `https://medium.com/me/settings` as plain text, so the account can be
  confirmed without any credential exchange.
- Medium sign-in offers Google, LinkedIn, Facebook, Apple, X, and email. Only
  the email path is vaultable.

## Scope boundary

This is about the user signing himself in once in the automation window. It is
not a mechanism for extracting a password from his everyday browser, and no such
mechanism should be invented or attempted.
