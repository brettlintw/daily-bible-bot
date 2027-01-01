"""Local noon push, started by Windows Task Scheduler. GitHub Actions stays as the fallback.

All git work happens in a dedicated clone (RUNNER) so that unfinished changes in this
development folder are never committed or pushed by the schedule.

    python local_push.py          push (only between WINDOW_START and WINDOW_END)
    python local_push.py --check  verify settings and connections, sends nothing
"""
import json
import logging
import os
import subprocess
import sys
import time
import tomllib
import urllib.error
import urllib.request
from datetime import datetime, time as clock
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNNER = ROOT.parent / "daily-bible-bot-runner"
RUNNER_MARKER = RUNNER / ".git" / "local-push-runner"
REPO_URL = "https://github.com/brettlintw/daily-bible-bot.git"
SECRETS_FILE = ROOT / ".streamlit" / "secrets.toml"
LOG_DIR = ROOT / "logs"
SENT_MARKER = LOG_DIR / "last_push.txt"

# Starting earlier than 11:15 would exceed daily_push's maximum wait and push right away.
# Ending before 13:00 keeps a late catch-up run from colliding with the GitHub fallback.
WINDOW_START = clock(11, 20)
WINDOW_END = clock(12, 55)

REQUIRED_KEYS = ("LINE_TOKEN", "GEMINI_API_KEY", "TARGET_GROUP_ID")

LOG_DIR.mkdir(exist_ok=True)
handlers = [logging.FileHandler(LOG_DIR / "local_push.log", encoding="utf-8")]
if sys.stderr:  # pythonw (used by the scheduled task) has no console
    handlers.append(logging.StreamHandler())
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s", handlers=handlers)
logger = logging.getLogger("local_push")


