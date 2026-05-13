from __future__ import annotations

import pygame


class Scene:
    def __init__(self) -> None:
        self.completed = False
        self.master_item: str | None = None

    def handle_event(self, event: pygame.event.Event) -> None:
        pass

    def update(self, dt: float) -> None:
        pass

    def draw(self, screen: pygame.Surface) -> None:
        pass
