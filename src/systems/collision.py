from __future__ import annotations

import pygame

from src.physics import PixelCollider


def build_pixel_colliders(
    prop_rects: dict[str, pygame.Rect],
    prop_images: dict[str, pygame.Surface | None],
    solid_rects: list[pygame.Rect] | None = None,
    ignore: set[str] | None = None,
) -> list[PixelCollider]:
    colliders: list[PixelCollider] = []
    ignored = ignore or set()

    for name, rect in prop_rects.items():
        if name in ignored:
            continue
        image = prop_images.get(name)
        if image:
            colliders.append(PixelCollider(image, rect.center))
        else:
            surf = pygame.Surface(rect.size, pygame.SRCALPHA)
            surf.fill((255, 255, 255, 255))
            colliders.append(PixelCollider(surf, rect.center))

    if solid_rects:
        for rect in solid_rects:
            surf = pygame.Surface(rect.size, pygame.SRCALPHA)
            surf.fill((255, 255, 255, 255))
            colliders.append(PixelCollider(surf, rect.center))

    return colliders
