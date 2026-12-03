[English](README.md) | [繁體中文](README.zh-TW.md)

# batch-ledger

**不靠 AI 記性的工作清單。** AI 做長批次（翻 50 個檔、修 200 筆資料）時，對話遲早會被自動整理或中斷。batch-ledger 把清單放在對話外面的一個 JSONL 檔，任何新的對話都能問「下一張是哪張」接著做，而且沒寫下成果就不算做完。

只用 Python 標準函式庫；不呼叫模型、不連網、不常駐。它不啟動代理、也不排程，只負責記帳。

![batch-ledger 示範：建立、取下一張、標記完成、標記失敗、看進度，以及未通過的收尾檢查](docs/demo.gif)

## 30 秒試用

指令輸出預設是英文；想看中文訊息，先執行 `export LEDGER_LANG=zh`。

```bash
git clone https://github.com/Venturo-Agent/batch-ledger
cd batch-ledger
python3 lib/ledger.py init work.jsonl "翻譯第一章" "翻譯第二章" "翻譯第三章"
python3 lib/ledger.py next work.jsonl
python3 lib/ledger.py mark work.jsonl 1 done --result "out/ch1.md，錯字檢查通過"
python3 lib/ledger.py mark work.jsonl 2 failed --note "來源檔不見，問負責人"
python3 lib/ledger.py status work.jsonl
python3 lib/ledger.py check work.jsonl   # 每張都完成且有成果記錄，離開碼才是 0
```

工單本是純 JSONL，一行一張，人看得懂、版本差異也看得出來：

```json
{"id": 1, "desc": "翻譯第一章", "status": "done", "result": "out/ch1.md，錯字檢查通過", "note": null}
{"id": 2, "desc": "翻譯第二章", "status": "failed", "result": null, "note": "來源檔不見，問負責人"}
{"id": 3, "desc": "翻譯第三章", "status": "pending", "result": null, "note": null}
```

## 指令

| 指令 | 作用 |
| --- | --- |
| `init <工單本> "項目" ...` | 建立工單本；已有檔案會拒絕覆蓋。 |
| `init-from-file <工單本> <清單.txt>` | 從文字檔建立，一行一張。 |
| `next <工單本>` | 印出下一張待做。 |
| `mark <工單本> <編號> done --result "..."` | 記下成果與驗證在哪。 |
| `mark <工單本> <編號> failed --note "..."` | 記下失敗原因與下一步，不無限重試。 |
| `status`／`pending` | 看進度，或只看還沒做的。 |
| `check <工單本>` | 收尾關卡：缺檔、空檔、損壞、未完成、缺成果記錄都不通過。 |

## 當成 Claude Code 技能用

把這個資料夾複製到 `.claude/skills/batch-ledger/`。`SKILL.md` 會告訴代理工作規矩：已有工單本就沿用、一本只由一位修改、每張都要記成果，以及 `check` 通過只代表帳齊了，不代表成果一定好。

## 限制

- 一本工單只能一位寫。寫入是原子的，當掉不會留下半份檔，但沒有多人併寫鎖。
- 指令輸出預設是英文；設定 `LEDGER_LANG=zh`（或在 `LC_ALL`／`LANG` 以 `zh` 開頭的環境下執行）即切成繁體中文；檔案格式與離開碼不分語言。
- 不是工作執行器。排程與啟動代理仍用你自己的工具。

## 測試

```bash
python3 -m unittest discover -s tests
```

## 授權

[PolyForm Noncommercial 1.0.0](LICENSE)。個人、研究、教學及其他非商業用途可免費使用；本授權不允許商業使用，需要商用授權請到 https://github.com/Venturo-Agent/batch-ledger/issues 開一則議題洽談。
