# Off-Site Syndication of PhantomByte Articles

Whether and how to republish a PhantomByte original on a third-party platform
(Medium, HackerNoon, Hashnode, Dev.to) without cannibalizing the original. This
is the distribution question that precedes outreach: decide it before pitching
syndication platforms as link targets, because most of them do not pass equity.

## Verdicts to reuse instead of re-litigating

- **Medium is not a backlink play.** Its outbound links carry `rel="nofollow"`
  on the rendered article page, verified live on a large publication. It passes
  zero link equity, so it never belongs in a link-equity tier.
- **Medium is a marginal AI-citation play.** It is high-authority and
  frequently crawled, so it feeds retrieval pipelines AI answer engines quote.
  The effect is real but modest, and it stacks on top of the original rather
  than replacing it.
- **Medium is a weak traffic play.** Platform-native distribution only happens
  for content published inside Medium publications, and imported stories that
  carry a canonical are explicitly ineligible for those publications. The
  setting that protects the original forfeits the reach.
- **Net answer for a small team with a publishing cadence to protect: no.**
  Syndication pays in volume and consistency on the platform itself. Twenty
  imports and a stop yields near nothing, while the hours spent rewriting came
  out of the next original. Recommend a small evergreen pilot, never a standing
  program.

## The mechanics that decide whether it helps or damages you

1. **Own the canonical.** Third-party copies without a canonical pointing home
   usually outrank the original, because those domains are far stronger. That is
   not a duplicate-content penalty; it is a ranking contest the original loses.
   With the canonical set, engagement routes home.
2. **Publish the original first, and let it be indexed before syndicating.**
   Publishing on the platform first makes the platform copy the original, and a
   canonical added afterwards is a much weaker correction. This ordering is the
   single most important rule.
3. **A rewritten full article is not a canonical-safe duplicate.** If the
   syndicated version is genuinely rewritten rather than reproduced, the
   canonical does not cleanly apply and the two pieces compete directly. An
   excerpt or teaser linking to the full original carries lower risk.

## Platform handling

| Platform | Canonical support | Outbound links |
|---|---|---|
| Medium | Import tool sets canonical to the source URL automatically; editable in story settings | nofollow (verified) |
| Dev.to | `canonical_url` in front matter | community links often ugc/nofollow |
| Hashnode | republishing field in draft settings; RSS importer sets it | community links often ugc/nofollow |
| HackerNoon | none reliable | reported dofollow, unverified |

LinkedIn long-form articles support no canonical at all, so they claim authorship
of the work. Share a link instead.

## Pilot shape when a test is warranted

Pick a small set of the strongest evergreen originals. Publish on PhantomByte
first and confirm indexing. Import with canonical. Measure three things over
about eight weeks: whether the original holds its rankings, whether the platform
sends referral traffic, and whether AI engines start citing PhantomByte for the
category prompts. Expand only if citations move.

## Prerequisite that gates the whole idea

If the originals are not indexing or ranking yet, syndication is premature,
because there is no established original for a canonical to protect. Check the
originals first and say so rather than proceeding.

## Pitfall

Do not source the dofollow question from SEO blogs. They contradict each other
and their advice ages badly. Resolve it from the live `rel` attribute, and where
the article HTML is JavaScript-rendered and returns no anchors to a static
fetch, state the rel as unverified rather than repeating a claim.
