import {
  FRUITS,
  RARITY_ORDER,
  chooseFruit,
  describeFruit,
  findFruit,
  parseCommand
} from "./game.js";

const BALE_API = "https://tapi.bale.ai/bot";
const SPIN_COOLDOWN = 120;

const SCHEMA = `
CREATE TABLE IF NOT EXISTS players (
  user_id TEXT PRIMARY KEY,
  coins INTEGER NOT NULL DEFAULT 100,
  last_spin INTEGER NOT NULL DEFAULT 0,
  display_name TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS inventory (
  user_id TEXT NOT NULL,
  fruit_name TEXT NOT NULL,
  quantity INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (user_id, fruit_name)
);
CREATE TABLE IF NOT EXISTS processed_updates (
  update_id INTEGER PRIMARY KEY,
  processed_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS settings (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_inventory_user ON inventory(user_id);
`;

const START_TEXT =
  "🍉 به فروتینو خوش اومدی!\n\n" +
  "🎰 /گردونه — گرفتن یک میوه، هر ۲ دقیقه\n" +
  "🎒 /کیف — دیدن میوه‌ها و سکه‌ها\n" +
  "💰 /فروش نام‌میوه — فروش یک عدد میوه\n" +
  "🎁 /هدیه نام‌میوه — با ریپلای روی پیام گیرنده\n" +
  "🪙 /موجودی — دیدن سکه‌ها\n" +
  "📖 /راهنما — راهنمای کامل";

const HELP_TEXT =
  "📖 راهنمای فروتینو\n\n" +
  "/گردونه : هر ۱۲۰ ثانیه یک میوه شانسی\n" +
  "/کیف : دیدن کلکسیون و سکه‌ها\n" +
  "/فروش موز موزی : فروش یک عدد موز موزی\n" +
  "برای هدیه دادن، روی پیام شخص ریپلای کن و بنویس:\n" +
  "/هدیه موز موزی\n" +
  "/موجودی : دیدن سکه‌ها\n\n" +
  "رده‌ها: معمولی، نایاب، خیلی کمیاب و افسانه‌ای.\n" +
  "همه سکه‌ها و میوه‌ها آیتم مجازی داخل بازی هستند.";

async function ensureSchema(db) {
  await db.exec(SCHEMA);
}

async function ensurePlayer(db, userId, displayName = "") {
  await db.prepare(
    "INSERT OR IGNORE INTO players(user_id, display_name) VALUES(?, ?)"
  ).bind(String(userId), String(displayName).slice(0, 80)).run();
}

async function addFruit(db, userId, fruitName, amount = 1) {
  await db.prepare(`
    INSERT INTO inventory(user_id, fruit_name, quantity) VALUES(?, ?, ?)
    ON CONFLICT(user_id, fruit_name)
    DO UPDATE SET quantity = quantity + excluded.quantity
  `).bind(String(userId), fruitName, amount).run();
}

function displayName(user) {
  const full = [user.first_name, user.last_name].filter(Boolean).join(" ").trim();
  return full || user.username || "بازیکن";
}

function renderFruit(fruit) {
  return `${fruit.emoji} ${fruit.name} · ${fruit.rarity} · فروش: ${fruit.price} سکه`;
}

