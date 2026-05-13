from __future__ import annotations

from pathlib import Path
import pygame

from src.assets import asset_path, load_image
from src.physics import PixelCollider


class Player:
    def __init__(
        self,
        screen_size: tuple[int, int],
        start_pos: tuple[int, int],
        speed: float = 220.0,
        frames: dict[str, list[pygame.Surface]] | None = None,
    ) -> None:
        self.screen_size = screen_size
        self.speed = speed
        self.frames = frames or self.load_default_frames()

        self.direction = "down"
        self.facing = pygame.Vector2(0, 1)
        self.anim_index = 0
        self.anim_timer = 0.0
        self.anim_rate = 0.12

        self.image = self.frames["idle"][0]
        self.rect = self.image.get_rect(midbottom=start_pos)

    @staticmethod
    def load_default_frames(
        target_size: tuple[int, int] = (64, 64)
    ) -> dict[str, list[pygame.Surface]]:
        def load_set(folder: str, prefix: str) -> list[pygame.Surface]:
            frames: list[pygame.Surface] = []
            for i in range(1, 5):
                path = asset_path(
                    "sprites",
                    "player_julia",
                    "split",
                    folder,
                    f"{prefix}_{i}.png",
                )
                if Path(path).exists():
                    raw = load_image(path)
                    crop = raw.get_bounding_rect()
                    trimmed = raw.subsurface(crop).copy()
                    frames.append(pygame.transform.scale(trimmed, target_size))
            return frames

        idle = load_set("Julia-Idle", "Julia-Idle")
        down = load_set("Julia_walk_Foward", "Julia_walk_Foward")
        up = load_set("Julia_walk_Up", "Julia_walk_Up")
        left = load_set("Julia_walk_Left", "Julia_walk_Left")
        right = load_set("Julia_walk_Rigth", "Julia_walk_Rigth")

        fallback = pygame.Surface(target_size)
        fallback.fill((220, 50, 50))

        return {
            "idle": idle or [fallback],
            "down": down or idle or [fallback],
            "up": up or idle or [fallback],
            "left": left or idle or [fallback],
            "right": right or idle or [fallback],
        }

    def update(
        self,
        dt: float,
        colliders: list[PixelCollider] | None = None,
        allow_input: bool = True,
    ) -> None:
        if not allow_input:
            self._update_animation(dt, moving=False)
            return

        keys = pygame.key.get_pressed()
        move = pygame.Vector2(0, 0)
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            move.x += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            move.x -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            move.y += 1
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            move.y -= 1

        if move.length_squared() > 0:
            move = move.normalize()
            self.facing = move
            self._move(move.x * self.speed * dt, move.y * self.speed * dt, colliders)
            self._update_animation(dt, moving=True)
        else:
            self._update_animation(dt, moving=False)

        self.rect.clamp_ip(pygame.Rect(0, 0, *self.screen_size))

    def _move(
        self,
        dx: float,
        dy: float,
        colliders: list[PixelCollider] | None,
    ) -> None:
        if not colliders:
            self.rect.x += int(dx)
            self.rect.y += int(dy)
            return

        player_mask = pygame.mask.from_surface(self.image)

        self.rect.x += int(dx)
        for blocker in colliders:
            if blocker.check_collision(self.rect, player_mask):
                self.rect.x -= int(dx)
                break

        self.rect.y += int(dy)
        for blocker in colliders:
            if blocker.check_collision(self.rect, player_mask):
                self.rect.y -= int(dy)
                break

    def _update_animation(self, dt: float, moving: bool) -> None:
        if moving:
            if abs(self.facing.x) > abs(self.facing.y):
                self.direction = "right" if self.facing.x > 0 else "left"
            else:
                self.direction = "down" if self.facing.y > 0 else "up"
        else:
            self.direction = "idle"

        frames = self.frames.get(self.direction, self.frames["idle"])
        if not frames:
            return

        self.anim_timer += dt
        if self.anim_timer >= self.anim_rate:
            self.anim_timer = 0.0
            self.anim_index = (self.anim_index + 1) % len(frames)

        new_image = frames[self.anim_index]
        if new_image is not self.image:
            midbottom = self.rect.midbottom
            self.image = new_image
            self.rect = self.image.get_rect(midbottom=midbottom)

    def draw(self, screen: pygame.Surface) -> None:
        screen.blit(self.image, self.rect)
