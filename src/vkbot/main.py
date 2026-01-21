from loguru import logger
from vkbottle import VKAPIError
from vkbottle.bot import Message

from src.core import notify
from src.core.config import settings
from src.core.managers import dialogue_tree, stream_state
from src.vkbot import messages
from src.vkbot.bot import bot
from src.vkbot.utils import get_user_name


def main():
    @bot.labeler.private_message()
    async def pm(message: Message):
        if (
            message.text in ("/start", "/stop")
            and message.from_id in settings.service.admins
        ):
            status = await stream_state.is_online()
            if message.text == "/start" and status:
                return await message.answer(messages.ALREADY_STARTED)
            elif message.text == "/stop" and not status:
                return await message.answer(messages.ALREADY_STOPPED)
            await stream_state.turn()
            if message.text == "/start":
                await message.answer(messages.START)
                await notify.mass_send_execute(
                    map(
                        int,
                        [
                            i
                            for i in (await dialogue_tree.all()).keys()
                            if not i.endswith(":alt")
                        ],
                    ),
                    messages.START_NOTIFICATION,
                )
                return
            return await message.answer(messages.STOP)

        user_key = str(message.from_id)

        current_state = await dialogue_tree.get(user_key)
        if current_state is None:
            current_state = 0

        if current_state in range(3):
            text = messages.MESSAGES[current_state]
            if current_state == 0:
                text = text.format(username=await get_user_name(message.from_id))
            await message.answer(text)
            await dialogue_tree.set(user_key, current_state + 1)
            return

        is_online = bool(await stream_state.is_online())

        if is_online:
            await message.answer(messages.MESSAGES[2])
            return

        alt_key = f"{user_key}:alt"
        alt = await dialogue_tree.get(alt_key)
        try:
            alt = int(alt or 0)
        except Exception:
            alt = 0

        if alt == 0:
            idx = 1
            await dialogue_tree.set(alt_key, 1)
        else:
            idx = 2
            await dialogue_tree.set(alt_key, 0)

        await message.answer(messages.MESSAGES[idx])

    @bot.error_handler.register_error_handler(
        VKAPIError[100], VKAPIError[917], VKAPIError[6]
    )
    async def unwanted_tracebacks_handler(e: VKAPIError):
        pass

    logger.info("Loaded. Starting the bot...")
    return bot
