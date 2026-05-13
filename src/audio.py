from __future__ import annotations

from pathlib import Path
import pygame

from src.assets import asset_path
from src.config import Config


class AudioManager:
    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self.current_music: str | None = None
        self.music_tracks = {
            "menu": asset_path("music", "menu.wav"),
            "level": asset_path("music", "muisc_office.mp3"),
        }
        self.sfx = {
            "click": self._load_sound(asset_path("sounds", "Menu_click.ogg")),
            "hover": self._load_sound(asset_path("sounds", "Select.ogg")),
            "pickup": self._load_sound(asset_path("sounds", "Select.ogg")),
            "error": self._load_sound(asset_path("sounds", "switch.ogg")),
            "confirm": self._load_sound(asset_path("sounds", "switch.ogg")),
            "paper": self._load_sound(asset_path("sounds", "Select.ogg")),
        }
        self._apply_volumes()

    def _load_sound(self, path: Path) -> pygame.mixer.Sound | None:
        if not path.exists():
            return None
        try:
            return pygame.mixer.Sound(path.as_posix())
        except pygame.error:
            return None

    def _apply_volumes(self) -> None:
        pygame.mixer.music.set_volume(self.cfg.music_volume)
        for sound in self.sfx.values():
            if sound:
                sound.set_volume(self.cfg.sfx_volume)

    def refresh_volumes(self) -> None:
        self._apply_volumes()

    def play_music(self, name: str, loop: bool = True, fade_ms: int = 600) -> None:
        if self.current_music == name:
            return
        path = self.music_tracks.get(name)
        if not path or not path.exists():
            return
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.fadeout(fade_ms)
        try:
            pygame.mixer.music.load(path.as_posix())
            pygame.mixer.music.set_volume(self.cfg.music_volume)
            pygame.mixer.music.play(-1 if loop else 0, fade_ms=fade_ms)
            self.current_music = name
        except pygame.error:
            self.current_music = None

    def stop_music(self, fade_ms: int = 600) -> None:
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.fadeout(fade_ms)
        self.current_music = None

    def play_sfx(self, name: str) -> None:
        sound = self.sfx.get(name)
        if sound:
            sound.set_volume(self.cfg.sfx_volume)
            sound.play()
