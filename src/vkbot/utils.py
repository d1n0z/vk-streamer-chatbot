from src.core.config import api


async def get_user_name(user_id: int) -> str | None:
    name = await api.users.get(user_ids=[user_id])
    try:
        return name[0].first_name
    except Exception:
        return name[0].nickname
