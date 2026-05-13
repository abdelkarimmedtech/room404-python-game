from __future__ import annotations


class GameState:
    def __init__(self) -> None:
        self.current_level = 1
        self.inventory_local: list[str] = []
        self.inventory_master: list[str] = []
        self.puzzles_solved: dict[str, bool] = {}
        self.flags: dict[str, bool] = {}
