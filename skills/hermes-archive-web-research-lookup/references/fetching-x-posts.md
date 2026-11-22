# Fetching X / Twitter posts without login

Use when the user points you at an X post (or you need its text/media and the browser is login-walled).

## Endpoint (no auth, returns full JSON)

```
https://api.fxtwitter.com/<screen_name>/status/<tweet_id>
```

Example: `https://api.fxtwitter.com/NousResearch/status/2074878754485043333`

Returns a JSON object with:
- `tweet.text`, post body (may truncate t.co links)
- `tweet.raw_text`, body with links expanded to display + original URLs in `facets`
- `author`, screen_name, verified status, follower count
- `media.all[]`, for video: `url` (direct mp4, e.g. `video.twimg.com/amplify_video/.../vid/avc1/720x720/....mp4?tag=28`), `thumbnail_url`, `duration`. For images: `url`.
- `tweet.views`, `tweet.likes`, `replies`, `retweets`, engagement counts (useful to confirm it is a real, substantial post, not a typo'd ID)

Fetch with curl and a desktop UA; the JSON is plain (no API key):

```bash
curl -s --max-time 25 "https://api.fxtwitter.com/NousResearch/status/2074878754485043333" | head -c 4000
```

To download the actual video file, use the `media.all[].url` and a browser UA:

```bash
curl -s --max-time 30 -A "Mozilla/5.0" \
  "https://video.twimg.com/amplify_video/<id>/vid/avc1/720x720/<hash>.mp4?tag=28" -o clip.mp4
```

## What does NOT work

- `api.fxtwitter.com/.../replies` and `/i/api/graphql/.../TweetDetail`, echoed the root tweet, not the reply thread. Do not rely on these for conversation scraping.
- `cdn.syndication.twimg.com/tweet-result?id=...`, returned `{}` in testing.
- Browser `browser_navigate` to the X URL shows the post text + media while logged out, but **replies will not expand without login**. Use fxtwitter for the post itself.
- Google Search and DuckDuckGo HTML both bot-block from this host (captcha / "abuse" 403). Do not loop on them.

## Key sourcing lesson (from a 2026-07 session)

A Nous Research X post announced "Hermes Agent is now in the Cloud" and said setup happens "all from Nous Portal." The feature's pricing and deploy UI live at **`portal.nousresearch.com/cloud`**, NOT on the Hermes docs site (`hermes-agent.nousresearch.com/docs`), which only documents the open-source, self-hosted agent.

Rule of thumb: a project's `docs.*` site describes how to run the software yourself. The vendor's product/portal site (`portal.*`, `cloud.*`, `app.*`) is where hosted/managed offerings and their pricing live. When a post names a platform, check that platform's own site first, don't assume the docs cover it.
