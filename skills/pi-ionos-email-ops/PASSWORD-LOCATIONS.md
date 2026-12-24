# IONOS password locations, inventory (2026-12-20)

Everything that stores or reads the `hello@phantom-byte.com` IONOS mailbox
password. Next rotation: change the password in IONOS first, then update every
path below and grep for the old value on all three machines.

Four canonical sources feed the rest:
1. Windows Pi: `C:\Users\<user>\.pi\agent\skills\ionos-email-ops\secrets.json` (`pass`)
2. WSL: `~/.config/phantombyte/mailer.env` (`PHANTOMBYTE_SMTP_PASS`)
3. InstaBox: `/data/home/.hermes/.env` (`EMAIL_PASSWORD`, line 579)
4. Literal copies in skills/scripts below (Windows Hermes, fifi, WSL, Pi, box)

## Windows Pi (`C:\Users\<user>`)
- `.pi\agent\skills\ionos-email-ops\secrets.json`, canonical (`pass`); read by `scripts\ionos_mail.py`, `scripts\ionos_dns.py`, `scripts\verify_forward.py`
- `.pi\agent\skills\ionos-email-ops\SKILL.md`, doc/reference
- `.pi\agent\skills\email-sender\SKILL.md`, SMTP example
- `.pi\agent\skills\email-sender\scripts\imap_readback.py`, `PASSWORD =`
- `.pi\agent\tools-credentials.md`
- `workspace\scripts\ionos-smtp.py`
- `workspace\scripts\multi-attach-send.py`
- `workspace\scripts\send_draft2.py`
- `workspace\scripts\send_ideas_today.py`
- `workspace\scripts\send_multi_attach.py`
- `workspace\scripts\send_sovereign_pdf.py`
- `workspace\scripts\send_sovereign_v2.py`
- `workspace\scripts\_temp_send_outlines.py`
- scratch copies: `.pi\agent\tmp\instabox-telegram\exec-mail.json`, `imap_verify.py`, `skills\email-sender\SKILL.md`; `.pi\agent\tmp\smtp-auth-check.py`

## Windows Hermes (`C:\Users\<user>\AppData\Local\hermes`)
Literal password in:
- `skills\productivity\email-sender\SKILL.md`
- `skills\productivity\email-sender\scripts\imap_readback.py`
- `skills\productivity\document-delivery-formatting\SKILL.md`
- `skills\content-swarm\funnel-page-design\references\smtp-email-sending.md`
- `skills\content-swarm\ironpulse\SKILL.md`
- `skills\content-swarm\ironpulse\references\data-file-social-posts-workflow.md`
- `skills\content-swarm\ironpulse\references\email-attachment-technique.md`
- `skills\user-profile\vinny-profile-extension\SKILL.md`
- `skills\user-profile\vinny-profile-extension\references\ionos-email-access.md`
- `C:\Users\<user>\.hermes\creds\credentials.md`
- (archived, stale: `skills\.archive\larry-weekly-news\SKILL.md`)

## fifi profile (`C:\Users\<user>\AppData\Local\hermes\profiles\fifi`)
Literal password in:
- `skills\productivity\email-sender\SKILL.md`
- `skills\content-swarm\funnel-page-design\references\smtp-email-sending.md`
- `skills\content-swarm\ironpulse\SKILL.md`
- `skills\content-swarm\ironpulse\references\data-file-social-posts-workflow.md`
- `skills\content-swarm\ironpulse\references\email-attachment-technique.md`
- `skills\user-profile\vinny-profile-extension\SKILL.md`
- `skills\user-profile\vinny-profile-extension\references\ionos-email-access.md`
- (archived, stale: `skills\.archive\larry-weekly-news\SKILL.md`)

## WSL Hermes (`~`)
Canonical:
- `.config/phantombyte/mailer.env`, `PHANTOMBYTE_SMTP_PASS`; sourced by the `money_ideas` pipeline
- `.config/himalaya/config.toml`, two entries (`backend.auth.raw`, `message.send.backend.auth.raw`)

