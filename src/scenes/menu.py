from __future__ import annotations

from pathlib import Path
import math
import pygame

from src.audio import AudioManager
from src.assets import asset_path, load_image
from src.scenes.base import Scene


class StartMenuScene(Scene):
    def __init__(self, screen_size: tuple[int, int], audio: AudioManager) -> None:
        super().__init__()
        self.screen_size = screen_size
        self.audio = audio

        self.font_title = pygame.font.SysFont("Consolas", 56, bold=True)
        self.font_subtitle = pygame.font.SysFont("Consolas", 20)
        self.font_item = pygame.font.SysFont("Consolas", 30, bold=True)
        self.font_hint = pygame.font.SysFont("Consolas", 18)
        self.font_small = pygame.font.SysFont("Consolas", 15, bold=True)

        self.items = ["Start Game", "Select Level", "Settings", "Quit Game"]
        self.index = 0
        self.action: str | None = None

        self.button_rects: list[pygame.Rect] = []
        self.level_select_open = False

        # Levels 1, 2, 3 are playable.
        # Levels 4, 5, 6 are shown but locked.
        self.levels = [1, 2, 3, 4, 5, 6]
        self.unlocked_levels = {1, 2, 3}

        self.level_index = 0
        self.level_rects: list[pygame.Rect] = []
        self.locked_message = ""
        self.locked_message_timer = 0.0

        self.decor = self._load_decor()
        self._layout_buttons()
        self._layout_level_buttons()

    def _layout_buttons(self) -> None:
        w, h = self.screen_size
        button_w = int(w * 0.40)
        button_h = 64
        start_y = int(h * 0.40)
        gap = 20
        self.button_rects = []

        for i in range(len(self.items)):
            rect = pygame.Rect(
                (w - button_w) // 2,
                start_y + i * (button_h + gap),
                button_w,
                button_h,
            )
            self.button_rects.append(rect)

    def _layout_level_buttons(self) -> None:
        w, h = self.screen_size
        button_w = int(w * 0.17)
        button_h = 66
        gap_x = 26
        gap_y = 20
        start_x = (w - (button_w * 3 + gap_x * 2)) // 2
        start_y = int(h * 0.38)
        self.level_rects = []

        for row in range(2):
            for col in range(3):
                rect = pygame.Rect(
                    start_x + col * (button_w + gap_x),
                    start_y + row * (button_h + gap_y),
                    button_w,
                    button_h,
                )
                self.level_rects.append(rect)

    def reset(self) -> None:
        self.index = 0
        self.action = None
        self.level_select_open = False
        self.level_index = 0
        self.locked_message = ""
        self.locked_message_timer = 0.0

    def _load_decor(self) -> dict[str, pygame.Surface | None]:
        w, h = self.screen_size

        def img(name: str, size: tuple[int, int]) -> pygame.Surface | None:
            path = asset_path("ui", "Office", name)
            if Path(path).exists():
                return load_image(path, size)
            return None

        return {
            "desk": img("desk(64x32).png", (int(w * 0.20), int(h * 0.12))),
            "plant": img("plant(32x32).png", (int(w * 0.08), int(h * 0.18))),
            "chair": img("Chair(16x16).png", (int(w * 0.08), int(h * 0.10))),
        }

    def _is_level_unlocked(self, level: int) -> bool:
        return level in self.unlocked_levels

    def _show_locked_message(self, level: int) -> None:
        self.locked_message = f"Level {level} is coming soon."
        self.locked_message_timer = 2.2
        self.audio.play_sfx("click")

    def _move_level_selection(self, delta: int) -> None:
        self.level_index = (self.level_index + delta) % len(self.levels)
        self.audio.play_sfx("hover")

    def _activate_selected_level(self) -> None:
        level = self.levels[self.level_index]

        if not self._is_level_unlocked(level):
            self._show_locked_message(level)
            return

        self.action = f"level:{level}"
        self.audio.play_sfx("confirm")
        self.level_select_open = False

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.level_select_open:
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    self.level_select_open = False
                    self.audio.play_sfx("click")
                    return

                if event.key in (pygame.K_LEFT, pygame.K_a):
                    self._move_level_selection(-1)
                    return

                if event.key in (pygame.K_RIGHT, pygame.K_d):
                    self._move_level_selection(1)
                    return

                if event.key in (pygame.K_UP, pygame.K_w):
                    self._move_level_selection(-3)
                    return

                if event.key in (pygame.K_DOWN, pygame.K_s):
                    self._move_level_selection(3)
                    return

                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self._activate_selected_level()
                    return

            if event.type == pygame.MOUSEMOTION:
                for i, rect in enumerate(self.level_rects):
                    if rect.collidepoint(event.pos) and self.level_index != i:
                        self.level_index = i
                        self.audio.play_sfx("hover")
                        break

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for i, rect in enumerate(self.level_rects):
                    if rect.collidepoint(event.pos):
                        self.level_index = i
                        level = self.levels[i]

                        if not self._is_level_unlocked(level):
                            self._show_locked_message(level)
                            return

                        self.action = f"level:{level}"
                        self.audio.play_sfx("confirm")
                        self.level_select_open = False
                        break

            return

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.index = (self.index - 1) % len(self.items)
                self.audio.play_sfx("hover")

            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.index = (self.index + 1) % len(self.items)
                self.audio.play_sfx("hover")

            elif event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                self.action = "quit"
                self.audio.play_sfx("confirm")

            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self._activate(self.index)

            return

        if event.type == pygame.MOUSEMOTION:
            for i, rect in enumerate(self.button_rects):
                if rect.collidepoint(event.pos) and self.index != i:
                    self.index = i
                    self.audio.play_sfx("hover")
                    break

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, rect in enumerate(self.button_rects):
                if rect.collidepoint(event.pos):
                    self._activate(i)
                    break

    def update(self, dt: float) -> None:
        if self.locked_message_timer > 0:
            self.locked_message_timer -= dt

            if self.locked_message_timer <= 0:
                self.locked_message = ""

    def draw(self, screen: pygame.Surface) -> None:
        w, h = screen.get_size()
        time = pygame.time.get_ticks() / 1000.0

        self._draw_background(screen, time)

        title = self.font_title.render("Room 404", True, (245, 248, 255))
        subtitle = self.font_subtitle.render(
            "Escape the rooms. Solve the clues. Unlock the way out.",
            True,
            (190, 205, 230),
        )

        screen.blit(title, ((w - title.get_width()) // 2, int(h * 0.14)))
        screen.blit(subtitle, ((w - subtitle.get_width()) // 2, int(h * 0.24)))

        desk = self.decor.get("desk")
        plant = self.decor.get("plant")
        chair = self.decor.get("chair")

        if desk:
            screen.blit(desk, (int(w * 0.08), int(h * 0.74)))
        if chair:
            screen.blit(chair, (int(w * 0.28), int(h * 0.78)))
        if plant:
            screen.blit(plant, (int(w * 0.82), int(h * 0.70)))

        for i, rect in enumerate(self.button_rects):
            is_active = i == self.index
            self._draw_fancy_button(screen, rect, self.items[i], is_active, time)

        hint = self.font_hint.render(
            "W/S or ↑/↓ to navigate  •  Enter to select  •  Esc to quit",
            True,
            (205, 215, 230),
        )
        screen.blit(hint, ((w - hint.get_width()) // 2, int(h * 0.91)))

        if self.level_select_open:
            self._draw_level_select(screen)

    def _draw_background(self, screen: pygame.Surface, time: float) -> None:
        w, h = screen.get_size()

        screen.fill((10, 14, 24))

        for y in range(h):
            t = y / max(1, h)
            r = int(10 + 12 * t)
            g = int(14 + 18 * t)
            b = int(24 + 34 * t)
            pygame.draw.line(screen, (r, g, b), (0, y), (w, y))

        glow1 = pygame.Surface((420, 420), pygame.SRCALPHA)
        pygame.draw.circle(glow1, (70, 130, 255, 45), (210, 210), 210)
        screen.blit(glow1, (-80, 10))

        glow2 = pygame.Surface((360, 360), pygame.SRCALPHA)
        pygame.draw.circle(glow2, (0, 220, 180, 35), (180, 180), 180)
        screen.blit(glow2, (w - 260, h - 320))

        for i in range(18):
            x = int((i * 97 + math.sin(time + i) * 40) % w)
            y = int((i * 53 + time * 18 + i * 23) % h)
            alpha = 35 + (i % 4) * 15
            orb = pygame.Surface((10, 10), pygame.SRCALPHA)
            pygame.draw.circle(orb, (255, 255, 255, alpha), (5, 5), 3)
            screen.blit(orb, (x, y))

        panel = pygame.Surface((int(w * 0.54), int(h * 0.56)), pygame.SRCALPHA)
        pygame.draw.rect(panel, (14, 18, 30, 170), panel.get_rect(), border_radius=28)
        pygame.draw.rect(panel, (110, 145, 205, 90), panel.get_rect(), 2, border_radius=28)
        screen.blit(panel, ((w - panel.get_width()) // 2, int(h * 0.31)))

    def _draw_fancy_button(
        self,
        screen: pygame.Surface,
        rect: pygame.Rect,
        text: str,
        is_active: bool,
        time: float,
    ) -> None:
        radius = 18

        shadow_rect = rect.move(0, 8)
        shadow = pygame.Surface((shadow_rect.width + 24, shadow_rect.height + 24), pygame.SRCALPHA)
        pygame.draw.rect(
            shadow,
            (0, 0, 0, 90),
            pygame.Rect(12, 12, shadow_rect.width, shadow_rect.height),
            border_radius=radius + 4,
        )
        screen.blit(shadow, (shadow_rect.x - 12, shadow_rect.y - 12))

        if is_active:
            glow = pygame.Surface((rect.width + 36, rect.height + 36), pygame.SRCALPHA)
            pygame.draw.rect(
                glow,
                (70, 160, 255, 80),
                glow.get_rect(),
                border_radius=radius + 10,
            )
            screen.blit(glow, (rect.x - 18, rect.y - 18))

        top_color = (75, 130, 235) if is_active else (44, 66, 118)
        bottom_color = (28, 56, 125) if is_active else (24, 34, 62)

        button_surface = pygame.Surface(rect.size, pygame.SRCALPHA)

        for y in range(rect.height):
            t = y / max(1, rect.height - 1)
            color = (
                int(top_color[0] * (1 - t) + bottom_color[0] * t),
                int(top_color[1] * (1 - t) + bottom_color[1] * t),
                int(top_color[2] * (1 - t) + bottom_color[2] * t),
                255,
            )
            pygame.draw.line(button_surface, color, (0, y), (rect.width, y))

        pygame.draw.rect(
            button_surface,
            (255, 255, 255, 30),
            pygame.Rect(4, 4, rect.width - 8, rect.height // 2 - 2),
            border_radius=radius,
        )

        pygame.draw.rect(
            button_surface,
            (255, 255, 255, 160) if is_active else (185, 200, 230, 130),
            button_surface.get_rect(),
            2,
            border_radius=radius,
        )

        screen.blit(button_surface, rect.topleft)

        if is_active:
            shine_x = int((math.sin(time * 3.2) + 1) * 0.5 * (rect.width - 70))
            shine = pygame.Surface((70, rect.height), pygame.SRCALPHA)
            pygame.draw.rect(shine, (255, 255, 255, 36), shine.get_rect(), border_radius=16)
            screen.blit(shine, (rect.x + shine_x, rect.y))

        text_color = (255, 248, 220) if is_active else (235, 240, 255)
        label = self.font_item.render(text, True, text_color)
        screen.blit(
            label,
            (
                rect.centerx - label.get_width() // 2,
                rect.centery - label.get_height() // 2,
            ),
        )

    def _activate(self, index: int) -> None:
        item = self.items[index]

        if item == "Start Game":
            self.action = "start"
            self.audio.play_sfx("confirm")

        elif item == "Select Level":
            self.level_select_open = True
            self.level_index = 0
            self.audio.play_sfx("click")

        elif item == "Settings":
            self.action = "settings"
            self.audio.play_sfx("click")

        elif item == "Quit Game":
            self.action = "quit"
            self.audio.play_sfx("confirm")

    def _draw_level_select(self, screen: pygame.Surface) -> None:
        w, h = screen.get_size()

        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 185))
        screen.blit(overlay, (0, 0))

        panel_rect = pygame.Rect(0, 0, int(w * 0.68), int(h * 0.46))
        panel_rect.center = (w // 2, h // 2)

        panel = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(panel, (16, 20, 34, 235), panel.get_rect(), border_radius=26)
        pygame.draw.rect(panel, (120, 150, 210, 150), panel.get_rect(), 2, border_radius=26)
        screen.blit(panel, panel_rect.topleft)

        title = self.font_title.render("Select Level", True, (245, 248, 255))
        screen.blit(title, (panel_rect.centerx - title.get_width() // 2, panel_rect.y + 24))

        for i, rect in enumerate(self.level_rects):
            level = self.levels[i]
            is_active = i == self.level_index
            is_locked = not self._is_level_unlocked(level)

            self._draw_level_button(
                screen,
                rect,
                level,
                is_active,
                is_locked,
            )

        if self.locked_message:
            message = self.font_hint.render(
                self.locked_message,
                True,
                (255, 220, 120),
            )
            screen.blit(
                message,
                (
                    panel_rect.centerx - message.get_width() // 2,
                    panel_rect.bottom - 64,
                ),
            )

        hint = self.font_hint.render(
            "Levels 4, 5, and 6 are locked — Coming soon",
            True,
            (205, 215, 230),
        )
        screen.blit(
            hint,
            (panel_rect.centerx - hint.get_width() // 2, panel_rect.bottom - 34),
        )

    def _draw_level_button(
        self,
        screen: pygame.Surface,
        rect: pygame.Rect,
        level: int,
        is_active: bool,
        is_locked: bool,
    ) -> None:
        radius = 16

        shadow = pygame.Surface((rect.width + 20, rect.height + 20), pygame.SRCALPHA)
        pygame.draw.rect(
            shadow,
            (0, 0, 0, 80),
            pygame.Rect(10, 10, rect.width, rect.height),
            border_radius=radius + 2,
        )
        screen.blit(shadow, (rect.x - 10, rect.y - 4))

        if is_active and not is_locked:
            glow = pygame.Surface((rect.width + 28, rect.height + 28), pygame.SRCALPHA)
            pygame.draw.rect(glow, (80, 190, 255, 70), glow.get_rect(), border_radius=radius + 8)
            screen.blit(glow, (rect.x - 14, rect.y - 14))

        elif is_active and is_locked:
            glow = pygame.Surface((rect.width + 28, rect.height + 28), pygame.SRCALPHA)
            pygame.draw.rect(glow, (255, 190, 70, 45), glow.get_rect(), border_radius=radius + 8)
            screen.blit(glow, (rect.x - 14, rect.y - 14))

        if is_locked:
            top_color = (48, 48, 58)
            bottom_color = (30, 30, 38)
            border_color = (130, 130, 145, 120)
        else:
            top_color = (70, 135, 240) if is_active else (42, 56, 88)
            bottom_color = (30, 72, 150) if is_active else (26, 32, 52)
            border_color = (255, 255, 255, 155) if is_active else (180, 195, 220, 120)

        button_surface = pygame.Surface(rect.size, pygame.SRCALPHA)

        for y in range(rect.height):
            t = y / max(1, rect.height - 1)
            color = (
                int(top_color[0] * (1 - t) + bottom_color[0] * t),
                int(top_color[1] * (1 - t) + bottom_color[1] * t),
                int(top_color[2] * (1 - t) + bottom_color[2] * t),
                255,
            )
            pygame.draw.line(button_surface, color, (0, y), (rect.width, y))

        pygame.draw.rect(
            button_surface,
            (255, 255, 255, 22),
            pygame.Rect(4, 4, rect.width - 8, rect.height // 2 - 2),
            border_radius=radius,
        )

        pygame.draw.rect(
            button_surface,
            border_color,
            button_surface.get_rect(),
            2,
            border_radius=radius,
        )

        screen.blit(button_surface, rect.topleft)

        if is_locked:
            level_text = f"Level {level}"
            status_text = "Coming soon"

            level_label = self.font_item.render(
                level_text,
                True,
                (155, 160, 175),
            )

            status_label = self.font_small.render(
                status_text,
                True,
                (255, 210, 100),
            )

            lock_label = self.font_small.render(
                "LOCKED",
                True,
                (180, 180, 190),
            )

            screen.blit(
                level_label,
                (
                    rect.centerx - level_label.get_width() // 2,
                    rect.y + 9,
                ),
            )

            screen.blit(
                status_label,
                (
                    rect.centerx - status_label.get_width() // 2,
                    rect.y + 37,
                ),
            )

            screen.blit(
                lock_label,
                (
                    rect.right - lock_label.get_width() - 8,
                    rect.y + 5,
                ),
            )

        else:
            label = self.font_item.render(
                f"Level {level}",
                True,
                (255, 248, 220) if is_active else (230, 235, 245),
            )

            screen.blit(
                label,
                (
                    rect.centerx - label.get_width() // 2,
                    rect.centery - label.get_height() // 2,
                ),
            )