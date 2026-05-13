from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path


DEFAULT_RESOLUTIONS = [
    (800, 600),
    (1024, 768),
    (1280, 720),
    (1366, 768),
    (1600, 900),
    (1920, 1080),
]


@dataclass
class Config:
    width: int = 1280
    height: int = 720
    fullscreen: bool = False
    music_volume: float = 0.6
    sfx_volume: float = 0.7

    @property
    def size(self) -> tuple[int, int]:
        return (self.width, self.height)


def config_path() -> Path:
    return Path(__file__).resolve().parent / "config.json"


def load_config() -> Config:
    path = config_path()
    if not path.exists():
        cfg = Config()
        save_config(cfg)
        return cfg

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        cfg = Config(**data)
        return cfg
    except (json.JSONDecodeError, TypeError, ValueError):
        cfg = Config()
        save_config(cfg)
        return cfg


def save_config(cfg: Config) -> None:
    path = config_path()
    path.write_text(json.dumps(asdict(cfg), indent=2), encoding="utf-8")
