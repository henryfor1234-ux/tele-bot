import logging
import os
import sys
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from optimizer import best_combo, load, rank_all_single, save

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

PLATFORMS = {
    "swiggy": "https://www.swiggy.com",
    "zomato": "https://www.zomato.com",
    "toing":  "Open the Toing app",
}

HELP = (
    "🍔 *Food Coupon Optimizer*\n\n"
    "*/best* `<platform> <cart> [delivery] [other_fees]`\n"
    "  e.g. `/best swiggy 450 40 10`\n\n"
    "*/compare* `platform:cart:delivery:fees ...`\n"
    "  e.g. `/compare swiggy:450:40:10 zomato:470:30:12 toing:430:0:5`\n\n"
    "*/coupons* — list all saved coupons\n"
    "*/addcoupon* `platform CODE flat|percent|free_delivery value min_order cap promo|bank`\n"
    "  e.g. `/addcoupon zomato ZOM100 flat 100 249 100 promo`\n"
    "*/delcoupon* `CODE` — delete a coupon"
)


def parse_nums(values):
    nums = [float(x) for x in values]
    if not nums or nums[0] <= 0:
        raise ValueError("Cart must be > 0")
    delivery = nums[1] if len(nums) > 1 else 0.0
    fees = nums[2] if len(nums) > 2 else 0.0
    if delivery < 0 or fees < 0:
        raise ValueError("Fees cannot be negative")
    return nums[0], delivery, fees


async def start(u: Update, c: ContextTypes.DEFAULT_TYPE):
    await u.message.reply_text(HELP, parse_mode="Markdown")


async def coupons_cmd(u: Update, c: ContextTypes.DEFAULT_TYPE):
    coupons = load()
    if not coupons:
        return await u.message.reply_text("No coupons loaded.")
    lines = ["📋 *Saved Coupons*"]
    for x in coupons:
        t = x["type"]
        val = (
            f"₹{x['value']:.0f} off"
            if t == "flat"
            else (f"{x['value']:.0f}% off (cap ₹{x.get('cap', '-')})" if t == "percent" else "Free delivery")
        )
        lines.append(
            f"• *{x['platform'].title()}* `{x['code']}` — {val}, min ₹{x.get('min_order', 0):.0f} [{x.get('stack', 'promo')}]"
        )
    await u.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def add_coupon(u: Update, c: ContextTypes.DEFAULT_TYPE):
    if len(c.args) < 7:
        return await u.message.reply_text(
            "Usage:\n`/addcoupon platform CODE flat|percent|free_delivery value min_order cap promo|bank`",
            parse_mode="Markdown",
        )
    try:
        plat = c.args[0].lower()
        code = c.args[1].upper()
        ctype = c.args[2].lower()
        val, min_ord, cap = float(c.args[3]), float(c.args[4]), float(c.args[5])
        stack = c.args[6].lower()
        assert plat in PLATFORMS and ctype in ("flat", "percent", "free_delivery") and stack in ("promo", "bank")
    except Exception:
        return await u.message.reply_text("Invalid arguments. Check platform, type, numbers, and promo/bank.")

    coupons = load()
    coupons.append({
        "platform": plat, "code": code, "type": ctype,
        "value": val, "min_order": min_ord, "cap": cap,
        "stack": stack, "note": "Added via bot",
    })
    save(coupons)
    await u.message.reply_text(f"✅ Added `{code}` for *{plat.title()}*.", parse_mode="Markdown")


async def del_coupon(u: Update, c: ContextTypes.DEFAULT_TYPE):
    if not c.args:
        return await u.message.reply_text("Usage: `/delcoupon CODE`", parse_mode="Markdown")
    target = c.args[0].upper()
    coupons = load()
    updated = [x for x in coupons if x.get("code", "").upper() != target]
    if len(updated) == len(coupons):
        return await u.message.reply_text(f"Code `{target}` not found.", parse_mode="Markdown")
    save(updated)
    await u.message.reply_text(f"🗑 Deleted `{target}`.", parse_mode="Markdown")


async def best(u: Update, c: ContextTypes.DEFAULT_TYPE):
    try:
        p = c.args[0].lower()
        assert p in PLATFORMS
        cart, delivery, fees = parse_nums(c.args[1:])
    except Exception:
        return await u.message.reply_text("Usage: `/best swiggy 450 40 10`", parse_mode="Markdown")

    coupons = load()
    res = best_combo(p, cart, delivery, fees, coupons)
    singles = rank_all_single(p, cart, delivery, fees, coupons)[:4]

    lines = [f"🏆 *{p.title()}* Best Combo: `{res.label}`", f"Save *₹{res.discount:.0f}* → Pay *₹{res.total:.0f}*"]
    for tip in res.tips:
        lines.append(f"💡 {tip}")
    if singles:
        lines.append("\n*Single offers:*")
        for code, disc, tot, stack, _ in singles:
            lines.append(f"• `{code}` [{stack}] — save ₹{disc:.0f}, pay ₹{tot:.0f}")
    lines.append(f"\n🔗 {PLATFORMS[p]}")
    await u.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def compare(u: Update, c: ContextTypes.DEFAULT_TYPE):
    coupons, winners = load(), []
    try:
        for arg in c.args:
            parts = arg.split(":")
            p = parts[0].lower()
            assert p in PLATFORMS
            cart, delivery, fees = parse_nums(parts[1:])
            winners.append(best_combo(p, cart, delivery, fees, coupons))
        assert winners
    except Exception:
        return await u.message.reply_text(
            "Usage: `/compare swiggy:450:40:10 zomato:470:30:12 toing:430:0:5`",
            parse_mode="Markdown",
        )

    winners.sort(key=lambda r: r.total)
    lines = ["🥇 *CHEAPEST OPTION:*"]
    for i, r in enumerate(winners):
        prefix = "🏆" if i == 0 else "•"
        lines.append(f"{prefix} *{r.platform.title()}*: `{r.label}` → Save ₹{r.discount:.0f}, Pay *₹{r.total:.0f}*")
        for tip in r.tips:
            lines.append(f"   💡 {tip}")
    await u.message.reply_text("\n".join(lines), parse_mode="Markdown")


def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        print("Error: BOT_TOKEN environment variable is not set.", file=sys.stderr)
        sys.exit(1)

    app = Application.builder().token(token).build()
    for name, handler in [
        ("start", start),
        ("help", start),
        ("coupons", coupons_cmd),
        ("addcoupon", add_coupon),
        ("delcoupon", del_coupon),
        ("best", best),
        ("compare", compare),
    ]:
        app.add_handler(CommandHandler(name, handler))

    logging.info("Coupon Optimizer Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
