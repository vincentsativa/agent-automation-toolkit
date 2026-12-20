---
name: linkedin-post-schedule
description: Use when scheduling a LinkedIn post from a text file.
version: 1.0.0
author: Vinny Barreca
license: private
tags: [linkedin, scheduling, comet, computer-use]
related_skills: [phantombyte-publishing]
toolsets: [computer_use, terminal, file]
---

# Schedule a LinkedIn post from a text file

## When to Use

Vinny says to upload, post, or schedule a written post to LinkedIn ("upload this post to linkedin", "schedule it for 9am tomorrow", "post this on LinkedIn") and gives a text file path, or asks you to look at or match the format of his previous LinkedIn posts.

Vinny's LinkedIn session is signed in only in Comet (Perplexity's Chromium browser at `C:\Users\<user>\AppData\Local\Perplexity\Comet\Application\comet.exe`), not in Chrome. Chrome's Default profile has no `li_at` cookie (checked Dec 19 2026), and a launched Chrome cannot use Comet's profile while Comet runs (profile lock; Chrome 136+ also refuses `--remote-debugging-port` on the default user-data-dir). Drive the Comet window with `computer_use`.

## Steps

1. **Read the post file** (e.g. `C:\Users\<user>\Downloads\post-revised-2-final.txt`) with `read_file` and confirm spacing: paragraphs on one line, blank line between every paragraph, list items as `1. ` or `- `, hashtags on the last line. Check length with Python (`len(text)`); a 4,320-char post was accepted and scheduled by LinkedIn on Dec 19 2026 (no 3,000-char block), so do not pre-trim.

2. **Open the feed in Comet in its own window:** run `"/c/Users/<USER>/AppData/Local/Perplexity/Comet/Application/comet.exe" --new-window "https://www.linkedin.com/feed/"` via terminal. The `--new-window` flag opens a separate Comet window with a single tab (verified Dec 19 2026), so Vinny's own window, tabs and active Gemini notebook are never touched. The command prints `Opening in existing browser session.` and returns at once; wait 5-6 s, then make the first `computer_use` call (capture) so the new window is the active target.

3. **Open the composer:** `computer_use` `action='capture', app='comet.exe', mode='ax'`, then `action='click', app='comet.exe', element=<index of 'Start a post'>`. Background synthetic element clicks work and do not need foreground. Modal title in the AX tree is `Window 'Ad Options'` with Edit `Share your thoughts ...`.

4. **Paste the body (plain text):** save the current clipboard first (`Get-Clipboard -Raw | Out-File -Encoding utf8 <scratch>\clipboard_backup.txt`), then `Get-Content -Raw -Encoding utf8 '<post file>' | Set-Clipboard` and confirm `(Get-Clipboard -Raw).Length`. Click the composer's Edit element (index from the latest AX capture), then send `action='key', delivery_mode='foreground', keys='ctrl+v'`. Re-capture AX and confirm the paragraph text nodes are present.

4b. **Fix the formatting LinkedIn strips (paste lands as a wall of text):** a plain-text Ctrl+V into the LinkedIn composer drops every blank line and all bold, so paragraphs run together and headings are plain. The corrected format Vinny uses on his scheduled Anthropic post (verified Dec 19 2026 by copying the editor back out as HTML) is: one empty line between every paragraph block (in the editor that is an extra Enter, so the HTML has a separate `<p></p>` between blocks; plain-text copy of the corrected post shows `\n\n\n\n` between blocks), headings bold, and the four numbered test items fully bold including the `1.` prefix. Bolded there: Key Takeaways, What Anthropic Is Blocking, The Compute Multiplier, Why Serving-Layer Controls Change Evals, The Benchmark Refusal Rate, Four Tests for Your Stack, and the 1.-4. items. Not bold: the title line, The Counter-Argument, The MITNC-1.0 Counter-Move, the `- ` bullets, the closing question, the hashtags. Apply bold with Ctrl+B after selecting the line or the Bold (B) button; add the empty line with Enter at the end of each block. He also split the first paragraph into two (`...exempt its own research.` then a new paragraph `Starting with its next Opus model, ...`). Confirm the fix by Ctrl+A, Ctrl+C in the editor, then reading the clipboard HTML: `<strong` count equals the bolded blocks and each block is separated by a blank `<p...></p>`.

