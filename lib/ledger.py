#!/usr/bin/env python3
"""
batch-ledger: a JSONL to-do ledger, the memory layer for batch work.
Progress lives only in this file, so it survives a restarted conversation. Writes are atomic.
Output language: English by default; LEDGER_LANG=zh (or a zh* LC_ALL/LANG) switches to Traditional Chinese.

Usage:
  ledger.py init      <ledger.jsonl> "task one" "task two" ...   # create a ledger
  ledger.py init-from-file <ledger.jsonl> <list.txt>             # one item per line
  ledger.py next      <ledger.jsonl>                             # print next pending item; none left != finished
  ledger.py mark      <ledger.jsonl> <id> done|failed [--result "..."] [--note "..."]
  ledger.py status    <ledger.jsonl>                             # progress summary
  ledger.py pending   <ledger.jsonl>                             # list pending items
  ledger.py check     <ledger.jsonl>                             # exit 0 only if non-empty, all done, all with a result
"""
import json, sys, os, argparse

MSG = {
    'missing': ('ledger item is missing a required field', '工單缺必要欄位'),
    'dup': ('duplicate id or invalid status', '工單編號重複或狀態無效'),
    'exists': ('ledger already exists; continue it, progress is never overwritten', '工單本已存在，請接續原檔，不覆蓋進度'),
    'noitems': ('the item list is empty; no ledger created', '工作清單是空的，沒有建立工單本'),
    'created': ('✓ Ledger created: {path} ({n} items)', '✓ 工單本建好：{path}（{n} 張工單）'),
    'noid': ('!!! id={id} not found', '!!! 找不到 id={id}'),
    'marked': ('✓ Item {id} marked {status}. {left} left to do.', '✓ 第 {id} 個標記 {status}。還剩 {left} 張待做。'),
    'progress': ('Progress: {done}/{total} done, {failed} failed, {pending} pending', '進度：{done}/{total} 完成、{failed} 失敗、{pending} 待做'),
    'failed_row': ('  ✗ #{id} {desc} | {note}', '  ✗ 第{id}個 {desc} | {note}'),
    'pending_row': ('  ○ #{id} {desc}', '  ○ 第{id}個 {desc}'),
    'empty': ('ledger is empty, cannot count as complete', '工單本是空的，不能當成完成'),
    'incomplete': ('not complete: {a} unfinished, {b} without a result record', '尚未驗收完成：{a} 張未完成、{b} 張缺交件記錄'),
    'ok': ('Ledger complete: {n} items; a reviewer must still verify what each result points to.', '工單記錄齊全：{n} 張；仍須由驗收者核對 result 指向的實際成果。'),
    'fail': ('Ledger check failed: {err}', '工單未通過：{err}'),
}

def _zh():
    v = os.environ.get('LEDGER_LANG')
    if v is not None:
        return v.lower().startswith('zh')
    return (os.environ.get('LC_ALL') or os.environ.get('LANG') or '').lower().startswith('zh')

def t_(key, **kw):
    return MSG[key][1 if _zh() else 0].format(**kw)

def load(path):
    with open(path, encoding="utf-8") as f:
        tasks = [json.loads(line) for line in f if line.strip()]
    seen = set()
    for t in tasks:
        if not isinstance(t, dict) or not all(k in t for k in ('id', 'desc', 'status')):
            raise ValueError(t_('missing'))
        ident = str(t['id'])
        if ident in seen or t['status'] not in ('pending', 'done', 'failed'):
            raise ValueError(t_('dup'))
        seen.add(ident)
    return tasks

def save(path, tasks):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        for t in tasks:
            f.write(json.dumps(t, ensure_ascii=False) + "\n")
    os.replace(tmp, path)  # atomic

def cmd_init(args, descs):
    if os.path.lexists(args.ledger):
        raise ValueError(t_('exists'))
    if not descs:
        raise ValueError(t_('noitems'))
    tasks = [{"id": i + 1, "desc": d, "status": "pending", "result": None, "note": None}
             for i, d in enumerate(descs)]
    save(args.ledger, tasks)
    print(t_('created', path=args.ledger, n=len(tasks)))

def cmd_init_from_file(args):
    with open(args.source, encoding="utf-8") as f:
        descs = [line.strip() for line in f if line.strip()]
    cmd_init(args, descs)

def cmd_next(args):
    tasks = load(args.ledger)
    for t in tasks:
        if t["status"] == "pending":
            print(json.dumps(t, ensure_ascii=False))
            return
    print("")  # only means nothing is pending; use check for completion.

def cmd_mark(args):
    tasks = load(args.ledger)
    hit = False
    for t in tasks:
        if str(t["id"]) == str(args.id):
            t["status"] = args.new_status
            if args.result is not None:
                t["result"] = args.result
            if args.note is not None:
                t["note"] = args.note
            hit = True
            break
    if not hit:
        print(t_('noid', id=args.id), file=sys.stderr)
        sys.exit(1)
    save(args.ledger, tasks)
    remaining = sum(1 for t in tasks if t["status"] == "pending")
    print(t_('marked', id=args.id, status=args.new_status, left=remaining))

def cmd_status(args):
    tasks = load(args.ledger)
    done = sum(1 for t in tasks if t["status"] == "done")
    failed = sum(1 for t in tasks if t["status"] == "failed")
    pending = sum(1 for t in tasks if t["status"] == "pending")
    print(t_('progress', done=done, total=len(tasks), failed=failed, pending=pending))
    if failed:
        for t in tasks:
            if t["status"] == "failed":
                print(t_('failed_row', id=t['id'], desc=t['desc'], note=t.get('note')))

def cmd_pending(args):
    for t in load(args.ledger):
        if t["status"] == "pending":
            print(t_('pending_row', id=t['id'], desc=t['desc']))

def cmd_check(args):
    tasks = load(args.ledger)
    if not tasks:
        raise ValueError(t_('empty'))
    incomplete = [t for t in tasks if t['status'] != 'done']
    unrecorded = [t for t in tasks if not str(t.get('result') or '').strip()]
    if incomplete or unrecorded:
        raise ValueError(t_('incomplete', a=len(incomplete), b=len(unrecorded)))
    print(t_('ok', n=len(tasks)))

def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)

    pi = sub.add_parser("init"); pi.add_argument("ledger"); pi.add_argument("descs", nargs="+")
    pf = sub.add_parser("init-from-file"); pf.add_argument("ledger"); pf.add_argument("source")
    pn = sub.add_parser("next"); pn.add_argument("ledger")
    pm = sub.add_parser("mark"); pm.add_argument("ledger"); pm.add_argument("id")
    pm.add_argument("new_status", choices=["done", "failed", "pending"])
    pm.add_argument("--result", default=None); pm.add_argument("--note", default=None)
    ps = sub.add_parser("status"); ps.add_argument("ledger")
    pp = sub.add_parser("pending"); pp.add_argument("ledger")
    pc = sub.add_parser("check"); pc.add_argument("ledger")

    args = p.parse_args()
    if args.cmd == "init": cmd_init(args, args.descs)
    elif args.cmd == "init-from-file": cmd_init_from_file(args)
    elif args.cmd == "next": cmd_next(args)
    elif args.cmd == "mark": cmd_mark(args)
    elif args.cmd == "status": cmd_status(args)
    elif args.cmd == "pending": cmd_pending(args)
    elif args.cmd == "check": cmd_check(args)

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as exc:
        print(t_('fail', err=exc), file=sys.stderr)
        sys.exit(2)