async function processMessage(db, message, now = Math.floor(Date.now() / 1000)) {
  const sender = message?.from;
  if (!sender?.id || sender.is_bot) return null;
  const parsed = parseCommand(message.text);
  if (!parsed) return null;

  const userId = String(sender.id);
  const command = parsed.command;
  const argument = parsed.argument;
  await ensurePlayer(db, userId, displayName(sender));

  if (command === "/start" || command === "/شروع") {
    const row = await db.prepare("SELECT coins FROM players WHERE user_id = ?")
      .bind(userId).first();
    return START_TEXT + `\n\n🎁 کیف پول شروع بازی: ${row.coins} سکه`;
  }

  if (command === "/راهنما") return HELP_TEXT;

  if (command === "/گردونه") {
    const update = await db.prepare(`
      UPDATE players SET last_spin = ?
      WHERE user_id = ? AND last_spin <= ?
    `).bind(now, userId, now - SPIN_COOLDOWN).run();

    if (update.meta.changes !== 1) {
      const row = await db.prepare("SELECT last_spin FROM players WHERE user_id = ?")
        .bind(userId).first();
      const remaining = Math.max(1, SPIN_COOLDOWN - (now - row.last_spin));
      const minutes = Math.floor(remaining / 60);
      const seconds = remaining % 60;
      return minutes
        ? `⏳ گردونه هنوز آماده نیست؛ ${minutes} دقیقه و ${seconds} ثانیه دیگه برگرد.`
        : `⏳ گردونه هنوز آماده نیست؛ ${seconds} ثانیه دیگه برگرد.`;
    }

    const fruit = chooseFruit();
    await addFruit(db, userId, fruit.name);
    return `🎰 گردونه چرخید...\n\n🎉 میوه‌ای که گرفتی: ${renderFruit(fruit)}\n🎒 برای دیدن کلکسیونت /کیف رو بزن.`;
  }

  if (command === "/کیف") {
    const [rows, wallet] = await Promise.all([
      db.prepare("SELECT fruit_name, quantity FROM inventory WHERE user_id = ? AND quantity > 0")
        .bind(userId).all(),
      db.prepare("SELECT coins FROM players WHERE user_id = ?").bind(userId).first()
    ]);
    if (!rows.results.length) {
      return `🎒 کیفت فعلاً خالیه!\n🪙 موجودی: ${wallet.coins} سکه\n/گردونه رو امتحان کن.`;
    }
    const ordered = rows.results.sort((a, b) => {
      const fa = findFruit(a.fruit_name);
      const fb = findFruit(b.fruit_name);
      return (RARITY_ORDER[fa.rarity] - RARITY_ORDER[fb.rarity]) ||
        fa.name.localeCompare(fb.name, "fa");
    });
    const lines = [`🎒 کیف فروتینو\n🪙 موجودی: ${wallet.coins} سکه\n`];
    for (const item of ordered) {
      const fruit = findFruit(item.fruit_name);
      lines.push(`${fruit.emoji} ${fruit.name} × ${item.quantity} · ${fruit.rarity}`);
    }
    return lines.join("\n");
  }

  if (command === "/موجودی") {
    const row = await db.prepare("SELECT coins FROM players WHERE user_id = ?")
      .bind(userId).first();
    return `🪙 موجودی کیف پولت: ${row.coins} سکه`;
  }

  if (command === "/فروش") {
    const fruit = findFruit(argument);
    if (!fruit) return "❌ اسم میوه رو درست وارد کن.\nمثال: /فروش موز موزی";

    const result = await db.batch([
      db.prepare(`
        UPDATE inventory SET quantity = quantity - 1
        WHERE user_id = ? AND fruit_name = ? AND quantity > 0
      `).bind(userId, fruit.name),
      db.prepare(`
        UPDATE players SET coins = coins + ?
        WHERE user_id = ? AND changes() = 1
      `).bind(fruit.price, userId)
    ]);
    if (result[0].meta.changes !== 1) return `❌ ${fruit.name} داخل کیفت نداری.`;
    const wallet = await db.prepare("SELECT coins FROM players WHERE user_id = ?")
      .bind(userId).first();
    return `💸 یک عدد ${fruit.emoji} ${fruit.name} فروختی و ${fruit.price} سکه گرفتی.\n🪙 موجودی: ${wallet.coins}`;
  }

  if (command === "/هدیه") {
    const fruit = findFruit(argument);
    if (!fruit) {
      return "❌ اسم میوه رو وارد کن.\nمثال: /هدیه موز موزی\n(روی پیام گیرنده ریپلای کن.)";
    }
    const target = message.reply_to_message?.from;
    if (!target?.id || target.is_bot) {
      return "🎁 برای هدیه دادن، روی پیام یک بازیکن واقعی ریپلای کن.";
    }
    if (String(target.id) === userId) return "😅 نمی‌تونی به خودت هدیه بدی!";

    await ensurePlayer(db, target.id, displayName(target));
    const result = await db.batch([
      db.prepare(`
        UPDATE inventory SET quantity = quantity - 1
        WHERE user_id = ? AND fruit_name = ? AND quantity > 0
      `).bind(userId, fruit.name),
      db.prepare(`
        INSERT INTO inventory(user_id, fruit_name, quantity)
        SELECT ?, ?, 1 WHERE changes() = 1
        ON CONFLICT(user_id, fruit_name)
        DO UPDATE SET quantity = quantity + 1
      `).bind(String(target.id), fruit.name)
    ]);
    if (result[0].meta.changes !== 1) return `❌ ${fruit.name} داخل کیفت نداری.`;
    return `🎁 هدیه با موفقیت ارسال شد!\n${fruit.emoji} ${fruit.name} به بازیکن هدیه داده شد.`;
  }

  return "این دستور رو نمی‌شناسم. /راهنما رو ببین.";
}

