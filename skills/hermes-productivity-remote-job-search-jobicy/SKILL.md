---
name: remote-job-search-jobicy
description: Use when Vinny asks for live remote jobs or a jobs report.
version: 2.0.1
metadata:
  hermes:
    tags: [jobs, job-boards, greenhouse, ashby, report]
    related_skills: [email-sender]
author: Vinny Barreca III
license: MIT
---

# Remote Job Search and Verified Jobs Report

## When to Use
Vinny asks for live remote jobs matching his resume: some part-time or 1099, some full-time with a pay floor, ending in a text report emailed to him.

## Hard rules
- **Jobicy is the primary pool, so the report must contain Jobicy-sourced roles. Zero Jobicy entries means the search failed, even if the list looks good. Before sending, count the lines sourced from Jobicy; if the count is zero, the pay filter threw the pool away and the report is not ready.**
- **Never filter the Jobicy dump on `annualSalaryMin` / `annualSalaryMax`: those fields are empty on essentially every posting, so a `>= floor` salary test silently returns zero candidates out of 1,400. Filter Jobicy on title plus `jobGeo` only, then read pay from the employer ATS for each finalist.**
- **Every role in the report carries its own direct apply link, printed as a separate `APPLY:` line under the posting details. A role with no link is not allowed on the list, not even in a tier summary, not even when its pay and live status are solid.** He has torn up two reports over this: a job without a clickable apply URL is treated as a fabricated listing, so the link is the deliverable, not an extra. Check the finished file line by line and count `APPLY:` lines against role count before sending; if they disagree, fix it before he sees it. Link only to pages that returned HTTP 200 in the same session.
- Link to the employer's own apply endpoint (Greenhouse/Ashby/Lever/Breezy/Manatal/Scholars/career-page) whenever one exists; use the aggregator detail page only when it is genuinely the only application path, and say so on the line.
- US remote only for full-time roles. Keep `jobGeo`/location only when it says USA, United States, US remote, anywhere, North America or Americas; reject any posting that names a non-US country, a US state city hybrid, or EMEA/APAC/LATAM. Hybrid and onsite roles are killed even at high pay: remote is the requirement, not the preference.
- Every role in the final ten carries employer-side proof of live status AND a published pay figure quoted verbatim from the employer page or ATS description. Aggregator-only listings and postings with no published range do not make the ten; they go in "Killed during verification" with the reason.
- Never invent or estimate pay. If a contractor role publishes no rate, the line says "rate not published, ask on application".
- Five Tier 2 full-time US-remote roles at $90k+, five Tier 1 part-time or 1099 roles with hourly, monthly or per-task rates. Layout per `templates/report-layout.txt`.
- Deliver as a .txt attachment through the `email-sender` skill. Never paste the report into chat.
- No em dashes anywhere in the report.

## Procedure
1. `skill_view(name='remote-job-search-jobicy', file_path='references/resume.md')` first: target titles, keywords, pay floor.
2. Pull all of Jobicy: loop `https://jobicy.com/api/v2/remote-jobs?count=50`, reading `nextCursor` and `hasMore` from each response body and dumping raw JSON to disk. Expect roughly 1,400 postings over about 30 pages. The legacy `cursor=<job id>` parameter returns HTTP 400.
3. Add WeWorkRemotely's RSS (`https://weworkremotely.com/remote-jobs.rss`) and RemoteOK (`https://remoteok.com/api`, UA `Mozilla/5.0`). Do not count on Remotive: its public API answers with about twelve postings regardless of limit or category. Himalayas blocks this host.
4. Filter in two passes over the dump: broad geo plus keyword into a candidates JSON, then a title-only strong-match pass (`automation`, `AI operations`, `agentic`, `forward deployed`, `growth engineer`, `marketing engineer`, `SEO`, `LLM`, `prompt`, `solutions architect`, `developer experience`). Print counts plus at most 20 sample rows.
5. Pay-verify each finalist at the employer: Greenhouse board API then single-job endpoint, Ashby posting API, otherwise the company career page through scrapling. Endpoints, parsing and the pay regex are in `references/ats-verification.md`.
6. Keep only roles whose description carries a range that clears the floor. Build Tier 1 from WeWorkRemotely contractor and freelance posts, Alignerr, Mercor, micro1 and similar marketplaces, harvesting individual job links rather than stripping index-page text.
6b. Resolve an apply URL for every keeper and HTTP-check it (expect 200) in the same run. Recipe per source in `references/ats-verification.md` under "Locating the employer apply URL": WWR RSS item `EXT` links, the detail page's outbound `EXT` hrefs, Greenhouse/Ashby canonical URLs from the API, then the ATS token guessed from the company name. A WWR detail page whose Apply control is JS-only yields nothing in the HTML: fall back to the RSS outbound link or the employer board, never to a bare company homepage.
6c. Cross-check the posting's location against the employer ATS and quote the ATS wording. Aggregator region labels ("Anywhere in the World", "North America Only") drift from the requisition, which may say Remote (US) or list a non-US country with local-currency pay; when they disagree, the ATS wins and the report line says what the ATS says, with the pay currency as listed.
7. Write the report to `/data/workspace/<NAME> REPORT - <MONTH DD YYYY>.txt`, spellcheck it, then send through `email-sender` with the file attached and a short body listing both tiers.
8. Verify delivery before claiming success: IMAP-login, fetch the message by Subject from INBOX and then Spam, print Date, To and attachment filename.

## Pitfalls
- The Tier 1 half of the list is where links get dropped: those roles come from aggregator feeds and marketplaces, so the habit of "title, pay, region, verification note" produces entries with no URL. Harvest the link in the same pass that harvests the pay, and never write a Tier 1 entry until its URL is in hand.
- An aggregator's region and pay labels are marketing copy. Open the employer requisition and quote its location and currency; a "North America Only, rate unpublished" feed entry turned out to be a Mexico remote seat at 480,000 MXN/year, and an "Anywhere in the World" entry was Remote (US) on Greenhouse.
- WeWorkRemotely apply buttons are JS-rendered, so the detail page HTML has no apply href; the RSS `<item>` block usually carries the outbound link in its description as an `EXT` URL, and that is the fastest route to the real endpoint.
- Jobicy listings carry no salary field in the API payload; the `annualSalaryMin`/`annualSalaryMax` keys come back null even for roles that publish ranges, so an API-side pay filter wipes out the entire 1,400-job pool. Filter on title and `jobGeo`, then take pay from the Greenhouse/Ashby record or the description's dollar amounts.
- A live aggregator page proves almost nothing. Confirm the employer board still resolves the job id, and quote that endpoint's `updated_at` as the verification evidence.
- The same company can honestly supply two of five, but prefer function diversity (growth, platform, forward-deployed, SEO) over a single board's near-duplicates.
- Board sweeps produce more output than the terminal returns. Fetch with a thread pool, write matches to JSON, print counts and a short sample: long dumps get truncated and the result set is lost.
- Contractor marketplaces render their job lists in JS. Harvest `/jobs/<uuid>` anchors from the index and open the individual pages for pay and requirements.
- Spellcheck with pyspellchecker over `[A-Za-z][A-Za-z']+` tokens; every remaining unknown should be a proper noun, an ATS host, a state code or a URL fragment.
- The killed section is part of the deliverable, not an apology: name the role, the money and the exact reason it failed (closed, hybrid, no published pay, unverifiable employer page).