def git(*args, cwd=RUNNER):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
    result = subprocess.run(
        ["git", *args], cwd=cwd, env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=180,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if result.returncode != 0:
        raise RuntimeError(f"git {args[0]} 失敗：{result.stderr.strip()}")
    return result.stdout.strip()


def refresh_runner():
    """Make the runner clone identical to GitHub. It holds nothing of its own."""
    if not RUNNER.exists():
        git("clone", REPO_URL, str(RUNNER), cwd=ROOT.parent)
        git("config", "user.name", "local-push")
        git("config", "user.email", "local-push@localhost")
        RUNNER_MARKER.write_text("created by local_push.py\n", encoding="utf-8")
    if not RUNNER_MARKER.exists():
        raise RuntimeError(f"{RUNNER} 不是本程式建立的副本，為避免覆蓋資料而停止")

    for attempt in range(1, 4):
        try:
            git("fetch", "origin", "main")
            git("reset", "--hard", "origin/main")
            return
        except RuntimeError as error:
            if attempt == 3:
                raise
            logger.warning(f"第 {attempt} 次同步失敗，30 秒後重試：{error}")
            time.sleep(30)


def load_secrets():
    if not SECRETS_FILE.exists():
        return {}
    # utf-8-sig: Notepad may add a byte order mark, which tomllib rejects
    data = tomllib.loads(SECRETS_FILE.read_text(encoding="utf-8-sig"))
    return {key: str(value).strip() for key, value in data.items()}


def notify_admin(bible_core, secrets, message):
    logger.error(message)
    if not (secrets.get("LINE_TOKEN") and secrets.get("ADMIN_USER_ID")):
        return
    try:
        bible_core.send_line_message(secrets["LINE_TOKEN"], secrets["ADMIN_USER_ID"], f"⚠️ 本機推播\n{message}")
    except Exception as error:
        logger.error(f"通知管理員失敗：{error}")


def sync_history(bible_core, entry):
    """Re-apply today's entry on top of the latest GitHub history and push it."""
    for attempt in range(1, 4):
        try:
            refresh_runner()
            bible_core.append_history(entry)
            git("commit", "-m", "Auto-sync bible history", "--", bible_core.DB_FILE)
            git("push", "origin", "HEAD:main")
            return True
        except Exception as error:
            logger.error(f"第 {attempt} 次上傳紀錄失敗：{error}")
            time.sleep(20)
    return False


def line_get(token, path):
    request = urllib.request.Request(
        f"https://api.line.me/v2/bot/{path}", headers={"Authorization": f"Bearer {token}"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def check(bible_core, secrets):
    """Verify everything needed for the noon push without sending any message."""
    results = []

    def run(label, action):
        try:
            detail = action()
            results.append(True)
            logger.info(f"[OK] {label}{'：' + detail if detail else ''}")
        except urllib.error.HTTPError as error:
            results.append(False)
            logger.error(f"[失敗] {label}：HTTP {error.code}")
        except Exception as error:
            results.append(False)
            logger.error(f"[失敗] {label}：{error}")

    def keys_present():
        missing = [key for key in REQUIRED_KEYS if not secrets.get(key)]
        if missing:
            raise RuntimeError(f"{SECRETS_FILE} 缺少 {', '.join(missing)}")

    def gemini_models():
        bible_core.genai.configure(api_key=secrets["GEMINI_API_KEY"])
        available = {model.name for model in bible_core.genai.list_models()}
        usable = [name for name, _ in bible_core.FREE_MODEL_CANDIDATES if name in available]
        if not usable:
            raise RuntimeError("候選模型都不在可用清單內")
        return f"{len(usable)} 個候選模型可用"

    def push_permission():
        git("push", "--dry-run", "origin", "HEAD:main")

    run("金鑰與 ID 設定", keys_present)
    run("GitHub 推送權限（僅試跑）", push_permission)
    if secrets.get("LINE_TOKEN"):
        run("LINE 權杖", lambda: line_get(secrets["LINE_TOKEN"], "info").get("displayName", ""))
        if secrets.get("TARGET_GROUP_ID"):
            run("推播目標群組",
                lambda: line_get(secrets["LINE_TOKEN"], f"group/{secrets['TARGET_GROUP_ID']}/summary").get("groupName", ""))
    if secrets.get("GEMINI_API_KEY"):
        run("Gemini 金鑰", gemini_models)
    if not secrets.get("ADMIN_USER_ID"):
        logger.info("[提醒] 沒有設定 ADMIN_USER_ID，本機推播失敗時不會傳 LINE 通知你")

    logger.info("檢查全部通過" if all(results) else "檢查有項目未通過")
    return 0 if all(results) else 1


def main():
    refresh_runner()
    os.chdir(RUNNER)  # bible_core uses relative paths
    sys.path.insert(0, str(RUNNER))
    import bible_core
    import daily_push

    secrets = load_secrets()
    if "--check" in sys.argv:
        return check(bible_core, secrets)

    now = datetime.now(bible_core.TZ_TW)
    if not WINDOW_START <= now.time() < WINDOW_END:
        missing = [key for key in REQUIRED_KEYS if not secrets.get(key)]
        git("push", "--dry-run", "origin", "HEAD:main")
        logger.info(f"目前 {now:%H:%M} 不在推播時段，不推播。程式與 git 正常；缺少設定：{', '.join(missing) or '無'}")
        return 0

    today = f"{now:%Y-%m-%d}"
    sent_locally = SENT_MARKER.exists() and SENT_MARKER.read_text(encoding="utf-8").strip() == today
    if sent_locally or daily_push.already_pushed_today():
        logger.info("今天已經推播過，跳過")
        return 0

    missing = [key for key in REQUIRED_KEYS if not secrets.get(key)]
    if missing:
        notify_admin(bible_core, secrets, f"缺少設定 {', '.join(missing)}，今天未推播（GitHub 備援稍後會補推）")
        return 1

    os.environ.update({key: secrets.get(key, "") for key in (*REQUIRED_KEYS, "ADMIN_USER_ID")})
    os.environ["WAIT_FOR_NOON"] = "true"
    daily_push.main()  # handles its own errors and notifies the admin

    if not daily_push.already_pushed_today():
        logger.error("推播沒有成功，交給 GitHub 備援")
        return 1

    SENT_MARKER.write_text(today, encoding="utf-8")
    logger.info("推播完成")
    if not sync_history(bible_core, bible_core.load_history()[0]):
        notify_admin(bible_core, secrets, "今天已推播，但紀錄沒上傳到 GitHub，備援可能再推一次")
        return 1
    logger.info("推播紀錄已上傳 GitHub")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        logger.exception("本機推播發生未預期錯誤")
        sys.exit(1)
