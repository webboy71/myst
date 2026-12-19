# books/ — the Myst bookshelf

Converted rulebooks, one folder per game system, read by the GM through the
filesystem bridge (`search_files` / `read_file`). Each book lives as Markdown so
the model can ground itself in the *actual* rules of the system.

## Adding a NEW system (simple)

1. Put your PDFs in a folder on this machine.
2. Add a block to `books/import.config.json`:

   ```json
   "your-system": {
     "source": "C:/path/to/pdf/folder",
     "files": [
       {"file": "Core_Rules.pdf", "out": "core-rules.md"},
       {"file": "GM_Book.pdf", "out": "gm-book.md"}
     ]
   }
   ```

3. Convert:

   ```
   .venv\Scripts\python.exe tools/import_books.py your-system
   ```

4. Add a GM preset (or update one) so the model knows to read `books/your-system/`.

## Adding more PDFs to an existing system

Add the file(s) to that system's `"files"` list and re-run:

```
.venv\Scripts\python.exe tools/import_books.py
```

Sources that are already Markdown (e.g. Cairn first-party adventures on GitHub)
don't need conversion: add `"urls"` entries to the system block — the importer
downloads them straight into `books/<system>/`, no Docling involved.

```json
"cairn": {
  "urls": [
    {"url": "https://raw.githubusercontent.com/yochaigal/cairn/main/adventures/first-party/cas-1.md",
     "out": "adventures/cas-1-trouble-in-twin-lakes.md"}
  ]
}
```

## Re-running is safe

Each converted PDF is recorded in `books/<system>/.import-manifest.json` with a
size + SHA-256 hash. Unchanged files are **skipped** — nothing is re-converted.
Only new files, or files whose PDF actually changed on disk, are converted.
Manifests are gitignored (they hold local absolute paths), so they never touch
GitHub.

## Converted-books hygiene

`books/*/` holds the markdown output. Whether it's safe to commit depends on the
source book's license:

- **Cairn 2e** — free, CC BY-SA 4.0 → committed (`books/cairn/`, attribution in
  its README).
- Closed/commercial books — **do not** commit; either add `books/<system>/`
  to `.gitignore` or point the GM at the local folder only.