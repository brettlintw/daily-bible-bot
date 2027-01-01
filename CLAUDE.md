# CLAUDE.md — daily-bible-bot 專案說明

給任何在這個資料夾工作的 Claude Code：這是 Brett 個人維護的每日經文推播小工具，非商業專案，優先求「能動、簡單」，不要過度工程化。

## 架構：各自獨立的元件，不是單一系統

### 1. `daily_push.py` — 每日自動排程（正式運作中）
- 由 [.github/workflows/daily_push.yml](.github/workflows/daily_push.yml) 的 GitHub Actions 觸發
- **（2027-01 起改由本機推播，見第 5 點；以下 cron-job.org 觸發應停用）** cron-job.org（Brett 本人帳號）每天台灣 11:50 呼叫 GitHub API 的 `workflow_dispatch`，帶 `wait_for_noon=true`，`daily_push.py` 的 `wait_until_push_time()` 等到台灣 12:00 整才推播。用的是 fine-grained PAT（只授權這個 repo 的 Actions: Read and write），過期要去 GitHub 重新產生再貼到 cron-job.org
- **備援：GitHub 排程** `30 3 * * *`（UTC 03:30 = 台灣 11:30）。2026-10 實測 GitHub 排程會延遲 5～7 小時（原本 08:00 的排程實際 13:00 才跑，改 11:30 後變 18:00 多才跑），所以不能靠它準時；當天已經自動推過的話 `already_pushed_today()` 會跳過，不會重複推
- 在 GitHub 頁面手動 workflow_dispatch（不勾 wait_for_noon）= 測試用，不等待、不檢查今天推過沒，會直接再推一次
- 流程：Gemini 產生經文 → 排除最近 30 筆歷史避免重複 → 推播到 LINE → 寫回 `bible_history.json`
- **版面輪流**：`line_layouts.py` 依台灣日期輪流用 5 種版面（A 純文字、B 白底卡片、C 羊皮紙、D 夜間靜心、E 雙卡片滑動），`pick_layout()` 用日期序號 mod 5，不需要存狀態。`parse_payload()` 把 Gemini 輸出拆成經文/出處/領受；拆不出來（Gemini 沒照格式寫）或卡片送失敗時，退回原本的純文字，不會漏推。`bible_history.json` 仍存 Gemini 原文，不受版面影響。手動執行 workflow 時可填 `layout` 指定 A~E 來預覽（注意：手動執行也會推播並寫入歷史）
- 跑完後 Actions 用 `git-auto-commit-action` 自動 commit `bible_history.json`，commit message 固定是 "Auto-sync bible history"
  - **這就是 commit 紀錄裡一大堆同名 commit 的來源，屬正常現象，不是異常，不需要清理**
- 兩支 workflow 的 `runs-on` 都固定在 `ubuntu-24.04`，不要改回 `ubuntu-latest`（見下方「GitHub Actions 環境事故紀錄」）
- 兩支 workflow 最後都有一個 `if: failure()` 的步驟，失敗時直接用 curl 推 LINE 給 `ADMIN_USER_ID`（附該次執行的連結），涵蓋 Python 腳本根本沒跑起來的情況

### 2. `app.py` — LINE Webhook 被動回覆
- **部署在 Render**（Brett 本人帳號），常駐服務，不透過 GitHub Actions 執行，也不會反映在這個 repo 的 commit 紀錄裡
- 監聽 LINE 訊息，含「靈修」關鍵字時即時用 Gemini 生成一段經文回覆
- Render 免費方案有休眠機制，久未使用可能有喚醒延遲，如果 Brett 反應「Webhook 沒反應」先確認是不是冷啟動
- 支援文字指令（見 [docs/superpowers/specs/2026-07-22-line-command-console-design.md](docs/superpowers/specs/2026-07-22-line-command-console-design.md)）：`推播`、`主題 <名稱>`（僅 Brett）、`歷史 <N>`、`下載`、`選單`、`我的ID`

### 3. `main.py` — Streamlit 手動控制台
- **只在本機執行**，沒有部署到 Streamlit Cloud
- 用途：手動觸發一次推播、瀏覽/下載 `bible_history.json`（TXT/HTML 匯出）

