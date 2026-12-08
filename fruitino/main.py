"""Fruitino - a Persian fruit-collection game bot for Bale.

Uses Bale's documented Bot API directly and only Python's standard library.
"""
from __future__ import annotations

import json
import logging
import os
import random
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from typing import Any

BASE_URL = "https://tapi.bale.ai/bot"
SPIN_COOLDOWN_SECONDS = 120
POLL_TIMEOUT_SECONDS = 25
ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("FRUITINO_DB", str(ROOT / "data" / "fruitino.sqlite3")))

# name, emoji, rarity, sale value, wheel weight
FRUITS: list[tuple[str, str, str, int, float]] = [
    ("توت‌فرنگی فسقلی", "🍓", "معمولی", 12, 22),
    ("گیلاس دوقلو", "🍒", "معمولی", 12, 22),
    ("سیب رئیس", "🍎", "معمولی", 12, 22),
    ("گوجه قهرکرده", "🍅", "معمولی", 12, 22),
    ("فلفل آتیشی", "🌶️", "معمولی", 12, 22),
    ("هندونه شکمو", "🍉", "معمولی", 12, 22),
    ("هلو مخملی", "🍑", "معمولی", 12, 22),
    ("پرتقال توپولی", "🍊", "معمولی", 12, 22),
    ("هویج فضول", "🥕", "معمولی", 12, 22),
    ("گلابی کج‌وکوله", "🍐", "معمولی", 12, 22),
    ("انبه لاکچری", "🥭", "نایاب", 35, 12),
    ("خربزه خجالتی", "🍈", "نایاب", 35, 12),
    ("آناناس تاجدار", "🍍", "نایاب", 35, 12),
    ("لیمو اخمو", "🍋", "نایاب", 35, 12),
    ("موز موزی", "🍌", "نایاب", 35, 12),
    ("ذرت دندون‌طلایی", "🌽", "نایاب", 35, 12),
    ("کاهو خواب‌آلود", "🥬", "نایاب", 35, 12),
    ("بادمجون فیلسوف", "🍆", "خیلی کمیاب", 90, 5),
    ("سیب سبز بداخلاق", "🍏", "خیلی کمیاب", 90, 5),
    ("انگور خوشه‌ای", "🍇", "خیلی کمیاب", 90, 5),
    ("کیوی پشمالو", "🥝", "خیلی کمیاب", 90, 5),
    ("خیار خونسرد", "🥒", "خیلی کمیاب", 90, 5),
    ("آووکادو پولدار", "🥑", "خیلی کمیاب", 90, 5),
    ("بروکلی رئیس‌جمهور", "🥦", "خیلی کمیاب", 90, 5),
    ("سیر خون‌آشام", "🧄", "افسانه‌ای", 300, 1),
    ("انگور کهکشانی", "🍇", "افسانه‌ای", 1000, 0.5),
]
FRUIT_BY_NAME = {item[0]: item for item in FRUITS}
RARITY_ORDER = {"معمولی": 0, "نایاب": 1, "خیلی کمیاب": 2, "افسانه‌ای": 3}

START_TEXT = (
    "🍉 به فروتینو خوش اومدی!\n\n"
    "🎰 /گردونه — گرفتن یک میوه، هر ۲ دقیقه\n"
    "🎒 /کیف — دیدن میوه‌ها و سکه‌ها\n"
    "💰 /فروش نام‌میوه — فروش یک عدد میوه\n"
    "🎁 /هدیه نام‌میوه — با ریپلای روی پیام گیرنده\n"
    "🪙 /موجودی — دیدن سکه‌ها\n"
    "📖 /راهنما — راهنمای کامل"
)
HELP_TEXT = (
    "📖 راهنمای فروتینو\n\n"
    "/گردونه : هر ۱۲۰ ثانیه یک میوه شانسی\n"
    "/کیف : دیدن کلکسیون و سکه‌ها\n"
    "/فروش موز موزی : فروش یک عدد موز موزی\n"
    "برای هدیه دادن، روی پیام شخص ریپلای کن و بنویس:\n"
    "/هدیه موز موزی\n"
    "/موجودی : دیدن سکه‌ها\n\n"
    "رده‌ها: معمولی، نایاب، خیلی کمیاب و افسانه‌ای.\n"
    "سکه‌ها و میوه‌ها فقط امتیازهای داخل بازی هستند و ارزش نقدی ندارند."
)


