import asyncio
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from sqlalchemy import select
from app.database import SessionLocal
from app.models.order import Order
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
                "Send <code>/start ваш@email.com</code>, to connect your account to Telegram."
            )
            return

        email = parts[1].strip().lower()
        with SessionLocal() as db:
            user = db.scalar(select(User).where(User.email == email))
            if not user:
                await message.answer("No account found with that email.")
                return

            user.tg_id = message.from_user.id
            db.commit()
            await message.answer(f"Account <b>{user.full_name}</b> is connected!")

        @dp.message(Command("unlink"))
        async def cmd_unlink(message: Message) -> None:
            with SessionLocal() as db:
                user = db.scalar(select(User).where(User.tg_id == message.from_user.id))
                if not user:
                    await message.answer("Цей Telegram-акаунт ще не прив'язано.")
                    return

                user.tg_id = None
                db.commit()
                await message.answer(f"Акаунт <b>{user.full_name}</b> відв'язано від Telegram.")

        try:
            await dp.start_polling(bot)
        finally:
            await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())