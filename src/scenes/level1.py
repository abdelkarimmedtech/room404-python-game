from __future__ import annotations

from pathlib import Path
import pygame

from src.assets import asset_path, load_image
from src.backgrounds import draw_grid_floor, draw_room_base
from src.scenes.base import Scene
from src.audio import AudioManager
from src.entities.player import Player
from src.systems.collision import build_pixel_colliders
from src.systems.interaction import InteractionManager
from src.ui.inventory import Inventory


class Level1Scene(Scene):
    def __init__(
        self, screen_size: tuple[int, int], audio: AudioManager | None = None
    ) -> None:
        super().__init__()
        self.screen_size = screen_size
        self.audio = audio

        # --- 1. GAME STATE ---
        self.keys_found: set[str] = set()
        self.doc_pieces_found = 0
        self.computer_solved = False
        self.door_unlocked = False
        self.level_complete_menu = False
        self.next_action: str | None = None

        # The code is split across 4 documents
        self.doc_clues = {1: "4", 2: "3", 3: "1", 4: "2"}
        self.correct_code = "4312"

        # Input / UI States
        self.input_mode: str | None = None  # "computer", "door", or None
        self.input_buffer = ""
        self.input_prompt = ""
        self.inventory = Inventory()
        self.message = "Escape the office. Find clues."
        self.message_timer = 5.0

        # --- 2. LAYOUT SETUP (Using a Grid System) ---
        self.TILE_SIZE = 64
        self.cols = screen_size[0] // self.TILE_SIZE
        self.rows = screen_size[1] // self.TILE_SIZE

        # Load Player + animation
        self.player = Player(screen_size, self.grid_point(3, 9), speed=220)
        self.font = pygame.font.SysFont("Consolas", 18)
        self.title_font = pygame.font.SysFont("Consolas", 24, bold=True)

        # Define Interactables using Grid Coordinates
        self.interactables: dict[str, pygame.Rect] = {
            # Zone A - Left cubicle
            "cabinet": self.grid_rect(1, 1, 2, 2),
            "desk": self.grid_rect(1, 4, 3, 2),
            "computer": self.grid_rect(1, 6, 3, 2),
            "chair": self.grid_rect(4, 7, 1, 1),
            # Zone B - Center
            "stamping_table": self.grid_rect(7, 3, 3, 2),
            "worker": self.grid_rect(8, 2, 1, 1),
            "writing_table": self.grid_rect(7, 7, 3, 2),
            # Zone C - Right exit area
            "plant": self.grid_rect(16, 8, 1, 2),
            "trash": self.grid_rect(15, 8, 1, 1),
            "door_panel": self.grid_rect(17, 4, 1, 1),
        }

        self.door_rect = self.grid_rect(17, 3, 1, 1)
        self.partition_rects: list[pygame.Rect] = []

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

        # Mappings
        self.hidden_key_locations = {
            "chair": "red",
            "cabinet": "blue",
            "plant": "green",
        }

        self.doc_locations = {
            "desk": 1,
            "writing_table": 2,
            "stamping_table": 3,
            "trash": 4,
        }

        self.found_doc_indices: set[int] = set()

        self.interactions = InteractionManager(self.interactables)
        self.prop_images = self._load_props()
        self.prop_rects = self._build_prop_rects()
        self.pixel_blockers = build_pixel_colliders(
            self.prop_rects,
            self.prop_images,
            solid_rects=[*self.partition_rects, *self.boundary_rects, self.door_rect],
            ignore={"door_panel"},
        )

    def grid_pos(self, x: float, y: float) -> tuple[int, int]:
        return (int(x * self.TILE_SIZE), int(y * self.TILE_SIZE))

    def grid_point(self, x: float, y: float) -> tuple[int, int]:
        return (int(x * self.TILE_SIZE), int(y * self.TILE_SIZE))

    def grid_rect(self, x: int, y: int, w_tiles: int, h_tiles: int) -> pygame.Rect:
        return pygame.Rect(
            x * self.TILE_SIZE,
            y * self.TILE_SIZE,
            w_tiles * self.TILE_SIZE,
            h_tiles * self.TILE_SIZE,
        )

    def _build_prop_rects(self) -> dict[str, pygame.Rect]:
        rects: dict[str, pygame.Rect] = {}
        for name, base_rect in self.interactables.items():
            image = self.prop_images.get(name)
            if image:
                image_rect = image.get_rect()
                image_rect.midbottom = base_rect.midbottom
                rects[name] = image_rect
            else:
                rects[name] = base_rect.copy()
        return rects

    def _load_props(self) -> dict[str, pygame.Surface | None]:
        def load_base(name: str) -> pygame.Surface | None:
            path = asset_path("ui", "Office", name)
            if Path(path).exists():
                return load_image(path)
            return None

        def scale_to_rect(
            image: pygame.Surface | None, rect: pygame.Rect
        ) -> pygame.Surface | None:
            if not image:
                return None
            scale = min(
                rect.width // image.get_width(),
                rect.height // image.get_height(),
            )
            scale = max(1, scale)
            size = (image.get_width() * scale, image.get_height() * scale)
            return pygame.transform.scale(image, size)

        door_base = load_base("DoorUVArt(1024x1024).png")
        door_image = None
        if door_base:
            door_image = pygame.transform.scale(door_base, self.door_rect.size)

        props = {
            "desk": scale_to_rect(
                load_base("desk(64x32).png"), self.interactables["desk"]
            ),
            "computer": scale_to_rect(
                load_base("desk-with-pc(64x64).png"),
                self.interactables["computer"],
            ),
            "chair": scale_to_rect(
                load_base("Chair(16x16).png"), self.interactables["chair"]
            ),
            "cabinet": scale_to_rect(
                load_base("cabinet(64x64).png"), self.interactables["cabinet"]
            ),
            "writing_table": scale_to_rect(
                load_base("writing-table(64x64).png"),
                self.interactables["writing_table"],
            ),
            "stamping_table": scale_to_rect(
                load_base("stamping-table(64x32).png"),
                self.interactables["stamping_table"],
            ),
            "plant": scale_to_rect(
                load_base("plant(32x32).png"), self.interactables["plant"]
            ),
            "trash": scale_to_rect(
                load_base("Trash(16x16).png"), self.interactables["trash"]
            ),
            "worker": scale_to_rect(
                load_base("worker1(64x64).png"), self.interactables["worker"]
            ),
            "partition_v": scale_to_rect(
                load_base("office-partitions(shape I)(64x64).png"),
                pygame.Rect(0, 0, 0, 0),
            ),
            "door": door_image,
        }

        worker_img = props.get("worker")
        if worker_img:
            size = (
                int(worker_img.get_width() * 2.0),
                int(worker_img.get_height() * 2.0),
            )
            props["worker"] = pygame.transform.scale(worker_img, size)

        computer_img = props.get("computer")
        if computer_img:
            size = (
                int(computer_img.get_width() * 1.25),
                int(computer_img.get_height() * 1.25),
            )
            props["computer"] = pygame.transform.scale(computer_img, size)

        plant_img = props.get("plant")
        if plant_img:
            size = (
                int(plant_img.get_width() * 2.0),
                int(plant_img.get_height() * 2.0),
            )
            props["plant"] = pygame.transform.scale(plant_img, size)

        if not self.partition_rects:
            props.pop("partition_v", None)

        return props

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.level_complete_menu:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    self.next_action = "repeat"
                elif event.key == pygame.K_n:
                    self.next_action = "next"
            return

        if self.input_mode:
            if event.type == pygame.KEYDOWN:
                if (
                    event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE)
                    and len(self.input_buffer) == 0
                ):
                    self._close_input()
                elif event.key == pygame.K_RETURN:
                    self._submit_input()
                elif event.key == pygame.K_BACKSPACE:
                    self.input_buffer = self.input_buffer[:-1]
                elif event.unicode.isalnum():
                    self.input_buffer += event.unicode
            return

        if self.inventory.open:
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_e, pygame.K_i, pygame.K_TAB, pygame.K_ESCAPE):
                    self.inventory.toggle()
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_e:
                if self.interactions.near_target:
                    self._interact(self.interactions.near_target)

            if event.key in (pygame.K_i, pygame.K_TAB):
                self.inventory.toggle()

    def update(self, dt: float) -> None:
        if self.message_timer > 0:
            self.message_timer = max(0.0, self.message_timer - dt)

        allow_input = not self.input_mode and not self.inventory.open
        self.player.update(dt, self.pixel_blockers, allow_input=allow_input)
        self.interactions.update(self.player.rect, self.player.facing)

    def _interact(self, name: str) -> None:
        if name in self.hidden_key_locations:
            color = self.hidden_key_locations[name]
            if color not in self.keys_found:
                self.keys_found.add(color)
                self.inventory.add_item(f"{color.title()} Key")
                self._set_message(f"Found {color.upper()} KEY.")
                if self.audio:
                    self.audio.play_sfx("pickup")
            else:
                self._set_message("Already checked here.")
            return

        if name in self.doc_locations:
            doc_id = self.doc_locations[name]
            if doc_id not in self.found_doc_indices:
                self.found_doc_indices.add(doc_id)
                self.doc_pieces_found += 1
                code_char = self.doc_clues[doc_id]
                self.inventory.add_item(f"Document #{doc_id}: Number {code_char}")
                self._set_message(
                    f"Found Document {doc_id}. It shows the number {code_char}."
                )
                if self.audio:
                    self.audio.play_sfx("paper")
            else:
                self._set_message("You already took this document.")
            return

        if name == "computer":
            if not self.computer_solved:
                self.input_mode = "computer"
                self.input_prompt = "MATH CHECK: 2 + 2 = ?"
                self.input_buffer = ""
            else:
                self._set_message(
                    "Computer hint: use the 4 document numbers in order 1, 2, 3, 4."
                )
            return

        if name == "door_panel":
            if len(self.keys_found) < 3:
                self._set_message(
                    f"Door locked. You still need {3 - len(self.keys_found)} key(s)."
                )
                return

            if not self.computer_solved:
                self._set_message("Solve the computer first to learn the document order.")
                return

            if self.doc_pieces_found < 4:
                self._set_message(
                    f"You still need {4 - self.doc_pieces_found} document(s) to build the code."
                )
                return

            self.input_mode = "door"
            self.input_prompt = "ENTER ACCESS CODE:"
            self.input_buffer = ""
            return

        if name == "worker":
            self._set_message("Worker: 'I threw one of the documents in the trash.'")
            return

        self._set_message("Nothing useful here.")

    def _submit_input(self) -> None:
        val = self.input_buffer.strip()

        if self.input_mode == "computer":
            if val == "4":
                self.computer_solved = True
                self._set_message(
                    "Correct. Door hint: use the 4 document numbers in order 1, 2, 3, 4."
                )
            else:
                self._set_message("Incorrect.")

        elif self.input_mode == "door":
            if val == self.correct_code:
                self.door_unlocked = True
                self.level_complete_menu = True
                self._set_message("ACCESS GRANTED.")
            else:
                self._set_message("ACCESS DENIED.")

        self._close_input()

    def _close_input(self) -> None:
        self.input_mode = None
        self.input_buffer = ""

    def _set_message(self, text: str) -> None:
        self.message = text
        self.message_timer = 4.5

    def draw(self, screen: pygame.Surface) -> None:
        draw_room_base(screen, wall_color=(40, 45, 50), floor_color=(30, 30, 32))

        room_area = pygame.Rect(
            self.wall_thickness,
            self.wall_thickness,
            self.screen_size[0] - 2 * self.wall_thickness,
            self.screen_size[1] - 2 * self.wall_thickness,
        )
        pygame.draw.rect(screen, (60, 62, 70), room_area)

        tile = 32
        for y in range(room_area.top, room_area.bottom, tile):
            for x in range(room_area.left, room_area.right, tile):
                color = (
                    (60, 62, 70) if (x // tile + y // tile) % 2 == 0 else (55, 57, 65)
                )
                pygame.draw.rect(screen, color, pygame.Rect(x, y, tile, tile))

        draw_grid_floor(screen, self.TILE_SIZE, (45, 45, 45))

        for wall in self.boundary_rects:
            pygame.draw.rect(screen, (40, 45, 50), wall)

        if self.partition_rects:
            partition_v = self.prop_images.get("partition_v")
            if partition_v:
                screen.blit(
                    partition_v,
                    partition_v.get_rect(topleft=self.partition_rects[0].topleft),
                )
            else:
                pygame.draw.rect(screen, (80, 90, 100), self.partition_rects[0])

        draw_list: list[tuple[str, pygame.Rect]] = []
        for name, rect in self.prop_rects.items():
            draw_list.append((name, rect))
        draw_list.append(("door", self.door_rect))
        draw_list.append(("player", self.player.rect))
        draw_list.sort(key=lambda item: item[1].bottom)

        for name, rect in draw_list:
            if name == "player":
                self.player.draw(screen)
                continue

            if name == "door":
                door_image = self.prop_images.get("door")
                if door_image:
                    screen.blit(door_image, self.door_rect)
                else:
                    pygame.draw.rect(screen, (210, 210, 215), self.door_rect)
                    pygame.draw.rect(screen, (140, 140, 145), self.door_rect, 3)
                continue

            if name == "door_panel":
                pygame.draw.rect(screen, (70, 90, 120), rect)
                if self.interactions.near_target == "door_panel":
                    self._draw_glow(screen, rect)
                continue

            image = self.prop_images.get(name)
            if image:
                screen.blit(image, rect)
            else:
                pygame.draw.rect(screen, (100, 100, 120), rect)
                pygame.draw.rect(screen, (30, 30, 30), rect, 2)

            if self.interactions.near_target == name:
                self._draw_glow(screen, rect)

        self._draw_hud(screen)

        if self.input_mode:
            self._draw_input_modal(screen)

        if self.level_complete_menu:
            self._draw_level_complete_menu(screen)

        self.inventory.draw(screen, self.font, title="Inventory")

    def _draw_hud(self, screen: pygame.Surface) -> None:
        w, h = screen.get_size()

        if self.message_timer > 0:
            text = self.font.render(self.message, True, (255, 255, 100))
            bg_rect = text.get_rect(center=(w // 2, h - 80))
            pygame.draw.rect(screen, (0, 0, 0), bg_rect.inflate(20, 10))
            screen.blit(text, bg_rect)

        stats = [
            f"Keys: {len(self.keys_found)}/3",
            f"Docs: {self.doc_pieces_found}/4",
            "[TAB] Inventory",
        ]
        for i, line in enumerate(stats):
            s = self.font.render(line, True, (200, 200, 200))
            screen.blit(s, (10, 10 + i * 20))

        if (
            self.interactions.near_target
            and not self.input_mode
            and not self.inventory.open
        ):
            lbl = self.font.render(
                f"[E] {self.interactions.near_target.replace('_', ' ').title()}",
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

        center_x, center_y = self.screen_size[0] // 2, self.screen_size[1] // 2
        rect = pygame.Rect(0, 0, 400, 200)
        rect.center = (center_x, center_y)
        pygame.draw.rect(screen, (30, 30, 40), rect)
        pygame.draw.rect(screen, (200, 200, 200), rect, 2)

        prompt_surf = self.title_font.render(self.input_prompt, True, (255, 255, 255))
        input_surf = self.title_font.render(
            f"> {self.input_buffer}_", True, (0, 255, 0)
        )

        screen.blit(prompt_surf, (rect.x + 20, rect.y + 30))
        screen.blit(input_surf, (rect.x + 20, rect.y + 100))

    def _draw_glow(self, screen: pygame.Surface, rect: pygame.Rect) -> None:
        glow = pygame.Surface((rect.width + 16, rect.height + 16), pygame.SRCALPHA)
        pygame.draw.rect(glow, (255, 220, 120, 80), glow.get_rect(), border_radius=6)
        screen.blit(glow, (rect.x - 8, rect.y - 8))

    def _draw_level_complete_menu(self, screen: pygame.Surface) -> None:
        overlay = pygame.Surface(self.screen_size, pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))

        rect = pygame.Rect(0, 0, 500, 200)
        rect.center = (self.screen_size[0] // 2, self.screen_size[1] // 2)

        pygame.draw.rect(screen, (30, 30, 40), rect)
        pygame.draw.rect(screen, (220, 220, 220), rect, 2)

        title = self.title_font.render("ACCESS GRANTED", True, (0, 255, 0))
        line1 = self.font.render("Press N to go to Level 2", True, (255, 255, 255))
        line2 = self.font.render("Press R to replay Level 1", True, (255, 255, 255))

        screen.blit(title, title.get_rect(center=(rect.centerx, rect.y + 50)))
        screen.blit(line1, line1.get_rect(center=(rect.centerx, rect.y + 100)))
        screen.blit(line2, line2.get_rect(center=(rect.centerx, rect.y + 140)))