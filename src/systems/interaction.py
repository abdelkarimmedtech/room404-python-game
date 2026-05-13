from __future__ import annotations

import pygame


class InteractionManager:
    def __init__(
        self,
        targets: dict[str, pygame.Rect],
        extra_targets: dict[str, pygame.Rect] | None = None,
    ) -> None:
        self.targets = targets
        self.extra_targets = extra_targets or {}
        self.near_target: str | None = None

    def update(self, player_rect: pygame.Rect, facing: pygame.Vector2) -> None:
        self.near_target = None
        sensor = self._interaction_sensor(player_rect, facing)

        for name, rect in self.targets.items():
            interaction_zone = rect.inflate(10, 10)
            if name == "chair":
                interaction_zone = rect.inflate(24, 24)
            if sensor.colliderect(interaction_zone):
                self.near_target = name
                return

        for name, rect in self.extra_targets.items():
            if sensor.colliderect(rect):
                self.near_target = name
                return

    def _interaction_sensor(
        self, player_rect: pygame.Rect, facing: pygame.Vector2
    ) -> pygame.Rect:
        size = (26, 18)
        offset = 16
        if abs(facing.x) > abs(facing.y):
            if facing.x >= 0:
                return pygame.Rect(
                    player_rect.right + offset,
                    player_rect.centery - size[1] // 2,
                    size[0],
                    size[1],
                )
            return pygame.Rect(
                player_rect.left - offset - size[0],
                player_rect.centery - size[1] // 2,
                size[0],
                size[1],
            )
        if facing.y >= 0:
            return pygame.Rect(
                player_rect.centerx - size[1] // 2,
                player_rect.bottom + offset,
                size[1],
                size[0],
            )
        return pygame.Rect(
            player_rect.centerx - size[1] // 2,
            player_rect.top - offset - size[0],
            size[1],
            size[0],
        )