5. **Set the schedule:** in the same AX capture find the `Hyperlink 'Scheduled'` in the composer footer (the clock) and click it by element index. The dialog has `Edit 'Date*'`, `Edit 'Time*'`, helper text `Posting at ...` and a `Button 'Confirm'`. Click the Date element, send `ctrl+a` (foreground) then `type` text `MM/DD/YYYY` (e.g. `12/20/2026`). Click the Time element, `ctrl+a`, then type `9:00 AM`. Note: the Date edit shows `12/20/2026` immediately but the helper line only refreshes after the time is valid; read the helper line to confirm it says `Posting at Sun, Dec 20, 9:00 AM`. Click `Confirm`.

6. **Publish the schedule:** back on the composer the footer now reads `Posting at Sun, Dec 20, 9:00 AM` with an `Edit` link and the primary button is now `Button 'Schedule'`. Capture AX again (a vision capture in between invalidates element tokens) and click the `Schedule` button by element index.

7. **Verify, do not assume:** capture AX and look for toast `Post scheduled.` with `Hyperlink 'View scheduled posts'`. Click that link, then capture and read the dialog: it shows tab `Scheduled (1)`, `Posting Sun, Dec 20, 2026 at 9:00 AM`, and the first lines of the post. That is the proof the time and text landed.

8. **Tidy up:** send `escape` (foreground) to close the dialog, then `ctrl+shift+w` (foreground) to close the whole Comet window you opened with `--new-window` (its window title is `(15) Feed | LinkedIn - Comet`). Confirm Vinny's own window is still there (title `LinkedIn Article Edits - Google Gemini - Comet`). Restore his clipboard from the backup file and delete the backup from scratch.

## Pitfalls (learned the hard way)

- Element indices are only valid from the latest AX capture. Any `capture mode='vision'` (or `vision_analyze`) wipes the tokens; the next element click fails with `stale_element` and needs a fresh AX capture.
- Keys (`ctrl+v`, `ctrl+a`, `escape`, `ctrl+w`), `type` and `scroll` on the Comet window fail in background delivery on class `Chrome_WidgetWin_1`; always pass `delivery_mode='foreground'` for those. That briefly fronts Comet and restores focus afterwards.
- Do not clean up tabs with coordinate-based middle-clicks on the tab strip, and never work in Vinny's own Comet window. One mis-clicked pixel closed his Gemini tab instead of the target tab; `ctrl+shift+t` reopened it (twice, once per closed tab). With `--new-window` you get a window of your own: close it with `ctrl+shift+w`, not `ctrl+w`, and never touch his tabs.
- Never type a password or use chat for credentials; this flow only touches an already signed-in Comet window.
- A plain-text paste does NOT keep the file's blank lines: LinkedIn joins the paragraphs into a wall of text and drops bold. The paste must be followed by the step 4b fixes (empty line between blocks, bold headings with Ctrl+B) before scheduling, then verified through the clipboard HTML.
- Editing an already-scheduled post: Start a post -> Scheduled (1) -> Edit post. Escaping the editor raises a 'Discard changes' dialog; the server copy keeps its edits (verified by reopening and seeing the split paragraph again). After the dialog closes the toast reads 'Post schedule updated.'
- LinkedIn's editor marks itself dirty on open, so Escaping out of an unmodified edit still prompts 'Discard changes'. 'Discard changes' only drops the unsaved editor state, not the saved scheduled post.
- Comet's LinkedIn feed window title starts `(15) Feed | LinkedIn`; the profile activity URL is `https://www.linkedin.com/in/vinny-barreca-12b3ba23/recent-activity/all/` if you need to check formatting of earlier posts.
