"""
SorinFlow CRM — the message about one listing, by Telegram and by e-mail.

Two things ask for it: the «اطلاع‌رسانی» button on a lead, and every new
listing of a scrape.
"""
from loguru import logger

from app.config import get_settings
from app.models.property import Property
from app.models.lead import Lead
from app.services import email_service, email_templates

settings = get_settings()


def _format_price(price: int | None) -> str:
    if not price:
        return "توافقی"
    return f"{price:,} تومان"


def _build_message(prop: Property, lead: Lead) -> str:
    price_label = "قیمت اجاره" if prop.listing_type == "rent" else "قیمت"
    price_val = _format_price(prop.rent_price or prop.total_price or prop.price)

    lines = [
        "🏠 آگهی جدید اسکرپ شد",
        "",
        f"📌 عنوان: {prop.title}",
        f"🏙 شهر: {prop.city_name or '—'}",
        f"📂 دسته: {prop.category_name or '—'}",
        f"💰 {price_label}: {price_val}",
    ]
    if prop.area:
        lines.append(f"📐 متراژ: {prop.area} متر")
    if prop.rooms is not None:
        lines.append(f"🛏 اتاق: {prop.rooms}")
    if prop.phone_number:
        lines.append(f"📞 شماره: {prop.phone_number}")
    lines += [
        f"🔗 لینک: {prop.url}",
        f"🔖 تگ: {prop.tag_number}",
        f"🆔 لید: #{lead.id}",
    ]
    return "\n".join(lines)


async def send_telegram(prop: Property, lead: Lead, db=None) -> bool:
    """To the chats of the environment. With `db` the ones saved in the panel count too."""
    from app.services.backup_service import chat_ids, resolve_route, resolve_telegram, tg_request

    cfg = await resolve_telegram(db)
    if not cfg["token"] or not cfg["chat_id"]:
        logger.debug("Telegram not configured, skipping notification")
        return False

    message, sent = _build_message(prop, lead), False
    try:
        # the same way out the backup uses: Telegram is blocked from this server
        route = await resolve_route(db)
        # several chats, or the @name of a channel
        for chat in chat_ids(cfg["chat_id"]) or [cfg["chat_id"]]:
            resp, _ = await tg_request(cfg["token"], "sendMessage", route, timeout=10, json={
                "chat_id": chat,
                "text": message,
                "disable_web_page_preview": True,
            })
            if resp.status_code == 200:
                logger.info(f"Telegram notification sent for lead #{lead.id}")
                sent = True
            else:
                logger.warning(f"Telegram API returned {resp.status_code}: {resp.text}")
    except Exception as e:
        logger.error(f"Telegram notification failed for lead #{lead.id}: {e}")
    return sent


async def send_email(prop: Property, lead: Lead, db=None) -> bool:
    """To NOTIFICATION_EMAIL, through the mail server of the environment or the panel."""
    recipient = (settings.notification_email or "").strip()
    if not recipient:
        logger.debug("Email not configured, skipping notification")
        return False
    subject, html, text = email_templates.notification(
        f"آگهی جدید: {(prop.title or '')[:60]}", _build_message(prop, lead),
        cta_label="دیدن آگهی", cta_url=prop.url or "")
    return bool((await email_service.send(recipient, subject, html, text, db=db)).get("success"))


async def notify(prop: Property, lead: Lead, db, *, asked: bool) -> str:
    """Send on every channel that is set up.

    `asked`: somebody pressed the button, so the chats saved on the backup screen
    count. Without it only the environment's do. Whoever gave the panel a chat
    for the nightly file did not ask for a message with every listing of a scrape.

    Returns comma-separated names of channels that succeeded, or 'none'.
    """
    channels = []
    if await send_telegram(prop, lead, db if asked else None):
        channels.append("telegram")
    if await send_email(prop, lead, db):
        channels.append("email")

    return ",".join(channels) or "none"
