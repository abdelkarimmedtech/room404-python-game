from __future__ import annotations

import pygame


_ROOM_SHADOW_CACHE: dict[tuple[int, int, int], pygame.Surface] = {}


def _get_room_shadow(width: int, height: int, wall_thickness: int) -> pygame.Surface:
    key = (width, height, wall_thickness)
    cached = _ROOM_SHADOW_CACHE.get(key)
    if cached is not None:
        return cached

    shadow = pygame.Surface((width, height), pygame.SRCALPHA)
    edge_width = max(8, min(width, height) // 25)
    pygame.draw.rect(
        shadow,
        (0, 0, 0, 70),
        (
            wall_thickness // 2,
            wall_thickness // 2,
            width - wall_thickness,
            height - wall_thickness,
        ),
        width=edge_width,
        border_radius=max(10, edge_width),
    )

    _ROOM_SHADOW_CACHE[key] = shadow
    return shadow


def draw_room_base(
    screen: pygame.Surface,
    wall_color: tuple[int, int, int] = (30, 32, 36),
    floor_color: tuple[int, int, int] = (20, 20, 20),
) -> None:
    """
    Draws the base room shell (top-down view).
    Entire screen is floor, walls are borders.
    """
    w, h = screen.get_size()

    screen.fill(floor_color)

    wall_thickness = 20
    pygame.draw.rect(screen, wall_color, (0, 0, w, wall_thickness))
    pygame.draw.rect(screen, wall_color, (0, h - wall_thickness, w, wall_thickness))
    pygame.draw.rect(screen, wall_color, (0, 0, wall_thickness, h))
    pygame.draw.rect(screen, wall_color, (w - wall_thickness, 0, wall_thickness, h))

    shadow = _get_room_shadow(w, h, wall_thickness)
    screen.blit(shadow, (0, 0))


def draw_grid_floor(
    screen: pygame.Surface, cell: int = 64, color: tuple[int, int, int] = (40, 44, 52)
) -> None:
    """Draws a subtle grid across the whole floor."""
    w, h = screen.get_size()
    for x in range(0, w + 1, cell):
        pygame.draw.line(screen, color, (x, 0), (x, h))
    for y in range(0, h + 1, cell):
        pygame.draw.line(screen, color, (0, y), (w, y))


def draw_office_tiles(
    screen: pygame.Surface,
    tile: int = 32,
    colors: tuple[tuple[int, int, int], tuple[int, int, int]] = (
        (60, 62, 70),
        (55, 57, 65),
    ),
) -> None:
    w, h = screen.get_size()
    for y in range(0, h, tile):
        for x in range(0, w, tile):
            color = colors[(x // tile + y // tile) % 2]
            pygame.draw.rect(screen, color, pygame.Rect(x, y, tile, tile))


def draw_3d_rect(
    screen: pygame.Surface,
    rect: pygame.Rect,
    base_color: tuple[int, int, int],
    depth: int = 10,
) -> None:
    """Draws a pseudo-3D rectangle with shadow and bevel."""
    shadow_rect = rect.copy()
    shadow_rect.x += 5
    shadow_rect.y += 5
    s = pygame.Surface((shadow_rect.width, shadow_rect.height), pygame.SRCALPHA)
    s.fill((0, 0, 0, 80))
    screen.blit(s, shadow_rect)

    side_color = (
        max(0, base_color[0] - 40),
        max(0, base_color[1] - 40),
        max(0, base_color[2] - 40),
    )
    full_height_rect = pygame.Rect(rect.x, rect.y, rect.width, rect.height)
    pygame.draw.rect(screen, side_color, full_height_rect)

    top_rect = pygame.Rect(rect.x, rect.y, rect.width, rect.height - depth)
    pygame.draw.rect(screen, base_color, top_rect)

    pygame.draw.rect(screen, (20, 20, 20), full_height_rect, 2)


def draw_office_props(screen: pygame.Surface) -> None:
    w, h = screen.get_size()
    part_color = (200, 200, 210)
    draw_3d_rect(
        screen,
        pygame.Rect(int(w * 0.36), int(h * 0.24), 15, int(h * 0.56)),
        part_color,
        40,
    )
    draw_3d_rect(
        screen,
        pygame.Rect(int(w * 0.62), int(h * 0.48), 15, int(h * 0.32)),
        part_color,
        40,
    )

    draw_3d_rect(
        screen,
        pygame.Rect(int(w * 0.12), int(h * 0.62), int(w * 0.2), int(h * 0.1)),
        (139, 69, 19),
    )

    draw_3d_rect(
        screen,
        pygame.Rect(int(w * 0.42), int(h * 0.5), int(w * 0.18), int(h * 0.08)),
        (100, 100, 110),
    )
    draw_3d_rect(
        screen,
        pygame.Rect(int(w * 0.42), int(h * 0.66), int(w * 0.18), int(h * 0.08)),
        (100, 100, 110),
    )

    draw_3d_rect(
        screen,
        pygame.Rect(int(w * 0.7), int(h * 0.6), 40, 40),
        (40, 100, 40),
    )


def draw_storage_props(screen: pygame.Surface) -> None:
    w, h = screen.get_size()
    for i in range(4):
        shelf = pygame.Rect(
            int(w * 0.08) + i * int(w * 0.22),
            int(h * 0.2),
            int(w * 0.18),
            int(h * 0.28),
        )
        pygame.draw.rect(screen, (90, 95, 105), shelf)
        pygame.draw.rect(screen, (60, 65, 70), shelf, 3)
    for i in range(5):
        box = pygame.Rect(
            int(w * 0.12) + i * int(w * 0.14), int(h * 0.62), int(w * 0.1), int(h * 0.1)
        )
        pygame.draw.rect(screen, (140, 100, 60), box)
        pygame.draw.rect(screen, (95, 70, 45), box, 2)


def draw_lab_props(screen: pygame.Surface) -> None:
    w, h = screen.get_size()
    bench_color = (200, 220, 220)
    bench = pygame.Rect(int(w * 0.08), int(h * 0.58), int(w * 0.84), int(h * 0.14))
    draw_3d_rect(screen, bench, bench_color)
    for i in range(3):
        tube_x = int(w * 0.18) + i * int(w * 0.18)
        tube = pygame.Rect(tube_x, int(h * 0.50), 20, 40)
        pygame.draw.rect(screen, (0, 255, 255), tube)
        pygame.draw.rect(screen, (255, 255, 255), tube, 1)


def draw_museum_props(screen: pygame.Surface) -> None:
    w, h = screen.get_size()
    pedestal_color = (120, 40, 40)
    for i in range(3):
        pedestal = pygame.Rect(
            int(w * 0.18) + i * int(w * 0.22),
            int(h * 0.55),
            int(w * 0.12),
            int(h * 0.12),
        )
        draw_3d_rect(screen, pedestal, pedestal_color, 20)
        plate = pygame.Rect(
            pedestal.x + 10,
            pedestal.y + 10,
            pedestal.width - 20,
            pedestal.height - 30,
        )
        pygame.draw.rect(screen, (218, 165, 32), plate)
    frame = pygame.Rect(int(w * 0.64), int(h * 0.22), int(w * 0.2), int(h * 0.2))
    pygame.draw.rect(screen, (200, 180, 120), frame)
    pygame.draw.rect(screen, (140, 120, 80), frame, 3)


def draw_tomb_props(screen: pygame.Surface) -> None:
    w, h = screen.get_size()
    gate = pygame.Rect(int(w * 0.35), int(h * 0.28), int(w * 0.3), int(h * 0.28))
    pygame.draw.rect(screen, (120, 95, 60), gate)
    pygame.draw.rect(screen, (80, 65, 40), gate, 3)
    for i in range(4):
        plate = pygame.Rect(
            int(w * 0.18) + i * int(w * 0.14),
            int(h * 0.72),
            int(w * 0.08),
            int(h * 0.08),
        )
        pygame.draw.rect(screen, (150, 125, 90), plate)
        pygame.draw.rect(screen, (100, 80, 55), plate, 2)


def draw_final_props(screen: pygame.Surface) -> None:
    w, h = screen.get_size()
    console = pygame.Rect(int(w * 0.28), int(h * 0.52), int(w * 0.44), int(h * 0.16))
    pygame.draw.rect(screen, (60, 80, 110), console)
    pygame.draw.rect(screen, (30, 45, 70), console, 3)
    door = pygame.Rect(int(w * 0.4), int(h * 0.2), int(w * 0.2), int(h * 0.32))
    pygame.draw.rect(screen, (90, 100, 120), door)
    pygame.draw.rect(screen, (45, 55, 70), door, 3)
