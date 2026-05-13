from __future__ import annotations

from pathlib import Path
import pygame

from src.assets import asset_path, load_image
from src.backgrounds import draw_grid_floor, draw_room_base
from src.entities.player import Player
from src.scenes.base import Scene
from src.systems.collision import build_pixel_colliders
from src.ui.inventory import Inventory


class Level2Scene(Scene):
    def __init__(self, screen_size: tuple[int, int]) -> None:
        super().__init__()

        self.screen_size = screen_size
        self.font = pygame.font.SysFont("Consolas", 18)
        self.title_font = pygame.font.SysFont("Consolas", 24, bold=True)

        self.message = "Restore power to activate the lift."
        self.message_timer = 5.0
        self.master_item = "Power Core"

        self.label_a_found = False
        self.label_b_found = False
        self.light_grid_solved = False
        self.fuse_found = False
        self.power_restored = False

        self.switch_code = "3142"

        self.input_mode: str | None = None
        self.input_buffer = ""
        self.input_prompt = ""

        self.inventory = Inventory()

        self.TILE_SIZE = 64
        self.cols = screen_size[0] // self.TILE_SIZE
        self.rows = screen_size[1] // self.TILE_SIZE

        self.player = Player(screen_size, self.grid_point(2, 9), speed=220)
        self.asset_scale = 2

        self.interactables = {
            "breaker": self.grid_rect(1, 2, 1, 1),
            "switch_panel": self.grid_rect(11, 2, 1, 1),
            "crates": self.grid_rect(5, 8, 1, 1),
            "lift": self.grid_rect(18, 1, 1, 1),
            "shelf_a": pygame.Rect(17 * 64, 4 * 64, 64, 64),
            "shelf_b": pygame.Rect(18 * 64, 4 * 64, 64, 64),
        }

        self.decor_props = {
            "bench_area_1": self.grid_rect(1, 5, 8, 1),
            "bench_area_2": self.grid_rect(10, 8, 8, 1),
            "locker_1": self.grid_rect(5, 2, 1, 1),
            "locker_2": self.grid_rect(6, 2, 1, 1),
            "centrifuge": self.grid_rect(22, 7, 1, 1),
            "workstation": self.grid_rect(24, 7, 1, 1),
            "ladder_wide": self.grid_rect(26, 6, 1, 2),
            "exit_sign": self.grid_rect(27, 1, 1, 1),
        }

        self.wall_thickness = self.TILE_SIZE // 3
        self.boundary_rects = [
            pygame.Rect(0, 0, screen_size[0], self.wall_thickness),
            pygame.Rect(
                0,
                screen_size[1] - self.wall_thickness,
                screen_size[0],
                self.wall_thickness,
            ),
            pygame.Rect(0, 0, self.wall_thickness, screen_size[1]),
            pygame.Rect(
                screen_size[0] - self.wall_thickness,
                0,
                self.wall_thickness,
                screen_size[1],
            ),
        ]

        self.prop_images = self._load_props()
        self.prop_rects = self._build_prop_rects()

        self.pixel_blockers = build_pixel_colliders(
            self.prop_rects,
            self.prop_images,
            solid_rects=[*self.boundary_rects],
            ignore={
                "beaker",
                "petri",
                "canister_red",
                "exit_sign",
                "shelf_a",
                "shelf_b",
            },
        )

        self.near_target: str | None = None
        self.interaction_margin = 26

        self.show_map = False
        self.map_image = self._load_map_image()

    def grid_point(self, x: float, y: float) -> tuple[int, int]:
        return (int(x * self.TILE_SIZE), int(y * self.TILE_SIZE))

    def grid_rect(self, x: int, y: int, w_tiles: int, h_tiles: int) -> pygame.Rect:
        return pygame.Rect(
            x * self.TILE_SIZE,
            y * self.TILE_SIZE,
            w_tiles * self.TILE_SIZE,
            h_tiles * self.TILE_SIZE,
        )

    def _load_props(self) -> dict[str, pygame.Surface | None]:
        def load_level2(name: str) -> pygame.Surface | None:
            path = asset_path("ui", "Level2", name)
            if Path(path).exists():
                image = load_image(path)
                return self._scale_image(image, self.asset_scale)
            return None

        def load_level2_scaled(name: str, size: tuple[int, int]) -> pygame.Surface | None:
            path = asset_path("ui", "Level2", name)
            if Path(path).exists():
                image = load_image(path)
                return pygame.transform.scale(image, size)
            return None

        def load_industrial(name: str) -> pygame.Surface | None:
            path = asset_path("ui", "Level2", name)
            if Path(path).exists():
                return load_image(path)
            return None

        def scale_to_rect(image: pygame.Surface | None, rect: pygame.Rect) -> pygame.Surface | None:
            if not image:
                return None

            scale = min(
                max(1, rect.width // max(1, image.get_width())),
                max(1, rect.height // max(1, image.get_height())),
            )
            size = (image.get_width() * scale, image.get_height() * scale)
            return pygame.transform.scale(image, size)

        return {
            "switch_panel": load_level2("mainframe_console_buttons.png")
            or scale_to_rect(load_industrial("Wall_Hazard_Center_A.png"), self.interactables["switch_panel"]),
            "crates": load_level2_scaled("tool_box.png", (64, 64)),
            "breaker": load_level2("vertical_control_terminal.png")
            or scale_to_rect(load_industrial("Wall_Panel_Bottom_Edge.png"), self.interactables["breaker"]),
            "lift": load_level2("large_locker_closed.png")
            or scale_to_rect(load_industrial("Wall_Panel_Full_Bevel.png"), self.interactables["lift"]),
            "bench_area_1": load_level2("lab_bench_strip_closed.png"),
            "bench_area_2": load_level2("lab_bench_strip_drawers.png"),
            "locker_1": load_level2("large_locker_left_open.png"),
            "locker_2": load_level2("large_locker_both_open.png"),
            "shelf_a": load_level2_scaled("metal_shelf.png", (64, 64)),
            "shelf_b": load_level2_scaled("metal_shelf.png", (64, 64)),
            "ladder_wide": load_level2("ladder_tall_wide.png"),
            "exit_sign": load_level2("exit_sign_illuminated.png"),
            "centrifuge": load_level2("horizontal_generator_centrifuge.png"),
            "workstation": load_level2("workstation_monitor_keyboard.png"),
            "beaker": load_level2("beaker_on_stand.png"),
            "petri": load_level2("petri_dish_and_scalpel.png"),
            "canister_red": load_level2("sample_canister_red.png"),
            }

    def _build_prop_rects(self) -> dict[str, pygame.Rect]:
        rects: dict[str, pygame.Rect] = {}

        anchor_map = {
            "bench_area_1": "topleft",
            "bench_area_2": "topleft",
            "locker_1": "topleft",
            "locker_2": "topleft",
            "ladder_wide": "topleft",
            "exit_sign": "topleft",
            "centrifuge": "topleft",
            "workstation": "topleft",
            "canister_red": "topleft",
            "switch_panel": "topleft",
            "breaker": "topleft",
            "lift": "topleft",
            "crates": "topleft",
            "shelf_a": "topleft",
            "shelf_b": "topleft",
        }

        for name, base_rect in {**self.interactables, **self.decor_props}.items():
            image = self.prop_images.get(name)

            if image:
                image_rect = image.get_rect()

                if anchor_map.get(name) == "topleft":
                    image_rect.topleft = base_rect.topleft
                else:
                    image_rect.midbottom = base_rect.midbottom

                rects[name] = image_rect
            else:
                rects[name] = base_rect.copy()

        extra_layout = {
            "beaker": (self.grid_point(4.5, 4.8), "midbottom"),
            "petri": (self.grid_point(5.2, 4.9), "midbottom"),
            "canister_red": (self.grid_point(13.5, 7.8), "midbottom"),
        }

        for name, (pos, anchor) in extra_layout.items():
            image = self.prop_images.get(name)
            if not image:
                continue

            rect = image.get_rect()
            if anchor == "midbottom":
                rect.midbottom = pos
            else:
                rect.topleft = pos

            rects[name] = rect

        return rects

    def _scale_image(self, image: pygame.Surface, scale: int) -> pygame.Surface:
        return pygame.transform.scale(
            image,
            (image.get_width() * scale, image.get_height() * scale),
        )

    def _load_map_image(self) -> pygame.Surface | None:
        map_path = Path("src/assets/images/map_level2.png")
       
        if map_path.exists():
                image = pygame.image.load(str(map_path)).convert_alpha()
                return pygame.transform.scale(image, (520, 320))

        return None
    

    def _update_near_target(self) -> None:
        player_rect = self.player.rect
        best_name = None
        best_distance = float("inf")

        for name, rect in self.interactables.items():
            expanded = rect.inflate(self.interaction_margin * 2, self.interaction_margin * 2)

            if player_rect.colliderect(expanded):
                dx = player_rect.centerx - rect.centerx
                dy = player_rect.centery - rect.centery
                dist_sq = dx * dx + dy * dy

                if dist_sq < best_distance:
                    best_distance = dist_sq
                    best_name = name

        self.near_target = best_name

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.input_mode:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    self._submit_input()
                elif event.key == pygame.K_BACKSPACE:
                    if len(self.input_buffer) > 0:
                        self.input_buffer = self.input_buffer[:-1]
                    else:
                        self._close_input()
                elif event.key == pygame.K_ESCAPE:
                    self._close_input()
                elif event.unicode.isalnum():
                    self.input_buffer += event.unicode
            return

        if self.show_map:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_h:
                self.show_map = False
            return

        if self.inventory.open:
            if event.type == pygame.KEYDOWN and event.key in (
                pygame.K_e,
                pygame.K_i,
                pygame.K_TAB,
                pygame.K_ESCAPE,
            ):
                self.inventory.toggle()
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_e:
                if self.near_target:
                    self._interact(self.near_target)

            if event.key in (pygame.K_i, pygame.K_TAB):
                self.inventory.toggle()

            if event.key == pygame.K_h:
                self.show_map = True

    def update(self, dt: float) -> None:
        if self.message_timer > 0:
            self.message_timer = max(0.0, self.message_timer - dt)

        self.player.update(
            dt,
            self.pixel_blockers,
            allow_input=not self.inventory.open and not self.input_mode and not self.show_map,
        )

        if not self.show_map:
            self._update_near_target()
        else:
            self.near_target = None

    def draw(self, screen: pygame.Surface) -> None:
        draw_room_base(screen, (90, 100, 115), (70, 70, 78))
        draw_grid_floor(screen, 64, (85, 85, 95))

        for wall in self.boundary_rects:
            pygame.draw.rect(screen, (75, 80, 90), wall)

        draw_list: list[tuple[str, pygame.Rect]] = []
        for name, rect in self.prop_rects.items():
            draw_list.append((name, rect))

        draw_list.append(("player", self.player.rect))
        draw_list.sort(key=lambda item: item[1].bottom)

        for name, rect in draw_list:
            if name == "player":
                self.player.draw(screen)
                continue

            image = self.prop_images.get(name)

            if image:
                screen.blit(image, rect)
            else:
                pygame.draw.rect(screen, (100, 100, 120), rect)
                pygame.draw.rect(screen, (30, 30, 30), rect, 2)

            if self.near_target == name:
                self._draw_glow(screen, rect)

        self._draw_ui(screen)

        if self.input_mode:
            self._draw_input_modal(screen)

        if self.show_map:
            self._draw_map_popup(screen)

        self.inventory.draw(screen, self.font, title="Inventory")

    def _interact(self, name: str) -> None:
        if name == "shelf_a":
            if not self.label_a_found:
                self.label_a_found = True
                self.inventory.add_item("Label A: 3 then 1")
                self._set_message("Maintenance Label A: Activate circuit 3, then circuit 1.")
            else:
                self._set_message("Shelf A note: first activate circuits 3 then 1.")
            return

        if name == "shelf_b":
            if not self.label_b_found:
                self.label_b_found = True
                self.inventory.add_item("Label B: 4 then 2")
                self._set_message("Maintenance Label B: Finish with circuit 4, then circuit 2.")
            else:
                self._set_message("Shelf B note: finish with circuits 4 then 2.")
            return

        if name == "switch_panel":
            if not self.label_a_found or not self.label_b_found:
                self._set_message("You need both maintenance labels before configuring the switch panel.")
                return

            if self.light_grid_solved:
                self._set_message("Switch panel configured. Main line still needs a fuse.")
                return

            self.input_mode = "switch_panel"
            self.input_prompt = "ENTER SWITCH ORDER:"
            self.input_buffer = ""
            return

        if name == "crates":
            if not self.light_grid_solved:
                self._set_message("These supply crates are unlabeled. Restore the switch grid clue first.")
                return

            if not self.fuse_found:
                self.fuse_found = True
                self.inventory.add_item("Fuse")
                self._set_message("Found a replacement fuse inside the maintenance crates.")
            else:
                self._set_message("Only spare wiring remains in these crates.")
            return

        if name == "breaker":
            if self.power_restored:
                self._set_message("Breaker status: power already restored.")
                return

            if self.light_grid_solved and self.fuse_found:
                self.power_restored = True
                self._set_message("Power restored. Lift control system is now online.")
            else:
                self._set_message("Breaker locked. Configure the switch panel and install a fuse first.")
            return

        if name == "lift":
            if self.power_restored:
                self.completed = True
                self._set_message("Lift activated. Proceeding to the next sector.")
            else:
                self._set_message("Lift is offline. Restore power first.")
            return

        self._set_message("Nothing useful here.")

    def _submit_input(self) -> None:
        value = self.input_buffer.strip()

        if self.input_mode == "switch_panel":
            if value == self.switch_code:
                self.light_grid_solved = True
                self._set_message("Switch pattern accepted. Main line still needs a fuse.")
            else:
                self._set_message("Incorrect switch pattern.")

        self._close_input()

    def _close_input(self) -> None:
        self.input_mode = None
        self.input_buffer = ""

    def _set_message(self, text: str) -> None:
        self.message = text
        self.message_timer = 4.0

    def _draw_ui(self, screen: pygame.Surface) -> None:
        panel = pygame.Rect(10, 10, 460, 130)
        pygame.draw.rect(screen, (20, 20, 25), panel)
        pygame.draw.rect(screen, (200, 200, 210), panel, 2)

        lines = [
            f"Labels: {int(self.label_a_found) + int(self.label_b_found)}/2",
            f"Switch Grid: {'solved' if self.light_grid_solved else 'unsolved'}",
            f"Fuse: {'found' if self.fuse_found else 'missing'}",
            f"Power: {'restored' if self.power_restored else 'off'}",
            "[TAB] Inventory",
            "[H] Open Map",
        ]

        for i, line in enumerate(lines):
            text = self.font.render(line, True, (230, 230, 230))
            screen.blit(text, (panel.x + 10, panel.y + 8 + i * 18))

        if self.message_timer > 0:
            msg = self.font.render(self.message, True, (255, 230, 140))
            x = (self.screen_size[0] - msg.get_width()) // 2
            y = self.screen_size[1] - msg.get_height() - 10
            screen.blit(msg, (x, y))

        if self.near_target and not self.inventory.open and not self.input_mode and not self.show_map:
            lbl = self.font.render(
                f"[E] {self.near_target.replace('_', ' ').title()}",
                True,
                (255, 255, 255),
            )
            screen.blit(
                lbl,
                (
                    self.player.rect.centerx - lbl.get_width() // 2,
                    self.player.rect.top - 20,
                ),
            )

    def _draw_input_modal(self, screen: pygame.Surface) -> None:
        overlay = pygame.Surface(self.screen_size, pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (0, 0))

        rect = pygame.Rect(0, 0, 420, 200)
        rect.center = (self.screen_size[0] // 2, self.screen_size[1] // 2)

        pygame.draw.rect(screen, (28, 32, 40), rect)
        pygame.draw.rect(screen, (210, 210, 210), rect, 2)

        title = self.title_font.render(self.input_prompt, True, (255, 255, 255))
        entry = self.title_font.render(f"> {self.input_buffer}_", True, (0, 255, 180))
        hint = self.font.render(
            "Use the maintenance labels to determine the order.",
            True,
            (200, 200, 200),
        )

        screen.blit(title, (rect.x + 20, rect.y + 30))
        screen.blit(entry, (rect.x + 20, rect.y + 95))
        screen.blit(hint, (rect.x + 20, rect.y + 150))

    def _draw_map_popup(self, screen: pygame.Surface) -> None:
        overlay = pygame.Surface(self.screen_size, pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))

        box = pygame.Rect(0, 0, 600, 420)
        box.center = (self.screen_size[0] // 2, self.screen_size[1] // 2)

        pygame.draw.rect(screen, (24, 28, 36), box, border_radius=10)
        pygame.draw.rect(screen, (220, 220, 220), box, 2, border_radius=10)

        title = self.title_font.render("LEVEL 2 MAP", True, (255, 255, 255))
        close_text = self.font.render("Press H to close", True, (190, 190, 190))
        screen.blit(title, (box.x + 20, box.y + 15))
        screen.blit(close_text, (box.x + 20, box.y + 48))

        map_area = pygame.Rect(box.x + 40, box.y + 85, 520, 320)

        if self.map_image:
            screen.blit(self.map_image, map_area.topleft)
            pygame.draw.rect(screen, (255, 255, 255), map_area, 2)
        else:
            pygame.draw.rect(screen, (60, 65, 78), map_area)
            pygame.draw.rect(screen, (255, 255, 255), map_area, 2)

            txt1 = self.title_font.render("Map image not found", True, (255, 210, 120))
            txt2 = self.font.render("Add: assets/images/map_level2.png", True, (220, 220, 220))
            txt3 = self.font.render("You can draw it in Paint and save it there.", True, (220, 220, 220))

            screen.blit(txt1, (map_area.x + 110, map_area.y + 110))
            screen.blit(txt2, (map_area.x + 100, map_area.y + 170))
            screen.blit(txt3, (map_area.x + 70, map_area.y + 205))

    def _draw_glow(self, screen: pygame.Surface, rect: pygame.Rect) -> None:
        glow = pygame.Surface((rect.width + 16, rect.height + 16), pygame.SRCALPHA)
        pygame.draw.rect(glow, (255, 220, 120, 80), glow.get_rect(), border_radius=6)
        screen.blit(glow, (rect.x - 8, rect.y - 8))