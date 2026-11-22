# WSL Recovery Reproduction, ghostwriter-terminal (June 13, 2026)

## The scenario

User asked to use skill `ghostwriter-terminal`. Skill not found. User demanded investigation: when was it deleted, what else was deleted, restore from GitHub backup.

## Investigation steps

1. **Checked current skills**: `ls ~/AppData/Local/hermes/skills/`, 27 top-level categories, no `ghostwriter-terminal`
2. **Cloned backup repo**: `git clone https://github.com/vincentsativa/windows-hermes-backup.git`, single commit from June 11, 2026
3. **Compared current vs backup**: `find` on both sides, identical. `ghostwriter-terminal` was never in the backup.
4. **Checked git history for deletions**: `git log --diff-filter=D`, empty. The backup is a point-in-time snapshot, not continuous history.
5. **Session search**: Found `ghostwriter-terminal` was copied from WSL to Windows on June 9, 2026 (session `20260609_164017_149ace`). It was used successfully on June 11 (session `20260611_180923_718b248a`). Deleted sometime between June 9-11 before the backup ran.
6. **Checked WSL**: `wsl bash -c "ls ~/.hermes/skills/ghostwriter-terminal/"`, skill still present with SKILL.md + 4 reference files.
7. **Restored**: `cp` from WSL `/mnt/c/...` paths to Windows `~/AppData/Local/hermes/skills/ghostwriter-terminal/`.

## Key findings

- The GitHub backup is a **single point-in-time snapshot**, not continuous history. Skills deleted between backup runs leave no trace.
- `.archive/` contains archived skills (plan, dogfood, findmy, etc.), those are recoverable. `ghostwriter-terminal` was straight-up deleted, not archived.
- WSL Hermes at `~/.hermes/` is a viable secondary recovery source for skills that were created on WSL first.

## Commands used

```bash
# Clone backup
git clone https://github.com/vincentsativa/windows-hermes-backup.git /c/Users/<user>/AppData/Local/Temp/hermes-restore

# Compare skills
find "/c/Users/<user>/AppData/Local/hermes/skills/" -name "SKILL.md" -maxdepth 3 -not -path "*/.archive/*" | sed 's|.*/skills/||' | sort
find "/c/Users/<user>/AppData/Local/Temp/hermes-restore/skills/" -name "SKILL.md" -maxdepth 3 | sed 's|.*/skills/||' | sort

# Check WSL
wsl bash -c "ls ~/.hermes/skills/ghostwriter-terminal/"
wsl bash -c "cat ~/.hermes/skills/ghostwriter-terminal/SKILL.md"

# Restore
mkdir -p "/c/Users/<user>/AppData/Local/hermes/skills/ghostwriter-terminal/references"
wsl bash -c "cp ~/.hermes/skills/ghostwriter-terminal/SKILL.md .../<user>/AppData/Local/hermes/skills/ghostwriter-terminal/SKILL.md"
wsl bash -c "cp ~/.hermes/skills/ghostwriter-terminal/references/*.md .../<user>/AppData/Local/hermes/skills/ghostwriter-terminal/references/"
```
