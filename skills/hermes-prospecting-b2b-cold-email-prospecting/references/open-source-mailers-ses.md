# Open-Source Mailers and SES Delivery Notes

Class-level reference for self-hosted campaign apps and deliverability paths.

## Self-hosted campaign apps

* listmonk, Go + Vue single binary, AGPLv3. Newsletter and transactional email, SQL segmentation, HTTP API, rate limiting, queueing. Proven at millions of subscribers. You bring your own SMTP relay.
* phpList, PHP, AGPLv3, long-lived. Web UI + CLI, scheduled sends, CSV import/export, bounce processing. Proven for recurring newsletters.
* Keila, Plunk, Mautic, campaign app layer you can self-host. Plunk requires AWS SES.

## Mail server / MTA if you own delivery

* Postal, open-source MTA with UI, actively maintained. Handles outbound, bounces, click tracking. Self-host on VPS.
* BillionMail, full mail server stack (Postfix, Dovecot, rspamd) plus campaign layer, Docker Compose, AGPLv3. You own DNS, DKIM, SPF, DMARC, IP warmup.
* KumoMTA, high-performance MTA for scale, more complex setup.

## Deliverability reality

Cloud providers block outbound port 25. Running your own IP reputation is a full-time job. Most operators self-host the campaign app and rent deliverability.

## AWS SES path

* Pay-as-you-go, no upfront commitment.
* A la carte rate $0.10 per 1,000 emails. Essentials plan new accounts default to $0.16 per 1,000 for first 10M, then $0.14, then $0.11.
* New accounts get $200 AWS Free Tier credit for six months.
* Cold outreach allowed with consent, physical address, one-click unsubscribe, low complaint rate.
* Requires dedicated sending domain with SPF, DKIM, DMARC, warmup slowly.

## Practical pattern for scrap-send-collect-sell

Use listmonk or phpList for list management and segmentation, point SMTP to SES. Keep IONOS for transactional/support mail, use a second domain for bulk outreach. Warm domain slowly, start with engaged contacts, ramp ~50% per day.

## Pitfalls

* IP reputation kills more sends than software.
* Consumer mail providers throttle for bulk patterns even within hourly caps.
* SES monitors complaint rate; keep under 0.1%.
* Cold outreach needs legitimate interest basis, clear value, one-and-done is safer.
