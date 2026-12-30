# Folder Obsidianizer (`obsidianizer folders`)

Creates "live" Markdown project cards for any folder: every folder gets a
`<folder name>.md` card that looks like a small local GitHub repository
(header, navigation, subfolder table, file table, project card, gallery,
AI review, embedded working notes).

Two templates, **the same structure**:

- **`github`** (default) — adds `cssclasses: [github-dashboard]` so the
  bundled CSS snippet can style the card as a GitHub page (optional).
- **`classic`** — identical structure, but without `cssclasses` (plain
  Markdown, works without the snippet).

**User data model** — the card is fully regenerable; user data lives outside
it:

| Data | Where it lives | What the generator does |
|---|---|---|
| Project files (facts) | the folder itself | scanned read-only |
| User fields (проект, источник, контакт, комментарий, …) | `<folder>_заметки.md` frontmatter | **never overwritten****; edited notes mark the card stale so the next update renders fresh About data |
| Working notes body | `<folder>_заметки.md` | created once, **never replaced**, embedded via `![[…_заметки]]` |
| AI review | `<folder>_обзор.md` | embedded when present |

**Core contract — the folder is fully read-only**: the scanner only reads
names, sizes, dates and extensions. The only files ever created or modified
are the `.md` cards and the derived files (`*_заметки.md`, `*_обзор.md` are
never treated as user project files). Source files are never renamed, moved,
deleted or converted.

## Card structure (renderer version 10)

```markdown
---
obsidianizer: true           # marker of our card
obsidianizer_hash: a1b2c3…   # folder fingerprint (freshness; basis-independent)
obsidianizer_template: github
obsidianizer_version: 10     # renderer version (bump → auto migration)
cssclasses: [github-dashboard]   # github template only
---

# <Folder Name>

Автоматическая карточка каталога

Local project · N файлов · M папок · SIZE
Updated DD Mon YYYY

[[#Folders|Folders]] | [[#Files|Files]] | [[#About|About]] | [[#Gallery|Gallery]]
| [[#Images|Images]] | [[#AI Review|AI Review]] | [[#Notes|Notes]]

## Folders
| Name | Files | Size | Updated | Comments |
| ⬆ [[../Parent\|Up]] |  |  |  |  |      (sub-folder cards only)
| 📁 [[Sub/Sub\|Sub]] | 3 | 1.2 MB | сегодня |  |

## Files
| File | Type | Opens with | Modified | Size | Description (Auto) | Comments |
| 📊 [[report.xlsx]] | XLSX | Excel | 18.01.2026 | 1.5 MB |  |  |

## About                                     (only with user fields present)
> [!info] 📋 Карточка проекта
> - **Проект**: ООО Ромашка
> - **Контакт**: Татьяна

## Gallery                                   (direct images + known vault path)
```img-gallery
path: <vault-relative path to the folder>
type: vertical
columns: 4
```

## Images                                    (direct images of THIS folder only)
> [!example]- Images · N изображений · SIZE
> ![фото.png](./фото.png)

## AI Review                                 (only when <Folder>_обзор.md exists)
![[Folder_обзор]]

## Notes
![[Folder_заметки]]                          (embedded; user-owned file)

<footer class="repo-meta">Updated DD.MM.YYYY HH:mm · N файлов · M папок · SIZE</footer>
<!-- obsidianizer-manifest: {"base": …, "files": {…}, "folders": […], "notes": "…", "fc": {…}, "fdc": {…}} -->
```

Section semantics:

- **Folders** — physical subfolders with real aggregates (file count, subtree
  size, latest change). The first row is the `⬆ Up` link (sub-folder cards
  only; the alias pipe is escaped `\|` so the table keeps 4 cells).
- **Files** — one GitHub-style table of the folder's direct files, sorted by
  extension then name. `Opens with` is a per-extension label (Obsidian,
  AutoCAD, Excel, Word, Revit, SketchUp, CAD, `—`).
- **About** — a plain Obsidian callout projected from the notes frontmatter
  (readable in PDF export and non-Obsidian viewers). Hidden when no user
  fields are set.
- **Gallery** — an interactive `img-gallery` block, generated only for direct
  images when a vault path is known (`--vault-root`, or `--gallery-prefix`
  for projects outside the vault, or an auto-detected vault root in the GUI).
- **Images** — an archive callout of the folder's **direct images only**
  (not recursive). Nested folders have their own cards with their own
  Images section. Relative, URL-encoded links (`./подпапка/фото%20файл.png`)
  work in any viewer.