### 4. `monthly_summary.py` — 每月經文彙整 PDF（2026-09 新增）
- 由 [.github/workflows/monthly_summary.yml](.github/workflows/monthly_summary.yml) 的 GitHub Actions 觸發，跟 `daily_push.yml` 完全獨立的排程
- Cron：`0 1 1 * *`（每月 1 號 UTC 01:00 = 台灣時間 09:00），也可手動 workflow_dispatch 觸發測試
- 流程：讀 `bible_history.json` → 篩出上個月資料 → 依主題分組（`bible_core.THEMES` 順序）→ 用 `weasyprint` 轉成 PDF → 存到 `monthly_summaries/YYYY-MM.pdf` 並 commit → 推播 GitHub 網頁預覽連結到 LINE 目標群組
- 用 `weasyprint`（不是 `xhtml2pdf`——已實測 `xhtml2pdf` 無法正確嵌入中文字型），需要 GitHub Actions 的 Ubuntu 環境裝 `fonts-noto-cjk` 系統字型，本機 Windows 無法完整測試這個流程的 PDF 渲染結果
- 上個月沒有推播紀錄時直接跳過，不報錯、不通知

### 5. `local_push.py` — 本機 12:00 推播（2027-01 新增）
- 由 Brett 的 Windows 電腦「工作排程器」在 11:50 啟動，12:00 推播。電腦要開機
- 在旁邊的 `daily-bible-bot-runner` 專用副本裡跑 GitHub `main` 的程式，推播後把 `bible_history.json` commit 並 push 回 GitHub
- 金鑰放在 `.streamlit/secrets.toml`（不進版控）：`LINE_TOKEN`、`GEMINI_API_KEY`、`TARGET_GROUP_ID`、`ADMIN_USER_ID`
- 雙擊 `檢查本機推播.bat` 可檢查設定，不會發訊息
- **cron-job.org 的工作必須停用**，否則兩邊都在 12:00 推，群組會收到兩則。GitHub 排程保留當備援

## Secrets / 環境變數

**GitHub repo Secrets**（供 `daily_push.py` 在 Actions 裡使用）：
- `LINE_TOKEN`
- `GEMINI_API_KEY`
- `TARGET_GROUP_ID`
- `ADMIN_USER_ID`：Brett 本人的 LINE User ID，跟 Render 上的值相同。用於全部候選模型都失敗時，`daily_push.py` 主動推播失敗通知給 Brett（2026-08-31 加入，之前這個 secret 只設在 Render）。

**Render 環境變數**（供 `app.py` 使用，跟這個 repo 無關，要改去 Render 後台改）：
- `LINE_CHANNEL_SECRET`
- `LINE_TOKEN`
- `GEMINI_API_KEY`
- `TARGET_GROUP_ID`（optional）
- `ADMIN_USER_ID`：Brett 本人的 LINE User ID，用來判斷「推播」「主題」指令的權限。取得方式：在 LINE 裡打「我的ID」，機器人會回覆傳訊者的 User ID。
- `RENDER_EXTERNAL_URL`：Render 平台自動注入，不用手動設定，`app.py` 的 `/export` 路由靠這個組出對外網址。

**本機執行 `main.py`**：透過 `st.secrets` 或環境變數皆可（見 `get_secret()`）。

## 帳號歸屬
LINE 官方帳號、Google AI Studio（Gemini API）都註冊在 Brett 本人名下。API Key 過期/額度問題要提醒他去這兩個地方處理。

## Gemini 模型自動容錯

`bible_core.py` 的 `FREE_MODEL_CANDIDATES` 是一份手動維護的模型優先順序清單（依已知單價由低到高排序），`generate_verse` 在沒有指定模型時會依序嘗試，一個失敗就換下一個。

**注意**：Brett 的 Google Cloud 專案是 **Tier 1**（已開通計費，不是完全免費），Gemini API 是否收費是專案層級設定，不是依模型名稱切換——這份清單能降低「單一模型下架或出問題」造成整批失敗的風險，但無法讓呼叫變成真正免費。額度/計費狀態可以到 https://aistudio.google.com/spend 查看目前的每月支出上限與用量。

