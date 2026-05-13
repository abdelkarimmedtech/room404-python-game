from __future__ import annotations

from pathlib import Path
import pygame


ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"


def asset_path(*parts: str) -> Path:
    return ASSETS.joinpath(*parts)


def load_image(path: Path, size: tuple[int, int] | None = None) -> pygame.Surface:
    image = pygame.image.load(path.as_posix()).convert_alpha()
    if size is not None:
        image = pygame.transform.smoothscale(image, size)
    return image
