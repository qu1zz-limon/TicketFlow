import asyncio
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import Message
from sqlalchemy import select
from app.database import SessionLocal
from app.models.user import User
from app.tg_Service.telegram_notify import BOT_TOKEN


async def main() -> None:
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def cmd_start(message: Message) -> None:
        parts = (message.text or "").split(maxsplit=1)
        if len(parts) < 2:
            await message.answer(
                "Надішліть <code>/start ваш@email.com</code>, щоб прив'язати акаунт до Telegram."
            )
            return

        email = parts[1].strip().lower()
        with SessionLocal() as db:
            user = db.scalar(select(User).where(User.email == email))
            if not user:
                await message.answer("Користувача з таким email не знайдено.")
                return

            user.tg_id = message.from_user.id
            db.commit()
            await message.answer(f"Акаунт <b>{user.full_name}</b> прив'язано!")

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