- **AI Review** — embed of `<folder>_обзор.md` (AI-анализ tab) when present.
- **Notes** — embed of the user-owned `<folder>_заметки.md`.

The trailing HTML comment is the hidden change-detection manifest (never
rendered by Obsidian) — see [Technical notes](#technical-notes).

## User flow (from zero)

1. **Open the GUI** (`Obsidianizer.bat`) → tab **📁 Obsidianize**.
2. Pick the folder, leave «Вложенные папки» on, choose the template, press
   **✨ Obsidianize**. Every folder of the tree gets a card and a notes file.
3. **🔍 Просканировать** shows a status table: card state per folder (ok /
   stale / missing / conflict), a one-line summary, and ⚠ change rows
   (добавлен/удалён/изменён файл, структура папок, данные проекта) for stale
   cards. If a foreign note occupies the card name, the row suggests turning
   on **«Принять существующую заметку как заметки»** (`--adopt`).
4. **Edit user data** in `<folder>_заметки.md` (проект, источник, контакт,
   комментарий…). The card is not rewritten — the next scan/update picks the
   changes up.
5. **Update later**: press the Templater hotkey on a card (one card), or run
   Obsidianize from the GUI (whole tree). Unchanged cards are skipped.

### Common situations

**The folder has no card yet — just files.**
Run Obsidianize: the card and the notes file are created automatically. The
scan table shows such a folder as "missing". Until then, working with the
files is not restricted in any way.

**I created a note in Obsidian (say, Ctrl+click on a folder), and
Obsidianizer sees it as foreign.**
A note created by Obsidian itself has no card marker, so the program never
touches it without permission — status "conflict". In the GUI, turn on
"Принять существующую заметку как заметки": the note is renamed into
`<folder>_заметки.md` (content preserved 1:1) and a fresh card appears in its
place. The Templater hotkey and the Shell command do this automatically —
adoption is always enabled there.

**Will the program overwrite my notes?**
No. `<folder>_заметки.md` is created once and never rewritten afterwards.
Even foreign-note adoption only fires while the notes file does not exist.

**I changed the project fields in the notes.**
The card is honestly marked stale, and the next update rebuilds the About
section with the new data. The file sections stay accurate: no phantom
"added/removed" lines for unchanged files.

**Can I skip updating for now?**
Yes: a card is a dashboard, not a mandatory ritual. Unrefreshed cards are
flagged in the scan table and wait their turn.

**I never ran Obsidianizer at all.**
Then the program has written nothing: all your files are in their original
state. There are no background processes — everything happens only on an
explicit launch.

## Refreshing a card from Obsidian

### Templater hotkey (primary)

1. Copy `obsidian/templater/Obsidianizer Update.md` into your Templater
   templates folder.
2. Replace the `cli` path inside with the path to your
   `obsidianizer-cli.bat` (repo root).
3. Bind a hotkey (e.g. `Alt+3`) → Settings → Hotkeys → "Obsidianizer Update".

The template runs the CLI against the open note's folder only:

```
obsidianizer-cli.bat folders --path "<folder>" --no-recursive --adopt
    --vault-root "<vault>" --rel "<vault-relative folder>"
```

`--no-recursive` writes **only this folder's card** (siblings untouched) while
still computing real subfolder aggregates; `--rel` keeps the `⬆ Up` link
correct; `--adopt` converts a foreign note into the notes file once. On
success a Notice reports self-diagnostics: `Gallery ✓/✗ · Images ✓/✗`.

### Rebuild hotkey (old-structure migration)

Cards created by older Obsidianizer versions may be considered up to date
while missing the current table structure (`Description (Auto)` /
`Comments` columns). For them there is a second command,
`obsidian/templater/Obsidianizer Rebuild.md` (bind e.g. `Alt+4` → Settings →
Hotkeys → "Obsidianizer Rebuild"). It runs the same CLI with `--rebuild`:

```
obsidianizer-cli.bat folders --path "<folder>" --no-recursive --rebuild
    --vault-root "<vault>" --rel "<vault-relative folder>"
```

Rule of thumb: **Update is for changes; Rebuild is for structure
migration.** Rebuild regenerates our cards even when nothing changed, keeps
all user data (notes file, Comments), and never overwrites foreign notes
(they stay a conflict — that is what `--force` is for).

### Option 2 — "Shell commands" plugin

Create a command (Settings → Shell commands → New command):

- Name: `Obsidianizer: обновить карточку`
- Command:
  `"C:\path\to\obsidianizer-cli.bat" folders --path "{{folder_path}}" --no-recursive --adopt --vault-root "{{vault_path}}"`

Run it from the command palette or bind a hotkey. Both variants are
documented in [obsidian/obsidianizer-refresh.md](../obsidian/obsidianizer-refresh.md).

## CLI

```bash
obsidianizer folders --path "D:\Projects\MyProject"                 # full tree
obsidianizer folders --path "D:\Projects\MyProject" --dry-run       # report only
obsidianizer folders --path "D:\Projects\MyProject" --force         # rebuild all cards
obsidianizer folders --path "D:\Projects\MyProject" --no-recursive  # root card only
obsidianizer folders --path "D:\Projects\MyProject" --no-gallery    # no Gallery block
obsidianizer folders --path "D:\Projects\MyProject" \
    --vault-root "D:\Obsidian\Vault"                              # vault paths for Gallery
obsidianizer folders --path "D:\Projects\MyProject" \
    --gallery-prefix "PROJECT/OBSIDIAN/Objects"             # projects outside the vault
obsidianizer folders --path "D:\Projects\MyProject" --template classic
obsidianizer folders --path "D:\Projects\MyProject" --adopt         # adopt foreign notes
obsidianizer folders --path "D:\Projects\MyProject" --rebuild       # forced Rebuild of own cards
obsidianizer folders --path "D:\Projects\MyProject" --select "docs,src"  # only these
obsidianizer folders --path "D:\Projects\MyProject" --select "."     # root card only (one-shot)
```

## Directory selection and exclusions

Tab 1 is a controlled flow: pick a folder → scan → see the directory list →
adjust the checks → Obsidianize only the checked ones.

- **One shared rule source.** Tab 1 reuses the common exclusion rules
  (`Settings.exclude_dirs / exclude_masks` from `config.yml`, the same source
  the Processing tab edits; tab 1 shows them read-only). The discovery
  predicate is the union `Settings ∪ DEFAULT_EXCLUDE_DIRS`
  (`.git, node_modules, venv, __pycache__, build, dist, .obsidian`), so system
  names can never be removed by editing `config.yml`. No second exclusion
  system exists.
- **Checkbox = desired state.** Checked means “this folder must be
  Obsidianized”; unchecked means “must be empty”. On scan a non-excluded folder
  is checked when it or a nested folder already has Obsidianizer files; new
  subfolders inside an Obsidianized project are pulled in automatically. The
  root row is an aggregate: its check reflects the whole tree but does not
  force top-level projects on. Excluded folders (`system` / `user` / `hidden`
  badge) are always unchecked and disabled — the exclusion rule wins.
- **Tri-state checkbox.** Normal green: checked and fully Obsidianized (every
  checked folder in the subtree has a card, and excluded folders hold no
  Obsidianizer files). Muted green: checked but partially Obsidianized — new
  folders in the subtree still have no card, or excluded folders still hold
  cards that will be cleaned. Unchecked: empty / pending cleanup.
- **Checking a folder** cascades to every non-excluded nested folder and checks
  ancestor containers; nothing is created until Obsidianize is pressed.
- **Unchecking a folder** cascades to the whole subtree and asks OK/Cancel when
  there are Obsidianizer files to remove: OK only marks the folders for cleanup,
  Cancel restores the previous checkbox state. Nothing is deleted immediately.
- **Obsidianize synchronizes.** First it cleans every unchecked folder
  (including all excluded folders and their subtrees, since exclusion wins):
  own cards (`obsidianizer: true`), `*_заметки.md` (also orphaned ones
  recognized by frontmatter/template) and own `*_обзор.md` reviews. Then it
  creates/updates cards in the checked folders. Foreign/user files are never
  deleted and are reported as skipped. With only pending cleanup and no checked
  folders the run is allowed and only cleans.
- **Subtree cascade.** Excluding a folder covers its whole subtree; discovery
  lists it as a single leaf and never reads inside it.
- **Parent containers.** Selecting a deep folder auto-creates its ancestor
  chain to the root as structural navigation cards (so `⬆ Up` never dangles);
  ancestors never trigger processing of their own content.
- **Zero selection is safe.** With nothing checked and nothing to clean the run
  button is disabled (GUI) and the core is a no-op — never a full-tree run by
  accident.
- **What selection does NOT change.** Selection controls only card
  *generation*: the parent `Folders` table still lists unselected children as
  inventory `[[wiki]]` links (frozen renderer — some links may point at cards
  that were never created), and fingerprint/hash/version logic is untouched
  (`RENDER_VERSION` is not bumped by this feature).
- **Rescan** re-applies system+user rules, recomputes defaults for new rows,
  keeps manual checks of surviving rows, and recomputes the muted-green state.
- CLI `--select` takes comma-separated card-relative rels (`--select "."`
  means the root); unknown rels are rejected with an error.

## GitHub look (CSS snippet, optional)

The `github` template emits `cssclasses: [github-dashboard]`. To make cards
look like a GitHub page, install the bundled snippet once:

1. Copy `obsidian/github-dashboard.css` into
   `<vault>/.obsidian/snippets/github-dashboard.css`.
2. Obsidian → Settings → Appearance → **CSS snippets** → toggle
   `github-dashboard` on.

Without the snippet the cards stay plain Markdown — nothing breaks.

## Behaviour notes

- A card is regenerated when file names/sizes/dates change, when the
  `<folder>_обзор.md` review appears/disappears, when user notes fields
  change, when the template differs from `--template`, or when
  `obsidianizer_version` is older than the renderer's (migration).
- `<folder>_заметки.md` is created once (as a template, or with the old
  in-card manual block migrated into it) and is **never overwritten** after
  that. A foreign note occupying the card name is skipped (conflict) unless
  `--force` / `--adopt` is used.
- `--no-recursive` writes only the root card but computes aggregates over the
  **full subtree** — the Folders table shows real values, identical to a
  recursive GUI run (GUI and hotkey produce the same card).
- `*_заметки.md`, `*_обзор.md` and cards are derived artifacts: never scanned
  into project stats/tables. Hidden folders and `.obsidian`, `.git`,
  `node_modules`, `__pycache__` are skipped.
- Re-running without changes writes nothing (fingerprint comparison).
- `--rebuild` forces regeneration of our cards even when they are up to
  date (old-structure migration). Unlike `--force` it never touches foreign
  notes: they stay a conflict.
- `Comments` are never silently destroyed: an empty table cell clears the
  notes frontmatter only when the card manifest proves the card displayed
  exactly that value (deliberate clear); any other empty cell is treated
  as a render miss — FM is preserved and the divergent card is rebuilt so
  the display heals (this also heals cards rewritten empty by the pre-fix
  renderer, even with a fresh manifest). On a card predating the snapshot
  fields, the first clear only rebuilds the card; repeat the clear to
  apply it. A folder whose card or notes
  frontmatter is unreadable/corrupt is refused (`failed`, source untouched,
  reason logged) before any write. Note: the strict frontmatter check uses
  PyYAML, which is stricter than Obsidian — a note Obsidian opens fine may
  be reported `failed` until its frontmatter is strict-YAML-valid (a safe
  refusal, never a silent rewrite).

## Technical notes

Change detection must work no matter which root a scan was made from (GUI
scans a project root, the Templater hotkey scans the card folder itself), so
everything is keyed in the **card-folder basis**:

- `folder_fingerprint` hashes card-relative paths (`F:<rel>·<size>·<mtime>`,
  subfolders, review presence) — identical for the same folder scanned from
  any root.
- The manifest stores card-relative file keys plus a `base` field (the card
  folder's rel from the update root, for diagnostics), and `fc`/`fdc`
  snapshots — hashes of the `Comments` values the card displayed (proof
  that an emptied cell was a deliberate clear; cards predating the
  snapshots are treated as unproven and never cleared silently — the
  first clear only rebuilds the card, the repeated clear applies).
- `card_diff` aligns legacy manifests (no `base`) with a deterministic
  prefix rule: if any stored key carries the scan-root prefix, the prefix is
  stripped from every key — no heuristics.
- `obs_scan` logs every stale-card diff (root, folder rel, added/removed/
  changed counters) to `obsidianizer.log` for post-mortem checks.
- **Scan index.** `scan-hash-index.json` (next to `config.yml`, gitignored) is
  a persistent per-file content-hash cache keyed by `(path, size, mtime_ns)`.
  `obs_scan` and `update_cards` reuse it: unchanged files are not re-read, only
  new/changed files are hashed; the first scan builds the index. A missing or
  corrupt index silently falls back to a full re-hash.
