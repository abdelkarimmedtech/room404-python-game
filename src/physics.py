from __future__ import annotations

import pygame


class PixelCollider:
    def __init__(self, image: pygame.Surface, world_pos: tuple[int, int]) -> None:
        self.image = image
        self.rect = image.get_rect(center=world_pos)
        self.mask = pygame.mask.from_surface(image)

    def check_collision(
        self,
        other_rect: pygame.Rect,
        other_mask: pygame.mask.Mask | None = None,
    ) -> bool:
        if not self.rect.colliderect(other_rect):
            return False
        if other_mask is None:
            other_mask = pygame.mask.Mask(other_rect.size)
            other_mask.fill()
        offset_x = other_rect.x - self.rect.x
        offset_y = other_rect.y - self.rect.y
        return self.mask.overlap(other_mask, (offset_x, offset_y)) is not None

    def draw_outline(
        self, screen: pygame.Surface, color: tuple[int, int, int] = (255, 0, 255)
    ) -> None:
        points = self.mask.outline()
        if not points:
            return
        world_points = [(p[0] + self.rect.x, p[1] + self.rect.y) for p in points]
        if len(world_points) > 2:
            pygame.draw.lines(screen, color, True, world_points, 2)
