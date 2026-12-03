[English](README.md) | [繁體中文](README.zh-TW.md)

# batch-ledger

**A to-do ledger that survives the AI's memory.** When an agent works through a long batch (50 files to translate, 200 records to fix), its context eventually gets summarized or the session dies. batch-ledger keeps the list outside the conversation in one JSONL file, so any new session can ask "what's next?" and carry on, and nothing is called finished without a written result.

Python standard library only. No model calls, no network, no daemon. It does not launch agents or schedules; it only keeps the books.

![batch-ledger demo: init, next, mark done, mark failed, status, and a failing check](docs/demo.gif)

## 30-second try

```bash
git clone https://github.com/Venturo-Agent/batch-ledger
cd batch-ledger
python3 lib/ledger.py init work.jsonl "Translate chapter 1" "Translate chapter 2" "Translate chapter 3"
python3 lib/ledger.py next work.jsonl
python3 lib/ledger.py mark work.jsonl 1 done --result "out/ch1.md, spell-check passed"
python3 lib/ledger.py mark work.jsonl 2 failed --note "source file missing; ask owner"
python3 lib/ledger.py status work.jsonl
python3 lib/ledger.py check work.jsonl   # exit code 0 only when every item is done and has a result
```

The ledger is plain JSONL, one item per line, readable and diffable:

```json
{"id": 1, "desc": "Translate chapter 1", "status": "done", "result": "out/ch1.md, spell-check passed", "note": null}
{"id": 2, "desc": "Translate chapter 2", "status": "failed", "result": null, "note": "source file missing; ask owner"}
{"id": 3, "desc": "Translate chapter 3", "status": "pending", "result": null, "note": null}
```

## Commands

| Command | What it does |
| --- | --- |
| `init <ledger> "item" ...` | Create a ledger. Refuses to overwrite an existing file. |
| `init-from-file <ledger> <list.txt>` | Create a ledger from a text file, one item per line. |
| `next <ledger>` | Print the next pending item. |
| `mark <ledger> <id> done --result "..."` | Record where the output and its proof are. |
| `mark <ledger> <id> failed --note "..."` | Record why it failed and the next step, instead of retrying forever. |
| `status` / `pending` | Show progress, or only what is left. |
| `check <ledger>` | Final gate: fails on a missing, empty or corrupt file, unfinished items, or items without a result. |

## Use it as a Claude Code skill

Copy this folder into `.claude/skills/batch-ledger/`. `SKILL.md` tells the agent the working rules: reuse an existing ledger, one writer per ledger, record a result for every item, and treat `check` passing as "the books are complete", not as proof the work is good.

## Limits

- One writer per ledger. Writes are atomic, so a crash never leaves half a file, but there is no multi-writer lock.
- Command output is in English by default. Set `LEDGER_LANG=zh` (or run under a `zh*` `LC_ALL`/`LANG`) for Traditional Chinese; the file format and exit codes are language-neutral.
- Not a job runner. Scheduling and launching agents stay with your own tooling.

## Tests

```bash
python3 -m unittest discover -s tests
```

## License

[PolyForm Noncommercial 1.0.0](LICENSE). Free for personal, research, educational and other noncommercial use. Commercial use is not permitted under this license; for a commercial license, open an issue at https://github.com/Venturo-Agent/batch-ledger/issues.