async function baleCall(token, method, payload) {
  const response = await fetch(`${BALE_API}${token}/${method}`, {
    method: "POST",
    headers: { "content-type": "application/json; charset=utf-8" },
    body: JSON.stringify(payload)
  });
  const result = await response.json();
  if (!response.ok || !result?.ok) {
    throw new Error(result?.description || `Bale API error: HTTP ${response.status}`);
  }
  return result.result;
}

function setupPage() {
  return `<!doctype html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>راه‌اندازی فروتینو</title>
<style>
body{font-family:system-ui,sans-serif;background:#101827;color:#f8fafc;max-width:560px;margin:9vh auto;padding:24px}
main{background:#1e293b;border:1px solid #334155;border-radius:18px;padding:24px}
input,button{box-sizing:border-box;width:100%;padding:14px;border-radius:10px;font:inherit;margin-top:12px}
input{background:#0f172a;color:#fff;border:1px solid #475569}
button{border:0;background:#22c55e;color:#052e16;font-weight:700;cursor:pointer}
small{color:#cbd5e1;line-height:1.9}#status{white-space:pre-wrap;margin-top:16px}
</style>
</head>
<body><main>
<h2>🍉 راه‌اندازی فروتینو</h2>
<p>توکن جدید بات را وارد کن تا وب‌هوک به بله وصل شود.</p>
<small>توکن فقط برای بررسی و ثبت وب‌هوک به سرور ارسال می‌شود و در دیتابیس ذخیره نمی‌شود. توکن را در این گفتگو نفرست.</small>
<form id="setup">
<input id="token" type="password" autocomplete="off" placeholder="توکن جدید بله" required>
<button type="submit">اتصال بات به بله</button>
</form>
<div id="status"></div>
<script>
document.getElementById("setup").addEventListener("submit", async (event) => {
  event.preventDefault();
  const status = document.getElementById("status");
  const token = document.getElementById("token").value;
  status.textContent = "در حال ثبت وب‌هوک...";
  try {
    const response = await fetch("/setup", {
      method: "POST",
      headers: {"content-type": "application/json"},
      body: JSON.stringify({token})
    });
    const result = await response.json();
    if (!response.ok || !result.ok) throw new Error(result.error || "اتصال ناموفق بود.");
    document.getElementById("token").value = "";
    status.textContent = "✅ فروتینو به بله متصل شد. حالا در بله دستور /start را برای بات بفرست.";
  } catch (error) {
    status.textContent = "❌ " + error.message;
  }
});
</script>
</main></body></html>`;
}

