import html
import os
from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

BOT_TOKEN = os.getenv(
    "TELEGRAM_BOT_TOKEN",
    "9039234180:AAHV34mwTG0wR1FP2hyZU_1X4k8Ni9BqR2A",
)
APP_BASE_URL = os.getenv("APP_BASE_URL", "http://127.0.0.1:8001")


async def notify_ticket_status_changes(
    tg_id: int | None = None,
    telegram_id: int | None = None,
    order_id: int = 0,
    order_title: str = "",
    new_status: str = "",
    master_name: str | None = None,
    master_note: str | None = None,
) -> None:
    chat_id = tg_id if tg_id is not None else telegram_id
    if not chat_id:
        return

    safe_title = html.escape(str(order_title))
    safe_status = html.escape(str(new_status).replace("_", " ").title())
    safe_master = (
        html.escape(str(master_name)) if master_name else "Assigned Specialist"
    )

    lines = [
        f"🔔 <b>Order #{order_id} Updated</b>",
        "",
        f"📋 <b>Order:</b> {safe_title}",
        f"📌 <b>Status:</b> <code>{safe_status}</code>",
        f"🛠 <b>Master:</b> {safe_master}",
    ]

    if master_note and str(master_note).strip():
        safe_note = html.escape(str(master_note).strip())
        lines.extend([
            "",
            "💬 <b>Master's Note:</b>",
            f"<blockquote>{safe_note}</blockquote>",
        ])

    lines.extend([
        "",
        f'🔗 <a href="{APP_BASE_URL}/orders/{order_id}">View Order Details</a>',
    ])

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    try:
        await bot.send_message(
            chat_id=int(chat_id),
            text="\n".join(lines),
            disable_web_page_preview=True,
        )
    finally:
        await bot.session.close()