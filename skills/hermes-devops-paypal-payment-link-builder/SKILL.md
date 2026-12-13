---
name: paypal-payment-link-builder
description: Use when Vinny wants a PayPal checkout link built.
version: 1.0.0
author: Vinny Barreca
license: MIT
metadata:
  hermes:
    tags: [paypal, payments, computer-use, offer-pages]
    related_skills: [phantombyte-offer-pages]
---

# PayPal payment link builder

## When to Use

Use when Vinny asks for a PayPal payment link for an offer, a price change on an existing checkout, or a link "like https://www.paypal.com/ncp/payment/XXXX" at a new amount. Not for invoices, subscriptions or refunds.

Build a `https://www.paypal.com/ncp/payment/<CODE>` checkout link in Vinny's PayPal Business account ("Vincent Sativa"), at the price and copy he names.

## What does NOT work (checked, do not retry)

- `browser_exec` / the harness browser cannot sign in to PayPal. `paypal.com/signin` returns "You have been blocked. We couldn't load the security challenge." on a fresh profile too. Bot-blocked at the signin step, not stale cookies.
- `browser_vault save_login` fails from Telegram: `prompt_unavailable`, and `preview_unavailable` for the desktop in-app browser.
- An existing ncp link's amount cannot be changed by URL parameter. The code is a server-side record.
- `paypalme/<handle>/<amount>`, the handle does not exist; legacy `webscr?cmd=_xclick&amount=` returns an empty body.
- `donate/?business=hello@phantom-byte.com` → "organization's account is inactive", so that address is not the live account. Never use it as a business email.

## The route that works: drive his own signed-in Chrome

1. `computer_use action=list_windows` → find the window titled `... - Google Chrome` whose tab is PayPal, note `pid` and `window_id`.
2. `computer_use action=capture mode=som pid=<pid> window_id=<wid>`.
   - Page `Edit`/`Button` nodes carry native bounds. `element=<index>` is the reliable way to click; screenshot-space `coordinate=` is ambiguous (the reported scale swings between 2.6x, 3.3x, 4.7x with page length).
3. Open `https://www.paypal.com/ncp/links/create` via the address bar element (click it, then type the URL).
4. Fill the Product tab:
   - Keep the default radio **Payment link & QR code**.
   - `Edit 'Item name'` → product name.
   - `Edit 'Description (optional)'` → the description copy.
   - `Edit 'Price $'` → digits only. Currency stays USD.
5. Click `Button 'Build It'` (top right). The page becomes `paypal.com/ncp/links/W...` with a green "Your payment solution is ready." banner.
6. Read the code from that URL, it equals the payment link `/ncp/payment/<CODE>`.
7. Verify by loading `https://www.paypal.com/ncp/payment/<CODE>` in `browser_exec` (the signin block does not affect the public checkout page) and print `document.body.innerText`. Confirm: product name, `$<price>.00 USD`, exact description, `Total $<price>.00 USD`.

## Input mechanics that bite

- **Background typing is refused**: "background input is not available for target window class 'Chrome_WidgetWin_1' on this event kind (text_input)". Use `delivery_mode='foreground'` for `type` and `key`; background **clicks** on element indices do work.
- **A background click on a field does not always move DOM focus.** Typing then lands in the previously focused field, this is how price digits got appended to the description. Click each field with `delivery_mode='foreground'` before typing.
- Text fields expose **no value** in the AX tree. Verify with the char counter (`Text '245/2048'`), the live **Preview** panel (`$495.00 USD`), or `ctrl+a`, `ctrl+c` then read the clipboard.
- To replace a field, click it, `ctrl+a`, then type. Without the select the new text merges with the old.
- Foreground delivery restores the previous foreground window; Chrome has been left **minimized** (bounds negative, capture `0x0`, `focus_app` reports no on-screen window). Restore with `ShowWindow(hwnd, 9)` via PowerShell on the `window_id` HWND, then re-capture.
- Element indices are invalidated by `capture mode=vision` (no element tokens). Take `mode=som` or `mode=ax` immediately before any `element=` action.
- The page scrolls between captures; `Build It` can sit at a negative y. Scroll up before clicking it.

## Copy pattern

- Name: the offer name exactly as on the sales page.
- Description: what the buyer gets, the deliverable and turnaround, ending "Email only, no call.", one plain paragraph, under 2048 chars.
- Price: flat number, no comma, no `$`.
- Leave cross-sell, quantity and images off unless he asks.

## After the link exists

Report the link and the fields read back from the live checkout page. Wiring it into the offer page's button is a separate change and needs his word.
