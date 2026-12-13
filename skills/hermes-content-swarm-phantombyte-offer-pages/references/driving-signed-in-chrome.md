# Driving his signed-in Chrome window

Use when a site refuses the automation browser at login, or the only live session is in his desktop Chrome.

## Find the window

1. `computer_use action=list_windows` → take `{app_name:'chrome.exe', pid, window_id}`.
2. Pass that `pid` and `window_id` on every later capture and action; without them the tool targets whatever is frontmost.

## Read the page

- `capture mode='som'` returns the AX tree plus a screenshot. Web content appears as `Edit` / `Button` / `Text` / `Hyperlink` nodes with native bounds, this is how a form field is named (`Edit 'Item name'`, `Edit 'Price $'`, `Button 'Build It'`).
- Input values are NOT in the AX tree. Verify what a field holds from the rendered page: a character counter, a live preview panel, or a cropped `vision_analyze` of that region.

## Click and type

- Click by element index, never by coordinate. The reported screenshot scale changes between captures (seen at 2.63x, 3.32x, 3.5x, 4.69x), so hand-computed pixels land on the wrong control.
- Element indices are per capture. Recapture immediately before each click, or the call fails with `stale_element`.
- Background clicks do set DOM focus on Chromium. Text input has no background route: typing needs `delivery_mode:'foreground'` (SendInput).
- A click that did not move DOM focus sends the typed text into the previously focused field. Read the field back after every type, the wrong destination shows up as text appended to the old field and an unchanged price/label.
- Replace a whole field deterministically: click it, `key keys='ctrl+a'`, `type` the new text, then confirm the character counter equals `len(text)`.

## Recover the window

After a foreground action Chrome can end up minimized: `list_windows` drops it and bounds come back near -32000. Restore with PowerShell, then capture again:

```powershell
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")]public static extern bool ShowWindow(IntPtr h,int n); [DllImport("user32.dll")]public static extern bool SetForegroundWindow(IntPtr h);'
$h=[IntPtr]<window_id>; [W.U]::ShowWindow($h,9); Start-Sleep -Milliseconds 400; [W.U]::SetForegroundWindow($h)
```

## Rules

- Never close his tabs, windows or browser.
- Do not type passwords, card numbers or codes into these pages; a login still has to come from him or the vault.
- Verify the end state on the live URL from an independent session (the automation browser is fine for this once the page is public), the created artifact is only proven by reading it back there.
