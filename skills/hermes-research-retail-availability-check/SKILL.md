---
name: retail-availability-check
description: Use when asked where to buy a product now or its ship date.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [shopping, stock, retail, availability]
    related_skills: [scrapling-or-death, research-source-standards]
---

# Retail Availability Check

## When to Use

- He asks where to buy a specific product or configuration, or whether a store has it in stock.
- He names a ship date he is trying to beat ("not March", "before the weekend").
- He is comparing a maker's lead time against resellers and the secondary market.

When Vinny asks where to buy something now, or whether a configuration ships before a date he names, the deliverable is a stock audit: what is in stock at which seller today, at what price, and what has no stock. The manufacturer's quote is the baseline he is already looking at; the value you add is finding the seller that beats it.

## Procedure

1. **Pin the exact configuration first.** A shorthand like "Mac Studio 256" means the memory tier; list every matching SKU (chip core count, RAM, SSD) because each is a separate SKU with its own stock and price. Record the manufacturer's list price so markups are visible.
2. **Get the manufacturer's ship estimate** (that is the "March" he is trying to beat). Manufacturer buy pages render the estimate in JS, so confirm it via search results or a shipping-time tracker and label it as the maker's quote.
3. **Read the status line off each reseller's live listing page.** Fetch the category page that lists all configurations in one call, then open individual SKUs only where status is ambiguous. Status strings to look for: `In Stock`, `Coming Soon`, `New Item - Coming Soon`, `Temporarily Out of Stock`, `Expected availability: <date>`, `Free Delivery: <date>`. Per-store fetch routing is in `scrapling-or-death` ("Retail and shopping sites").
4. **Check the secondary market for immediate stock.** eBay new-only search sorted lowest price first (`LH_ItemCondition=1000&_sop=15`); Amazon third-party offers. "New sealed" listings ship now at a markup. State the markup against list price, in dollars, not as a percentage.
5. **Check same-memory alternatives that ship now.** Previous-generation model at a reseller with the same RAM/SSD, Apple refurbished (often empty for high-memory CTO builds), and any configuration whose reseller date is earlier than the manufacturer's.
6. **Answer as a short list**: the buy-now option with URL and price and the status evidence, then the runner-up with its tradeoff (markup, previous gen, different SSD), then one line naming what has no stock so he does not re-check it himself. Do not end on a menu of choices.

## Pitfalls

- **Spoof marketplace domains carry fake "In Stock" snippets.** Search results surface lookalike hosts with the real retailer's name plus an extra suffix and a below-list price. Verify the host is the retailer's real domain before citing a stock status.
- **Deal aggregators cache stock status for weeks.** A price-history site can show "In Stock" for a config the retailer's own page lists as "New Item - Coming Soon". Aggregators are discovery leads only; status comes from the retailer's live listing.
- **One chip family is not one stock status.** The same M-series Ultra in 256GB can be `Coming Soon` at 1TB, `Temporarily Out of Stock` at 4TB and `Expected availability` mid-Feb at 8TB. Report per SKU, never per family.
- **Search results are loose matches.** eBay/Amazon queries for a memory tier return other RAM sizes, other SSD sizes, and unrelated products. Match RAM, SSD and core count against the listing before repeating it.
- **A previous-gen in-stock machine is a real answer.** When the current chip is allocation-blocked everywhere, the older chip at the same memory tier in stock today is the buy; name the tradeoff in one clause rather than presenting it as a compromise.
- **Do not offer pickup or refurb unless the page shows the exact config.** Retail stores and refurbished listings rarely carry CTO high-memory builds.
