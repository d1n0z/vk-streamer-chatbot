from vkbottle import Text, Keyboard, KeyboardButtonColor


def user_keyboard():
    kb = Keyboard(inline=False)

    kb.add(
        Text("Стрим идёт?", {"cmd": "is_online"}),
        KeyboardButtonColor.PRIMARY,
    )
    kb.add(
        Text("Кто я?", {"cmd": "who_am_i"}),
        KeyboardButtonColor.PRIMARY,
    )
    kb.add(
        Text("Сообщество", {"cmd": "community"}),
        KeyboardButtonColor.PRIMARY,
    )

    return kb.get_json()


def admin_keyboard(is_online):
    kb = Keyboard(inline=False)

    kb.add(
        Text("/stop" if is_online else "/start"),
        KeyboardButtonColor.NEGATIVE if is_online else KeyboardButtonColor.POSITIVE,
    )

    return kb.get_json()
