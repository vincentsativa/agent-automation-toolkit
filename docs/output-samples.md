# Output samples

The four places the mostly automated publishing pipeline writes to, and the file in this
repository that produces each one. The agents draft and post; the big decisions are the
human's. Paths are relative to the repository root.

- [articles.phantom-byte.com](https://articles.phantom-byte.com) - published articles, the
  agent system's primary output. The HTML is written by the Hermes content swarm
  (`skills/hermes-content-swarm-phantombyte-publishing/SKILL.md`) and deployed by the Windows
  Pi agent with `skills/pi-publish-article/SKILL.md`, which also maintains `sitemap.xml`,
  `rss.xml` and `llms.txt`.
- [dev.to/phantom-byte](https://dev.to/phantom-byte) - tutorials and scripts being developed
  further. Drafted and posted by `skills/hermes-content-swarm-devto-article-generator/SKILL.md`,
  with link selection by `skills/fifi-phantombyte-devto-link-picker/SKILL.md`.
- [pinterest.com/PhantomByteAI/pins](https://www.pinterest.com/PhantomByteAI/pins/) - visual
  distribution output, scripts under active work. Pin writing comes from
  `skills/hermes-content-swarm-phantombyte-distribution/SKILL.md` run by the `DAILY Pinterest
  Posts 5:45PM` job in `crons/hermes-cron-jobs.json`, and the board upkeep is deterministic:
  `scripts/hermes/pinterest_dedup.py`,
  `scripts/hermes/pinterest_prune.py`, `scripts/hermes/pinterest_performance.py` and
  `scripts/hermes/pinterest_trends.py`.
- [phantom-byte.com/about.html](https://phantom-byte.com/about.html) - the skills and approach
  behind this system. Built and deployed by the Windows Pi agent from
  `skills/pi-phantom-byte-site/SKILL.md`.
