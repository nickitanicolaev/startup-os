# raw/: sources, never rewritten

Files as they arrived. The agent reads them and never writes them, so every claim in the wiki can be traced to a source nobody edited. A hook enforces this.

| Folder | What goes in |
|---|---|
| `meetings/` | Transcripts and recordings' text |
| `customer-calls/` | Calls with customers and prospects |
| `pm-notes/` | Notes the founder dictates, `YYYY-MM-DD-<slug>.md` |
| `chat/` | Exported chat threads |
| `voice-memos/` | Transcribed memos |
| `financial/` | Receipts, invoices, statements |
| `external/articles/` | Articles worth keeping |
| `external/books/` | Book notes and excerpts |
| `external/competitor-snapshots/` | Competitor pages, with the date |
| `assets/` | Images and files the others refer to |

Name files `YYYY-MM-DD-<slug>`, with the date of the source. Then run `/ingest` to bring a file into the wiki.

The agent may write two things here, each time after a fresh yes: a note in `pm-notes/`, and this README.
