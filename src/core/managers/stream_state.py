from .base.json_manager import BaseJSONManager


class StreamStateManager(BaseJSONManager):
    def __init__(self):
        super().__init__("data/stream_state.json")

    async def init(self):
        if not await self.exists("state"):
            await self.set("state", "offline")

    async def turn(self):
        await self.set("state", "offline" if await self.get("state", "offline") == "online" else "online")

    async def is_online(self):
        return await self.get("state", "offline") == "online"