async function setupWebhook(request, env) {
  if (!env.BALE_BOT_TOKEN) {
    return Response.json({ ok: false, error: "اول Secret با نام BALE_BOT_TOKEN را در تنظیمات Worker اضافه کن." }, { status: 503 });
  }
  let body;
  try {
    body = await request.json();
  } catch {
    return Response.json({ ok: false, error: "درخواست نامعتبر است." }, { status: 400 });
  }
  if (typeof body.token !== "string" || body.token !== env.BALE_BOT_TOKEN) {
    return Response.json({ ok: false, error: "توکن واردشده با Secret ذخیره‌شده مطابقت ندارد." }, { status: 401 });
  }

  await ensureSchema(env.DB);
  let setting = await env.DB.prepare("SELECT value FROM settings WHERE key = 'webhook_path'").first();
  if (!setting) {
    const bytes = new Uint8Array(32);
    crypto.getRandomValues(bytes);
    const pathSecret = Array.from(bytes, byte => byte.toString(16).padStart(2, "0")).join("");
    await env.DB.prepare(
      "INSERT OR IGNORE INTO settings(key, value) VALUES('webhook_path', ?)"
    ).bind(pathSecret).run();
    setting = await env.DB.prepare("SELECT value FROM settings WHERE key = 'webhook_path'").first();
  }

  const webhookUrl = new URL(`/hook/${setting.value}`, request.url).toString();
  await baleCall(env.BALE_BOT_TOKEN, "setWebhook", { url: webhookUrl });
  return Response.json({ ok: true, message: "Webhook registered." });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (request.method === "GET" && url.pathname === "/health") {
      const tokenConfigured = typeof env.BALE_BOT_TOKEN === "string" && env.BALE_BOT_TOKEN.trim().length > 0;
      const d1Bound = Boolean(env.DB);
      let databaseReady = false;
      if (d1Bound) {
        try {
          const table = await env.DB.prepare(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'players'"
          ).first();
          databaseReady = Boolean(table);
        } catch {
          databaseReady = false;
        }
      }
      const ok = tokenConfigured && d1Bound && databaseReady;
      return Response.json({
        ok,
        worker: "online",
        baleBotTokenConfigured: tokenConfigured,
        d1Bound,
        databaseReady
      }, { status: ok ? 200 : 503 });
    }

    if (request.method === "GET" && url.pathname === "/") {
      return new Response("Fruitino is ready. Open /setup to connect your Bale bot.", {
        headers: { "content-type": "text/plain; charset=utf-8" }
      });
    }

    if (request.method === "GET" && url.pathname === "/setup") {
      return new Response(setupPage(), {
        headers: {
          "content-type": "text/html; charset=utf-8",
          "cache-control": "no-store",
          "x-content-type-options": "nosniff"
        }
      });
    }

    if (request.method === "POST" && url.pathname === "/setup") {
      try {
        return await setupWebhook(request, env);
      } catch (error) {
        console.error("Webhook setup failed:", error?.message || "unknown error");
        return Response.json({ ok: false, error: "ثبت وب‌هوک ناموفق بود. تنظیمات Worker و وضعیت API بله را بررسی کن." }, { status: 502 });
      }
    }

    if (request.method !== "POST" || !url.pathname.startsWith("/hook/")) {
      return new Response("Not found", { status: 404 });
    }

    try {
      await ensureSchema(env.DB);
      const setting = await env.DB.prepare(
        "SELECT value FROM settings WHERE key = 'webhook_path'"
      ).first();
      if (!setting || url.pathname !== `/hook/${setting.value}`) {
        return new Response("Not found", { status: 404 });
      }

      const update = await request.json();
      if (!Number.isSafeInteger(update?.update_id)) return new Response("OK");
      const message = update.message;
      if (!message) return new Response("OK");

      const accepted = await env.DB.prepare(
        "INSERT OR IGNORE INTO processed_updates(update_id, processed_at) VALUES(?, ?)"
      ).bind(update.update_id, Math.floor(Date.now() / 1000)).run();
      if (accepted.meta.changes !== 1) return new Response("OK");

      const answer = await processMessage(env.DB, message);
      if (answer && message.chat?.id) {
        try {
          await baleCall(env.BALE_BOT_TOKEN, "sendMessage", {
            chat_id: message.chat.id,
            text: answer,
            reply_to_message_id: message.message_id
          });
        } catch (error) {
          // Keep the update marked as processed to avoid double-spinning or double-selling.
          console.error("Could not send Bale reply:", error?.message || "unknown error");
        }
      }
      return new Response("OK");
    } catch (error) {
      console.error("Webhook handler failed:", error?.message || "unknown error");
      return new Response("Temporary error", { status: 500 });
    }
  }
};
