from .base.json_manager import BaseJSONManager


class DialogueTreeManager(BaseJSONManager):
    def __init__(self):
        super().__init__("data/dialogue_tree.json")
