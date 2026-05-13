from __future__ import annotations

import pygame


class Inventory:
    def __init__(self) -> None:
        self.items: list[str] = []
        self.open = False

    def toggle(self) -> None:
        self.open = not self.open

    def add_item(self, item: str) -> None:
        if item not in self.items:
            self.items.append(item)

    def remove_item(self, item: str) -> None:
        if item in self.items:
            self.items.remove(item)

    def clear(self) -> None:
        self.items.clear()

    def draw(
        self,
        screen: pygame.Surface,
        font: pygame.font.Font,
        title: str = "Inventory",
    ) -> None:
        if not self.open:
            return

        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))

        w, h = screen.get_size()
        panel = pygame.Rect(0, 0, int(w * 0.6), int(h * 0.6))
        panel.center = (w // 2, h // 2)
        pygame.draw.rect(screen, (25, 25, 35), panel)
        pygame.draw.rect(screen, (200, 200, 210), panel, 2)

        title_text = font.render(title, True, (240, 240, 245))
        screen.blit(title_text, (panel.x + 20, panel.y + 20))

        if not self.items:
            empty = font.render("(empty)", True, (160, 160, 170))
            screen.blit(empty, (panel.x + 20, panel.y + 60))
            return

        for i, item in enumerate(self.items[:12]):
            text = font.render(f"• {item}", True, (220, 220, 230))
            screen.blit(text, (panel.x + 20, panel.y + 60 + i * 22))
