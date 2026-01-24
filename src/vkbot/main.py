import json
from loguru import logger
from vkbottle import VKAPIError
from vkbottle.bot import Message

from src.core import notify
from src.core.config import settings
from src.core.managers import dialogue_tree, stream_state
from src.vkbot import keyboard, messages
from src.vkbot.bot import bot
from src.vkbot.utils import get_user_name


def get_payload_cmd(message: Message):
    if message.payload is not None:
        payload = message.get_payload_json()
        if not isinstance(payload, dict):
            payload = json.loads(payload or "")
        if isinstance(payload, dict) and "cmd" in payload:
            return payload["cmd"]
    return None


def main():
    @bot.labeler.private_message()
    async def pm(message: Message):
        is_online = bool(await stream_state.is_online())

        if message.from_id in settings.service.admins:
            if message.text not in ("/start", "/stop"):
                return

            if message.text == "/start" and is_online:
                return await message.answer(messages.ALREADY_STARTED, keyboard=keyboard.admin_keyboard(is_online))
            elif message.text == "/stop" and not is_online:
                return await message.answer(messages.ALREADY_STOPPED, keyboard=keyboard.admin_keyboard(is_online))
            kbd = keyboard.admin_keyboard(not is_online)
            await stream_state.turn()
            if message.text == "/start":
                await message.answer(messages.START, keyboard=kbd)
                result = await notify.mass_send_execute(
                    map(
                        int,
                        [
                            i
                            for i in (await dialogue_tree.all()).keys()
                            if not i.endswith(":alt")
                            and i.isdigit()
                            and int(i) not in settings.service.admins
                        ],
                    ),
                    messages.START_NOTIFICATION,
                )
                return await message.answer(
                    f"Рассылка закончена - было отправлено {len([i for i, _ in result.values() if i == 'delivered'])}/{len(result)} сообщений"
                )
            return await message.answer(messages.STOP, keyboard=kbd)

        if cmd := get_payload_cmd(message):
            if cmd == "is_online":
                text = messages.START_NOTIFICATION.format(username=await get_user_name(message.from_id)) if is_online else messages.MESSAGES[1]
            elif cmd == "who_am_i":
                text = messages.MESSAGES[0].format(username=await get_user_name(message.from_id))
            elif cmd == "community":
                text = messages.MESSAGES[2]
            else:
                return
            return await message.answer(text, keyboard=keyboard.user_keyboard())

        user_key = str(message.from_id)

        current_state = await dialogue_tree.get(user_key)
        if current_state is None:
            current_state = 0

        if current_state in range(3):
            text = messages.MESSAGES[current_state]
            if current_state == 0:
                text = text.format(username=await get_user_name(message.from_id))
            await message.answer(text, keyboard=keyboard.user_keyboard())
            await dialogue_tree.set(user_key, current_state + 1)
            return

        if is_online:
            await message.answer(messages.MESSAGES[2], keyboard=keyboard.user_keyboard())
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

        await message.answer(messages.MESSAGES[idx], keyboard=keyboard.user_keyboard())

    @bot.error_handler.register_error_handler(
        VKAPIError[100], VKAPIError[917], VKAPIError[6]
    )
    async def unwanted_tracebacks_handler(e: VKAPIError):
        pass

    logger.info("Loaded. Starting the bot...")
    return bot