def normalize_name(value: str) -> str:
    return " ".join(value.strip().replace("ي", "ی").replace("ك", "ک").split()).casefold()


def find_fruit(name: str) -> tuple[str, str, str, int, float] | None:
    target = normalize_name(name)
    return next((fruit for fruit in FRUITS if normalize_name(fruit[0]) == target), None)


def connect_db(db_path: Path | str = DB_PATH) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=20)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA busy_timeout=20000")
    con.execute("PRAGMA foreign_keys=ON")
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS players (
            user_id TEXT PRIMARY KEY,
            coins INTEGER NOT NULL DEFAULT 100 CHECK (coins >= 0),
            last_spin REAL NOT NULL DEFAULT 0,
            display_name TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS inventory (
            user_id TEXT NOT NULL,
            fruit_name TEXT NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0),
            PRIMARY KEY (user_id, fruit_name),
            FOREIGN KEY (user_id) REFERENCES players(user_id)
        );
        CREATE TABLE IF NOT EXISTS processed_updates (
            update_id INTEGER PRIMARY KEY,
            processed_at REAL NOT NULL
        );
        """
    )
    return con


@contextmanager
def database(db_path: Path | str = DB_PATH):
    con = connect_db(db_path)
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def ensure_player(con: sqlite3.Connection, user_id: Any, player_name: str = "") -> None:
    con.execute(
        "INSERT OR IGNORE INTO players(user_id, display_name) VALUES(?, ?)",
        (str(user_id), player_name[:80]),
    )
    if player_name:
        con.execute(
            "UPDATE players SET display_name=? WHERE user_id=? AND display_name=''",
            (player_name[:80], str(user_id)),
        )


def get_display_name(user: dict[str, Any]) -> str:
    parts = (str(user.get("first_name", "")).strip(), str(user.get("last_name", "")).strip())
    return " ".join(part for part in parts if part) or str(user.get("username", "")) or "بازیکن"


def parse_command(text: str) -> tuple[str, str] | None:
    text = text.strip()
    if not text.startswith("/"):
        return None
    parts = text.split(maxsplit=1)
    return parts[0].split("@", 1)[0].casefold(), parts[1].strip() if len(parts) > 1 else ""


def add_fruit(con: sqlite3.Connection, user_id: Any, fruit_name: str, amount: int = 1) -> None:
    con.execute(
        """INSERT INTO inventory(user_id, fruit_name, quantity) VALUES(?, ?, ?)
           ON CONFLICT(user_id, fruit_name)
           DO UPDATE SET quantity=quantity+excluded.quantity""",
        (str(user_id), fruit_name, amount),
    )


def render_fruit(fruit: tuple[str, str, str, int, float]) -> str:
    name, emoji, rarity, price, _weight = fruit
    return f"{emoji} {name} · {rarity} · فروش: {price} سکه"


def process_message(
    message: dict[str, Any],
    db_path: Path | str = DB_PATH,
    now: float | None = None,
    update_id: int | None = None,
) -> str | None:
    text = message.get("text")
    sender = message.get("from") or {}
    user_id = sender.get("id")
    if not text or user_id is None or sender.get("is_bot"):
        return None

    parsed = parse_command(str(text))
    if parsed is None:
        return None
    command, argument = parsed
    now = time.time() if now is None else now
    player_name = get_display_name(sender)

    with database(db_path) as con:
        # A long-poll update can be delivered again after a restart if the process
        # stopped before the next getUpdates(offset=...) acknowledgement.
        # Record its ID in the same transaction as the game mutation.
        if update_id is not None:
            inserted = con.execute(
                "INSERT OR IGNORE INTO processed_updates(update_id, processed_at) VALUES(?, ?)",
                (int(update_id), now),
            )
            if inserted.rowcount == 0:
                return None

        ensure_player(con, user_id, player_name)

        if command in ("/start", "/شروع"):
            coins = con.execute(
                "SELECT coins FROM players WHERE user_id=?", (str(user_id),)
            ).fetchone()[0]
            return START_TEXT + f"\n\n🎁 کیف پول شروع بازی: {coins} سکه"

        if command == "/راهنما":
            return HELP_TEXT

        if command == "/گردونه":
            row = con.execute(
                "SELECT last_spin FROM players WHERE user_id=?", (str(user_id),)
            ).fetchone()
            remaining = SPIN_COOLDOWN_SECONDS - (now - float(row[0]))
            if remaining > 0:
                seconds = int(remaining) + 1
                minutes, seconds_part = divmod(seconds, 60)
                if minutes:
                    return f"⏳ گردونه هنوز آماده نیست؛ {minutes} دقیقه و {seconds_part} ثانیه دیگه برگرد."
                return f"⏳ گردونه هنوز آماده نیست؛ {seconds} ثانیه دیگه برگرد."

            chosen = random.choices(FRUITS, weights=[fruit[4] for fruit in FRUITS], k=1)[0]
            add_fruit(con, user_id, chosen[0])
            con.execute(
                "UPDATE players SET last_spin=? WHERE user_id=?", (now, str(user_id))
            )
            return (
                "🎰 گردونه چرخید...\n\n"
                f"🎉 میوه‌ای که گرفتی: {render_fruit(chosen)}\n"
                "🎒 برای دیدن کلکسیونت /کیف رو بزن."
            )

        if command == "/کیف":
            rows = con.execute(
                "SELECT fruit_name, quantity FROM inventory WHERE user_id=? AND quantity>0",
                (str(user_id),),
            ).fetchall()
            coins = con.execute(
                "SELECT coins FROM players WHERE user_id=?", (str(user_id),)
            ).fetchone()[0]
            if not rows:
                return f"🎒 کیفت فعلاً خالیه!\n🪙 موجودی: {coins} سکه\n/گردونه رو امتحان کن."
            quantities = {row["fruit_name"]: int(row["quantity"]) for row in rows}
            ordered = sorted(
                quantities.items(),
                key=lambda item: (RARITY_ORDER.get(FRUIT_BY_NAME[item[0]][2], 99), item[0]),
            )
            lines = [f"🎒 کیف فروتینو\n🪙 موجودی: {coins} سکه\n"]
            for fruit_name, quantity in ordered:
                fruit = FRUIT_BY_NAME[fruit_name]
                lines.append(f"{fruit[1]} {fruit_name} × {quantity} · {fruit[2]}")
            return "\n".join(lines)

        if command == "/موجودی":
            coins = con.execute(
                "SELECT coins FROM players WHERE user_id=?", (str(user_id),)
            ).fetchone()[0]
            return f"🪙 موجودی کیف پولت: {coins} سکه"

        if command == "/فروش":
            fruit = find_fruit(argument)
            if fruit is None:
                return "❌ اسم میوه رو درست وارد کن.\nمثال: /فروش موز موزی"
            row = con.execute(
                "SELECT quantity FROM inventory WHERE user_id=? AND fruit_name=?",
                (str(user_id), fruit[0]),
            ).fetchone()
            if row is None or int(row[0]) < 1:
                return f"❌ {fruit[0]} داخل کیفت نداری."
            con.execute(
                "UPDATE inventory SET quantity=quantity-1 WHERE user_id=? AND fruit_name=?",
                (str(user_id), fruit[0]),
            )
            con.execute(
                "UPDATE players SET coins=coins+? WHERE user_id=?", (fruit[3], str(user_id))
            )
            coins = con.execute(
                "SELECT coins FROM players WHERE user_id=?", (str(user_id),)
            ).fetchone()[0]
            return (
                f"💸 یک عدد {fruit[1]} {fruit[0]} فروختی و {fruit[3]} سکه گرفتی.\n"
                f"🪙 موجودی: {coins} سکه"
            )

        if command == "/هدیه":
            fruit = find_fruit(argument)
            if fruit is None:
                return "❌ اسم میوه رو وارد کن.\nمثال: /هدیه موز موزی\n(روی پیام گیرنده ریپلای کن.)"
            replied = message.get("reply_to_message") or {}
            target = replied.get("from") or {}
            target_id = target.get("id")
            if target_id is None or target.get("is_bot"):
                return "🎁 برای هدیه دادن، روی پیام یک بازیکن واقعی ریپلای کن."
            if str(target_id) == str(user_id):
                return "😅 نمی‌تونی به خودت هدیه بدی!"
            row = con.execute(
                "SELECT quantity FROM inventory WHERE user_id=? AND fruit_name=?",
                (str(user_id), fruit[0]),
            ).fetchone()
            if row is None or int(row[0]) < 1:
                return f"❌ {fruit[0]} داخل کیفت نداری."
            ensure_player(con, target_id, get_display_name(target))
            con.execute(
                "UPDATE inventory SET quantity=quantity-1 WHERE user_id=? AND fruit_name=?",
                (str(user_id), fruit[0]),
            )
            add_fruit(con, target_id, fruit[0])
            return f"🎁 هدیه با موفقیت ارسال شد!\n{fruit[1]} {fruit[0]} به بازیکن هدیه داده شد."

        return "این دستور رو نمی‌شناسم. /راهنما رو ببین."


def api_request(token: str, method: str, payload: dict[str, Any] | None = None) -> Any:
    url = f"{BASE_URL}{token}/{method}"
    payload = payload or {}
    if method in ("getUpdates", "getWebhookInfo", "getMe"):
        query_values = {
            key: json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict)) else value
            for key, value in payload.items()
        }
        query = urllib.parse.urlencode(query_values)
        if query:
            url = f"{url}?{query}"
        request = urllib.request.Request(url, method="GET")
    else:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )

    try:
        with urllib.request.urlopen(request, timeout=POLL_TIMEOUT_SECONDS + 20) as response:
            result = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        safe_message = str(exc).replace(token, "<TOKEN-HIDDEN>")
        raise RuntimeError(f"Bale API request failed: {safe_message}") from None

    if not isinstance(result, dict) or not result.get("ok"):
        description = (
            str(result.get("description", "Unknown Bale API error"))
            if isinstance(result, dict)
            else "Invalid API response"
        )
        raise RuntimeError(description.replace(token, "<TOKEN-HIDDEN>"))
    return result.get("result")


def send_reply(token: str, chat_id: Any, text: str, message_id: Any = None) -> None:
    payload: dict[str, Any] = {"chat_id": chat_id, "text": text}
    if message_id is not None:
        payload["reply_to_message_id"] = message_id
    api_request(token, "sendMessage", payload)


def run() -> None:
    token = os.getenv("BALE_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "متغیر محیطی BALE_BOT_TOKEN تنظیم نشده است؛ توکن را در تنظیمات هاست وارد کن."
        )

    me = api_request(token, "getMe")
    logging.info("Fruitino connected to Bale as @%s", me.get("username", "unknown"))

    webhook = api_request(token, "getWebhookInfo") or {}
    if webhook.get("url"):
        api_request(token, "deleteWebhook", {"drop_pending_updates": False})
        logging.info("Existing webhook removed to enable long polling.")

    offset: int | None = None
    logging.info("Fruitino polling loop started.")
    while True:
        try:
            params: dict[str, Any] = {
                "timeout": POLL_TIMEOUT_SECONDS,
                "limit": 100,
                "allowed_updates": ["message"],
            }
            if offset is not None:
                params["offset"] = offset
            updates = api_request(token, "getUpdates", params) or []
            for update in updates:
                offset = int(update.get("update_id", 0)) + 1
                message = update.get("message")
                if not message:
                    continue
                try:
                    answer = process_message(
                        message,
                        update_id=int(update.get("update_id")) if update.get("update_id") is not None else None,
                    )
                    if answer:
                        chat_id = (message.get("chat") or {}).get("id")
                        if chat_id is not None:
                            send_reply(token, chat_id, answer, message.get("message_id"))
                except Exception:
                    logging.exception("Failed to process an incoming message.")
        except KeyboardInterrupt:
            logging.info("Fruitino stopped by operator.")
            break
        except Exception as exc:
            logging.error("Polling error: %s", str(exc).replace(token, "<TOKEN-HIDDEN>"))
            time.sleep(4)


if __name__ == "__main__":
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(message)s",
    )
    run()
