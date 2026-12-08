# فروتینو روی Cloudflare Workers + D1

<badge>Cloudflare deployment created</badge>

**آدرس Worker:** https://fruitino-bale-bot.fruitino-parham.workers.dev/

**صفحه اتصال بله:** https://fruitino-bale-bot.fruitino-parham.workers.dev/setup

**بررسی وضعیت Worker:** https://fruitino-bale-bot.fruitino-parham.workers.dev/health

این Worker در حساب متصل Cloudflare منتشر شده و دیتابیس D1 با محل داده EU ساخته شده است. جداول بازی نیز ایجاد شده‌اند. تنها بخش تکمیل‌نشده، افزودن توکن تازه بات به‌عنوان Secret و ثبت وب‌هوک بله است.

## امکانات
- `/start`، `/گردونه`، `/کیف`، `/فروش`، `/هدیه`، `/موجودی` و `/راهنما`
- ۲۶ میوه با چهار رده کمیابی
- گردونه با محدودیت ۱۲۰ ثانیه برای هر بازیکن
- فروش تکی و هدیه با ریپلای
- ذخیره پایدار اطلاعات در D1
- جلوگیری از پردازش دوباره یک update_id

## تکمیل اتصال بات

1. در داشبورد Cloudflare وارد **Workers & Pages** شو.
2. Worker با نام `fruitino-bale-bot` را باز کن.
3. به **Settings → Variables and Secrets** برو.
4. یک Secret با نام دقیق `BALE_BOT_TOKEN` بساز و توکن جدید بات بله را در آن قرار بده.
5. Save/Deploy کن.
6. آدرس صفحه اتصال بالا را باز کن و همان توکن را در فرم وارد کن. فرم، توکن را در مرورگر ذخیره نمی‌کند؛ Worker آن را با Secret مقایسه می‌کند و سپس `setWebhook` را به API بله می‌فرستد.
7. پس از پیام موفقیت، در بله به بات `/start` بفرست.

**امنیت:** توکنی که قبلاً در گفتگو منتشر شده را باطل کن و از توکن تازه استفاده کن. توکن را در GitHub یا گفتگو قرار نده.

## تنظیمات فنی
- Worker: `fruitino-bale-bot`
- D1: `fruitino-db`
- Binding: `DB`
- D1 jurisdiction: `eu`
- Worker URL: `https://fruitino-bale-bot.fruitino-parham.workers.dev`

## تست
```bash
npm install
npm test
npx wrangler deploy --dry-run
```

این نسخه با وب‌هوک اجرا می‌شود؛ نیازی به روشن ماندن گوشی یا پردازش Python نیست. پلن رایگان Cloudflare سهمیه دارد و استفاده فراتر از سهمیه ممکن است محدود شود.

میوه‌ها و سکه‌ها فقط آیتم مجازی بازی هستند و ارزش نقدی ندارند.
