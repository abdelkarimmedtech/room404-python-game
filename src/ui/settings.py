from __future__ import annotations

import pygame

from src.config import Config, DEFAULT_RESOLUTIONS


class SettingsMenu:
    def __init__(self, cfg: Config) -> None:
        self.open = False
        self.confirm_open = False
        self.request_quit = False
        self.request_quit_to_menu = False
        self.request_select_level: int | None = None
        self.cfg = cfg
        self.pending = Config(**cfg.__dict__)
        self.current_level = 1
        self.max_level = 6
        self.pending_level = 1
        self.options = [
            "Fullscreen",
            "Resolution",
            "Music Volume",
            "SFX Volume",
            "Select Level",
            "Quit to Menu",
            "Quit Game",
            "Apply",
            "Cancel",
        ]
        self.index = 0
        self.font = pygame.font.SysFont("Consolas", 20)

    def set_game_context(self, current_level: int, max_level: int = 3) -> None:
        self.current_level = max(1, current_level)
        self.max_level = max(1, max_level)
        self.pending_level = min(self.current_level, self.max_level)

    def toggle(self) -> None:
        self.open = not self.open
        self.confirm_open = False
        self.request_quit = False
        self.request_quit_to_menu = False
        self.request_select_level = None
        self.index = 0
        self.pending = Config(**self.cfg.__dict__)
        self.pending_level = min(self.current_level, self.max_level)

    def handle_event(self, event: pygame.event.Event) -> bool:
        if not self.open:
            return False

        if event.type != pygame.KEYDOWN:
            return True

        if self.confirm_open:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self._apply()
                self.confirm_open = False
                self.open = False
            elif event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                self.confirm_open = False
            return True

        if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self.open = False
            return True
        if event.key in (pygame.K_UP, pygame.K_w):
            self.index = (self.index - 1) % len(self.options)
            return True
        if event.key in (pygame.K_DOWN, pygame.K_s):
            self.index = (self.index + 1) % len(self.options)
            return True

        if event.key in (pygame.K_LEFT, pygame.K_a):
            self._adjust(-1)
            return True
        if event.key in (pygame.K_RIGHT, pygame.K_d):
            self._adjust(1)
            return True

        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            current = self.options[self.index]
            if current == "Apply":
                self.confirm_open = True
            elif current == "Select Level":
                self.request_select_level = self.pending_level
                self.open = False
            elif current == "Quit to Menu":
                self.request_quit_to_menu = True
                self.open = False
            elif current == "Quit Game":
                self.request_quit = True
                self.open = False
            elif current == "Cancel":
                self.open = False
            return True

        return True

    def _adjust(self, delta: int) -> None:
        current = self.options[self.index]
        if current == "Fullscreen":
            self.pending.fullscreen = not self.pending.fullscreen
        elif current == "Resolution":
            sizes = DEFAULT_RESOLUTIONS
            try:
                idx = sizes.index((self.pending.width, self.pending.height))
            except ValueError:
                idx = 2
            idx = (idx + delta) % len(sizes)
            self.pending.width, self.pending.height = sizes[idx]
        elif current == "Music Volume":
            self.pending.music_volume = min(
                1.0, max(0.0, self.pending.music_volume + delta * 0.05)
            )
        elif current == "SFX Volume":
            self.pending.sfx_volume = min(
                1.0, max(0.0, self.pending.sfx_volume + delta * 0.05)
            )
        elif current == "Select Level":
            self.pending_level = ((self.pending_level - 1 + delta) % self.max_level) + 1

    def _apply(self) -> None:
        self.cfg.width = self.pending.width
        self.cfg.height = self.pending.height
        self.cfg.fullscreen = self.pending.fullscreen
        self.cfg.music_volume = self.pending.music_volume
        self.cfg.sfx_volume = self.pending.sfx_volume

    def draw(self, screen: pygame.Surface) -> None:
        if not self.open:
            return

        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))

        panel = pygame.Rect(
            120, 90, screen.get_width() - 240, screen.get_height() - 180
        )
        pygame.draw.rect(screen, (30, 30, 40), panel)
        pygame.draw.rect(screen, (200, 200, 220), panel, 2)

        title = self.font.render("Settings", True, (240, 240, 240))
        screen.blit(title, (panel.x + 20, panel.y + 20))

        for i, label in enumerate(self.options):
            color = (255, 230, 120) if i == self.index else (230, 230, 230)
            value = self._value_text(label)
            text = self.font.render(f"{label}: {value}", True, color)
            screen.blit(text, (panel.x + 40, panel.y + 70 + i * 30))

        if self.confirm_open:
            self._draw_confirm(screen)

    def _value_text(self, label: str) -> str:
        if label == "Fullscreen":
            return "On" if self.pending.fullscreen else "Off"
        if label == "Resolution":
            return f"{self.pending.width}x{self.pending.height}"
        if label == "Music Volume":
            return f"{int(self.pending.music_volume * 100)}%"
        if label == "SFX Volume":
            return f"{int(self.pending.sfx_volume * 100)}%"
        if label == "Select Level":
            return f"Level {self.pending_level}"
        if label == "Quit to Menu":
            return ""
        if label == "Quit Game":
            return ""
        return ""

    def _draw_confirm(self, screen: pygame.Surface) -> None:
        rect = pygame.Rect(260, 210, screen.get_width() - 520, 140)
        pygame.draw.rect(screen, (20, 20, 30), rect)
        pygame.draw.rect(screen, (200, 200, 220), rect, 2)
        msg = self.font.render(
            "Apply changes? Enter=Apply, Esc=Cancel", True, (240, 240, 240)
        )
        screen.blit(msg, (rect.x + 20, rect.y + 50))
