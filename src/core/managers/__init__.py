from src.core.managers.stream_state import StreamStateManager
from src.core.managers.dialogue_tree import DialogueTreeManager

__ALL__ = [
    dialogue_tree := DialogueTreeManager(),
    stream_state := StreamStateManager(),
]

async def init():
    for manager in __ALL__:
        if hasattr("init", manager):
            await manager.init()