Literal copies:
- `.hermes/credentials.md`
- `.hermes/skills/productivity/email-sender/SKILL.md`
- `.hermes/skills/content-swarm/funnel-page-design/references/smtp-email-sending.md`
- `.hermes/skills/content-swarm/ironpulse/references/editorial-workflow.md`
- `.hermes/skills/content-swarm/ironpulse/references/email-attachment-technique.md`
- `.hermes/skills/content-swarm/ironpulse/references/full-report-workflow.md`
- `.hermes/skills/content-swarm/ironpulse/references/cron-and-delivery.md`
- `.hermes/skills/content-swarm/phantom-byte-writing-style/references/dataset-to-outlines-workflow.md`
- `.hermes/scripts/ironpulse_email_2026-09-11.py`
- `.hermes/scripts/send_social_email.py`
- `.hermes/scripts/send_pinterest_email.py`
- `.hermes/workspace/send_ai_news.py`
- `.hermes/workspace/send_ironpulse_email.py`
- `.hermes/workspace/send_fixed_containment.py`
- `.hermes/workspace/send_report_email.py`
- `.hermes/workspace/ironpulse-outputs/send_email_2026-08-30.py`, `send_ironpulse_email.py`, `send_ip_email.py`, `send_ironpulse_email_0826.py`, `send_ip_email_0917.py`
- `.hermes/cron/jobs.json`, cron job `8b80ce7b9da9` ("IronPulse 11am") embeds the literal password in its prompt

Environmental consumers (no literal; read `PHANTOMBYTE_SMTP_PASS` / `IONOS_MAIL_PASS` from the env, so they pick up `mailer.env`):
`~/money_ideas/`: `outreach.py`, `schedule_drafts.py`, `stage_drafts.py`, `harvest_bounces.py`, `reply_lists.py`, `build_lead_groups.py`, `check_verifier.py`, `click_tokens.py`, `test_outreach.py`

## InstaBox (`freemachine`, `/data/home`, user `user`)
- `/data/home/.hermes/.env`, `EMAIL_PASSWORD=` (line 579; box Hermes email-sender reads it). Note: file has two IONOS blocks, line 570 empty, line 579 set.
- `/data/home/.pi/agent/skills/email-sender/SKILL.md`, literal
- `/data/workspace/send_email_instabox_test.py`, literal
- `/data/home/.hermes/skills/productivity/email-sender/SKILL.md`, `scripts/verify_delivery.py`, `scripts/verify_recent_headers.py`, reference `PHANTOMBYTE_SMTP_PASS` env var only (no literal)
- `/data/workspace/revenue-path-rescue/code/config/sender.json`, points at WSL `mailer.env` / `PHANTOMBYTE_SMTP_PASS` (no literal)

## Stale/backup copies (old password, not live configs)
- `C:\Users\<user>\.pi\agent\skills\ionos-email-ops\secrets.json.bak-20261120-stalepass`
- `C:\Users\<user>\workspace\ionos-email-ops-backup\skills\ionos-email-ops\secrets.json`
- `C:\Users\<user>\workspace\pi-agent-backup\skills\email-sender\SKILL.md`, `scripts\imap_readback.py`
- `C:\Users\<user>\AppData\Local\hermes\.curator_backups\blobs\*`, `profiles\fifi\.curator_backups\blobs\*`, `.curator_backups` on WSL
- `C:\Users\<user>\workspace\AGENTS.md` (historical note)
- `~/.config/phantombyte/mailer.env.bak-20261114-222602`
- `~/money_ideas/*.bak*`, `.backups/`
- `/data/home/.hermes/state-snapshots/20261220-000738-pre-update/.env`
- `state/rich_sent_index.json`, cron `output/` logs, `gateway-run.log` (historical transcript copies)

## Next rotation checklist
1. Change password at IONOS.
2. Update the four canonical sources (Pi `secrets.json`, WSL `mailer.env`, box `.hermes/.env`, and the literal skill/script copies above + `.hermes/creds/credentials.md` + cron job `8b80ce7b9da9` prompt).
3. Sweep all three machines for the old literal:
   - Windows: `grep -rIl --exclude-dir=node_modules --exclude-dir=sessions --exclude-dir=cache --exclude-dir=logs --exclude-dir=output --exclude-dir=backups --exclude-dir=.curator_backups --exclude-dir=.git "<old>" .pi AppData/Local/hermes .hermes workspace`
   - WSL: same grep over `~/.hermes ~/money_ideas ~/.config`
   - InstaBox: same grep over `/data/home/.hermes /data/home/.pi /data/workspace /data/home/.config` (exclude `cron/output`, `logs`, `state-snapshots`)
4. Verify: IMAP login from Windows, WSL, and the box; SMTP login from Windows and WSL (box port 587 is blocked; IMAP only).