如果之後常常整批失敗（GitHub Actions/Render log 出現多行「模型 X 失敗」），除了檢查上面那個支出上限頁面，也要去 Google AI Studio 確認模型是否又被下架或改名（2026-08 曾發生 `models/gemini-2.0-flash-lite` 被下架導致整批失敗），更新這份清單的內容或順序。`GEMINI_MODEL_NAME` 環境變數已經沒有作用了（Render／GitHub Actions 上如果還留著可以不用管，但不會被讀取）。

`daily_push.py` 在所有候選模型都失敗時，會額外推一則 LINE 訊息通知 `ADMIN_USER_ID`（需要在 GitHub repo Secrets 也設定這個值，見上面「GitHub repo Secrets」清單），避免像 2026-08-31 那次一樣連續多天失敗都沒人發現。

## 經文防重複機制

`generate_verse` 會在生成經文後，用 `extract_reference` 抓出「《書卷》第X章Y節」這段當作識別碼，跟 `get_recent_references(months=5)` 算出的「最近 5 個月已經推過的章節」比對。撞到就重打，最多重打 3 次；3 次都撞到的話，直接採用第 3 次的結果照常推播（不會因此中斷推播），並記一行 log。

背景：2026-09 發現同一節經文常常一個月內重複好幾次（例如雅各書 1:5 一個月出現 3 次），原因是舊機制只在 prompt 裡「拜託」Gemini 避開最近 30 筆內容，沒有程式層級驗證。這次改成生成後實際驗證，不再只靠 AI 自覺遵守指示。

**2026-10 補洞**：Gemini 有時不照格式輸出（例如 `【彼得前書】5:7`、`【經文章節】羅馬書 15:13`），導致 `extract_reference` 抓不到章節、防重複被默默跳過（彼得前書 5:7 因此在 9/29 與 10/1 重複）。現在 `extract_reference` 有 66 卷書名的 fallback 解析，抓不到章節時也會視為失敗並重打，prompt 也明確要求《書卷》章:節格式。

`THEMES` 目前有 12 個主題（原本 7 個 + 感恩、喜樂、忍耐、謙卑、引導）。

## GitHub Actions 環境事故紀錄

**2026-11-16 ～ 11-25 連續 10 天沒推播**：`runs-on: ubuntu-latest` 被 GitHub 升級到 Ubuntu 26.04，而 26.04 沒有 Python 3.9（最低 3.10），`actions/setup-python` 在最前面就失敗（錯誤訊息：`The version '3.9' ... was not found for Ubuntu 26.04`），腳本根本沒執行，所以 `daily_push.py` 內建的失敗通知沒響。2026-11-26 修正：Python 改 3.12、系統固定 `ubuntu-24.04`、加上 workflow 層級的失敗通知。那 10 天沒有補發。

**診斷口訣**：Actions 紀錄出現「連續失敗且只跑 7～20 秒」→ 問題在環境設定（Python/系統版本、pip 安裝），不是 Gemini/LINE；先點進失敗的 run 看 Annotations 的錯誤訊息。正常成功一次約 30～45 秒。

## requirements.txt 備註
- `xhtml2pdf`：目前 `main.py`/`app.py`/`daily_push.py` **都沒有引用**，疑似遺留依賴。不要直接砍，先跟 Brett 確認是否還有計畫用到（例如匯出 PDF 功能）再移除。
- `gunicorn`：程式碼裡沒有 import 是正常的——這是 Render 上啟動 `app.py` 用的 WSGI server，屬於部署層依賴，不是程式碼層漏用。

## 已知缺口
- 有 `.gitignore`（排除 `.superpowers/`、`__pycache__/`、`*.pyc`），但 `latest_group_id.txt` 仍沒被規則明確排除（目前沒被 commit，靠慣例而非規則）
- 沒有任何測試
- `bible_history.json` 會持續增長，目前只在推播時 insert 到最前面，沒有輪替/封存機制
