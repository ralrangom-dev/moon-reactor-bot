
import os
import asyncio
import random
import logging

from telegram import Bot, ReactionTypeEmoji
from telegram.error import (
    Conflict,
    RetryAfter,
    TelegramError,
)

# امضای موردنظر
SIGNATURE = "Delete account"

# ریکشن‌های تصادفی
REACTIONS = ["🍓", "🌚", "💘", "💅", "🐳"]

POLL_TIMEOUT = 20
RETRY_DELAY = 5

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger("moon-reactor")


async def react_to_message(bot, message):
    emoji = random.choice(REACTIONS)

    try:
        await bot.set_message_reaction(
            chat_id=message.chat_id,
            message_id=message.message_id,
            reaction=[
                ReactionTypeEmoji(emoji=emoji)
            ],
        )

        logger.info(
            "پیام %s | ریکشن %s",
            message.message_id,
            emoji,
        )

    except RetryAfter as e:
        logger.warning(
            "محدودیت درخواست: %s ثانیه",
            e.retry_after,
        )

        await asyncio.sleep(
            float(e.retry_after)
        )

    except TelegramError as e:
        logger.error(
            "خطای تلگرام: %s",
            e,
        )

    except Exception:
        logger.exception(
            "خطای نامشخص"
        )


async def run_bot():
    token = os.getenv(
        "BOT_TOKEN",
        "",
    ).strip()

    if not token:
        raise RuntimeError(
            "متغیر BOT_TOKEN تنظیم نشده است."
        )

    bot = Bot(token=token)

    await bot.initialize()

    try:
        me = await bot.get_me()

        logger.info(
            "ربات فعال شد: @%s",
            me.username,
        )

        await bot.delete_webhook(
            drop_pending_updates=False
        )

        offset = None

        while True:
            try:
                updates = await bot.get_updates(
                    offset=offset,
                    timeout=POLL_TIMEOUT,
                    allowed_updates=[
                        "channel_post"
                    ],
                )

                for update in updates:
                    offset = update.update_id + 1

                    message = update.channel_post

                    if message is None:
                        continue

                    # دریافت متن یا کپشن پیام
                    text = (
                        message.text
                        or message.caption
                        or ""
                    )

                    # بررسی امضای پیام
                    if SIGNATURE not in text:
                        logger.info(
                            "پیام %s رد شد؛ "
                            "امضا ندارد.",
                            message.message_id,
                        )

                        continue

                    # پیام دارای امضا
                    await react_to_message(
                        bot,
                        message,
                    )

            except Conflict as e:
                logger.error(
                    "تداخل دریافت پیام: %s",
                    e,
                )

                await asyncio.sleep(15)

            except RetryAfter as e:
                await asyncio.sleep(
                    float(e.retry_after)
                )

            except TelegramError as e:
                logger.error(
                    "خطای تلگرام: %s",
                    e,
                )

                await asyncio.sleep(
                    RETRY_DELAY
                )

            except asyncio.CancelledError:
                raise

            except Exception:
                logger.exception(
                    "خطای پیش‌بینی‌نشده"
                )

                await asyncio.sleep(
                    RETRY_DELAY
                )

    finally:
        await bot.shutdown()


async def main():
    await run_bot()


if __name__ == "__main__":
    asyncio.run(main())
