from __future__ import annotations

from enum import Enum, auto
from pathlib import Path
import math
import random

import pygame

from src.assets import asset_path, load_image
from src.backgrounds import draw_grid_floor, draw_room_base
from src.entities.player import Player
from src.scenes.base import Scene
from src.systems.collision import build_pixel_colliders
from src.systems.interaction import InteractionManager
from src.ui.inventory import Inventory


# =========================================================
# ENUMS
# =========================================================

class GameState(Enum):
    PLAYING = auto()
    INVENTORY = auto()
    TERMINAL = auto()
    CUTSCENE = auto()


class InputMode(Enum):
    NONE = auto()
    FORMULA = auto()
    ACCESS_CODE = auto()


# =========================================================
# PARTICLES
# =========================================================

class Particle:
    def __init__(self, x: float, y: float, color=(120, 255, 255)):
        self.x = x
        self.y = y
        self.radius = random.randint(2, 5)
        self.life = random.uniform(0.4, 1.2)
        self.max_life = self.life
        self.vel_x = random.uniform(-45, 45)
        self.vel_y = random.uniform(-90, -25)
        self.color = color

    def update(self, dt: float):
        self.life -= dt
        self.x += self.vel_x * dt
        self.y += self.vel_y * dt

    def draw(self, screen: pygame.Surface):
        if self.life <= 0:
            return

        alpha = int((self.life / self.max_life) * 255)

        surf = pygame.Surface(
            (self.radius * 4, self.radius * 4),
            pygame.SRCALPHA,
        )

        pygame.draw.circle(
            surf,
            (*self.color, alpha),
            (self.radius * 2, self.radius * 2),
            self.radius,
        )

        screen.blit(surf, (self.x, self.y))


# =========================================================
# INTERACTABLES
# =========================================================

class Interactable:
    def __init__(
        self,
        name: str,
        rect: pygame.Rect,
        interact_text: str,
    ):
        self.name = name
        self.rect = rect
        self.interact_text = interact_text
        self.solved = False

    def interact(self, scene):
        pass


class ChemistryStation(Interactable):
    def interact(self, scene):
        if self.solved:
            scene.set_message("Catalyst base already synthesized.")
            return

        self.solved = True
        scene.chemistry_done = True

        scene.inventory.add_item("Catalyst Base")

        scene.spawn_particles(
            self.rect.centerx,
            self.rect.centery,
            color=(0, 255, 160),
        )

        scene.set_message(
            "Catalyst Base created. Now restore the lab power."
        )


class CircuitPanel(Interactable):
    def interact(self, scene):
        if self.solved:
            scene.set_message("Power grid is already online.")
            return

        self.solved = True
        scene.circuit_done = True

        scene.spawn_particles(
            self.rect.centerx,
            self.rect.centery,
            color=(255, 220, 80),
        )

        scene.set_message(
            "Power restored. The terminal is now active."
        )


class InputTerminal(Interactable):
    def interact(self, scene):
        if self.solved:
            scene.set_message("Terminal already unlocked. Final Catalyst is ready.")
            return

        if not scene.circuit_done:
            scene.set_message("Terminal offline. Restore power first.")
            return

        if not scene.chemistry_done:
            scene.set_message("You need to create the Catalyst Base first.")
            return

        scene.game_state = GameState.TERMINAL
        scene.input_mode = InputMode.FORMULA
        scene.input_buffer = ""

        scene.input_prompt = (
            "Catalyst stabilization equation:\n"
            "(8 / 2) + (3 - 1) = ?"
        )


class LabDoor(Interactable):
    def interact(self, scene):
        missing = []

        if not scene.chemistry_done:
            missing.append("catalyst")

        if not scene.circuit_done:
            missing.append("power")

        if not scene.formula_solved:
            missing.append("terminal unlock")

        if missing:
            scene.set_message(
                "Door sealed. Missing: " + ", ".join(missing) + "."
            )
            return

        scene.start_door_sequence()


# =========================================================
# LEVEL 3 SCENE
# =========================================================

class Level3Scene(Scene):

    def __init__(self, screen_size: tuple[int, int]) -> None:
        super().__init__()

        self.screen_size = screen_size

        self.font = pygame.font.SysFont("Consolas", 18)
        self.title_font = pygame.font.SysFont(
            "Consolas",
            24,
            bold=True,
        )
        self.big_font = pygame.font.SysFont(
            "Consolas",
            34,
            bold=True,
        )

        self.game_state = GameState.PLAYING

        self.input_mode = InputMode.NONE
        self.input_buffer = ""
        self.input_prompt = ""

        self.message = "Welcome to the Neural Lab. Access restricted."
        self.message_timer = 6.0

        self.TILE_SIZE = 64

        self.player = Player(
            screen_size,
            self.grid_point(2, 8.5),
            speed=240,
        )

        self.inventory = Inventory()

        self.chemistry_done = False
        self.circuit_done = False
        self.formula_solved = False

        self.completed = False
        self.door_open = False
        self.door_animation = 0

        self.camera_shake = 0

        self.objectives = [
            "Create catalyst",
            "Restore power",
            "Unlock terminal",
            "Escape laboratory",
        ]

        self.particles: list[Particle] = []

        # =====================================================
        # OBJECT POSITIONS
        # =====================================================
        # Door is moved away from the big machine.
        # It is now clearly visible on the upper wall.
        self.interactables_rects = {
            "chem_station": self.grid_rect(4, 6, 2, 4),
            "circuit_panel": self.grid_rect(24, 5, 1, 2),
            "input_terminal": self.grid_rect(15, 7, 2, 4),
            "lab_door": self.grid_rect(7, 1, 2, 3),
        }

        self.decor_props = {
            "hub": self.grid_rect(12, 2, 7, 5),
            "neural_tower": self.grid_rect(19, 1, 2, 5),
            "chem_cyan": self.grid_rect(2, 8, 1, 3),
            "chem_green": self.grid_rect(7, 8, 1, 4),
            "bypass_lever": self.grid_rect(26, 7, 1, 3),
        }

        # =====================================================
        # IMAGES
        # =====================================================

        self.prop_images = self._load_props()
        self.prop_rects = self._build_prop_rects()

        # =====================================================
        # INTERACTABLE OBJECTS
        # =====================================================

        self.interactable_objects = {
            "chem_station": ChemistryStation(
                "chem_station",
                self.interactables_rects["chem_station"],
                "Synthesize catalyst",
            ),
            "circuit_panel": CircuitPanel(
                "circuit_panel",
                self.interactables_rects["circuit_panel"],
                "Restore power",
            ),
            "input_terminal": InputTerminal(
                "input_terminal",
                self.interactables_rects["input_terminal"],
                "Access terminal",
            ),
            "lab_door": LabDoor(
                "lab_door",
                self.interactables_rects["lab_door"],
                "Open exit door",
            ),
        }

        self.interactions = InteractionManager(
            self.interactables_rects
        )

        # =====================================================
        # COLLISION
        # =====================================================

        self.wall_thickness = self.TILE_SIZE // 3

        self.boundary_rects = [
            pygame.Rect(
                0,
                0,
                screen_size[0],
                self.wall_thickness,
            ),
            pygame.Rect(
                0,
                screen_size[1] - self.wall_thickness,
                screen_size[0],
                self.wall_thickness,
            ),
            pygame.Rect(
                0,
                0,
                self.wall_thickness,
                screen_size[1],
            ),
            pygame.Rect(
                screen_size[0] - self.wall_thickness,
                0,
                self.wall_thickness,
                screen_size[1],
            ),
        ]

        self.pixel_blockers = build_pixel_colliders(
            self.prop_rects,
            self.prop_images,
            solid_rects=[
                *self.boundary_rects,
                self.interactables_rects["lab_door"],
            ],
            ignore={
                "chem_cyan",
                "chem_green",
            },
        )

    # =========================================================
    # GRID HELPERS
    # =========================================================

    def grid_point(
        self,
        x: float,
        y: float,
    ) -> tuple[int, int]:

        return (
            int(x * self.TILE_SIZE),
            int(y * self.TILE_SIZE),
        )

    def grid_rect(
        self,
        x: int,
        y: int,
        w_tiles: int,
        h_tiles: int,
    ) -> pygame.Rect:

        return pygame.Rect(
            x * self.TILE_SIZE,
            y * self.TILE_SIZE,
            w_tiles * self.TILE_SIZE,
            h_tiles * self.TILE_SIZE,
        )

    # =========================================================
    # IMAGE LOADING
    # =========================================================

    def _scale_image(
        self,
        image: pygame.Surface,
        scale: float,
    ) -> pygame.Surface:

        return pygame.transform.scale(
            image,
            (
                int(image.get_width() * scale),
                int(image.get_height() * scale),
            ),
        )

    def _load_props(self):

        def load_level3_scaled(name, scale):
            path = asset_path(
                "ui",
                "Level3",
                name,
            )

            if Path(path).exists():
                image = load_image(path)

                return self._scale_image(
                    image,
                    scale,
                )

            return None

        return {
            "hub": load_level3_scaled("Sprite-0011.png", 1),
            "neural_tower": load_level3_scaled("part-0010.png", 1),
            "chem_station": load_level3_scaled("part-0006.png", 1),
            "chem_cyan": load_level3_scaled("part-0002.png", 1),
            "chem_green": load_level3_scaled("part-0003.png", 1),
            "circuit_panel": load_level3_scaled("part-0008.png", 1),
            "bypass_lever": load_level3_scaled("part-0009.png", 1),
            "input_terminal": load_level3_scaled("part-0012.png", 1),

            # Bigger door, easier to notice.
            "lab_door": load_level3_scaled("door.png", 1.35),
        }

    def _build_prop_rects(self):

        rects = {}

        for name, base_rect in {
            **self.interactables_rects,
            **self.decor_props,
        }.items():

            image = self.prop_images.get(name)

            if image:
                image_rect = image.get_rect()

                # Door is aligned with its collision area but made clearer.
                if name == "lab_door":
                    image_rect.midtop = base_rect.midtop
                else:
                    image_rect.topleft = base_rect.topleft

                rects[name] = image_rect

            else:
                rects[name] = base_rect.copy()

        return rects

    # =========================================================
    # EVENTS
    # =========================================================

    def handle_event(self, event):

        if self.inventory.open:
            if (
                event.type == pygame.KEYDOWN
                and event.key in (
                    pygame.K_i,
                    pygame.K_TAB,
                    pygame.K_ESCAPE,
                )
            ):
                self.inventory.toggle()

            return

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_e:
                if self.interactions.near_target:
                    obj = self.interactable_objects.get(
                        self.interactions.near_target
                    )

                    if obj:
                        obj.interact(self)

            if event.key in (
                pygame.K_i,
                pygame.K_TAB,
            ):
                self.inventory.toggle()

        if (
            event.type == pygame.KEYDOWN
            and self.input_mode != InputMode.NONE
        ):

            if event.key == pygame.K_ESCAPE:
                self.close_input()
                return

            if event.key in (
                pygame.K_RETURN,
                pygame.K_KP_ENTER,
            ):
                self.submit_input()
                return

            if event.key == pygame.K_BACKSPACE:
                self.input_buffer = self.input_buffer[:-1]
                return

            if event.unicode:
                self.input_buffer += event.unicode

    # =========================================================
    # UPDATE
    # =========================================================

    def update(self, dt: float):

        if self.message_timer > 0:
            self.message_timer -= dt

        if self.camera_shake > 0:
            self.camera_shake -= dt

        allow_input = (
            self.game_state == GameState.PLAYING
            and not self.inventory.open
        )

        self.player.update(
            dt,
            self.pixel_blockers,
            allow_input=allow_input,
        )

        self.interactions.update(
            self.player.rect,
            self.player.facing,
        )

        for particle in self.particles[:]:
            particle.update(dt)

            if particle.life <= 0:
                self.particles.remove(particle)

        if self.door_open:
            self.door_animation += 130 * dt

    # =========================================================
    # DRAW
    # =========================================================

    def draw(self, screen):

        shake_x = 0
        shake_y = 0

        if self.camera_shake > 0:
            shake_x = random.randint(-4, 4)
            shake_y = random.randint(-4, 4)

        world = pygame.Surface(self.screen_size)

        draw_room_base(
            world,
            (52, 64, 75),
            (38, 45, 55),
        )

        draw_grid_floor(
            world,
            64,
            (90, 105, 120),
        )

        self.draw_lab_atmosphere(world)
        self.draw_walls(world)

        draw_list = []

        for name, rect in self.prop_rects.items():
            draw_list.append((name, rect))

        draw_list.append(("player", self.player.rect))

        draw_list.sort(
            key=lambda item: item[1].bottom
        )

        for name, rect in draw_list:

            if name == "player":
                self.player.draw(world)
                continue

            image = self.prop_images.get(name)

            if image:
                if name == "lab_door":
                    y_offset = -self.door_animation

                    world.blit(
                        image,
                        (rect.x, rect.y + y_offset),
                    )

                    self.draw_exit_marker(world, rect)

                else:
                    world.blit(image, rect)

            if self.interactions.near_target == name:
                self.draw_glow(world, rect)

        for particle in self.particles:
            particle.draw(world)

        screen.blit(world, (shake_x, shake_y))

        self.draw_ui(screen)

    def draw_walls(self, screen):
        for wall in self.boundary_rects:
            pygame.draw.rect(
                screen,
                (34, 40, 50),
                wall,
            )

    def draw_lab_atmosphere(self, screen):
        """
        Subtle decorative lines.
        This gives the room more style without darkening the player.
        """
        pulse = math.sin(pygame.time.get_ticks() * 0.002) * 20
        alpha = int(45 + pulse)

        glow = pygame.Surface(
            self.screen_size,
            pygame.SRCALPHA,
        )

        pygame.draw.line(
            glow,
            (80, 255, 220, alpha),
            (self.grid_point(12, 2)),
            (self.grid_point(19, 2)),
            2,
        )

        pygame.draw.line(
            glow,
            (80, 255, 220, alpha),
            (self.grid_point(15, 7)),
            (self.grid_point(18, 4)),
            2,
        )

        screen.blit(glow, (0, 0))

    def draw_exit_marker(self, screen, rect):
        """
        Makes the door look like an important exit.
        """
        if self.door_open:
            label_text = "EXIT OPEN"
            color = (0, 255, 140)
        else:
            label_text = "EXIT"
            color = (255, 220, 120)

        label = self.font.render(
            label_text,
            True,
            color,
        )

        label_x = rect.centerx - label.get_width() // 2
        label_y = max(30, rect.y - 26)

        screen.blit(label, (label_x, label_y))

    # =========================================================
    # INPUT LOGIC
    # =========================================================

    def submit_input(self):

        if self.input_mode == InputMode.FORMULA:

            answer = self.input_buffer.strip()

            if answer == "6":
                self.formula_solved = True

                self.inventory.remove_item("Catalyst Base")
                self.inventory.add_item("Final Catalyst")

                self.spawn_particles(
                    self.player.rect.centerx,
                    self.player.rect.centery,
                    color=(120, 255, 255),
                )

                self.set_message(
                    "Formula correct. Final Catalyst stabilized."
                )

                self.camera_shake = 0.4

                terminal = self.interactable_objects[
                    "input_terminal"
                ]
                terminal.solved = True

            else:
                self.set_message(
                    "Incorrect equation. Hint: solve each bracket first."
                )

        self.close_input()

    def close_input(self):

        self.input_mode = InputMode.NONE
        self.input_buffer = ""
        self.input_prompt = ""
        self.game_state = GameState.PLAYING

    # =========================================================
    # HELPERS
    # =========================================================

    def spawn_particles(self, x, y, color=(120, 255, 255)):

        for _ in range(28):
            self.particles.append(
                Particle(x, y, color=color)
            )

    def start_door_sequence(self):

        if self.door_open:
            return

        self.door_open = True
        self.completed = True
        self.camera_shake = 1.2

        self.spawn_particles(
            self.interactables_rects["lab_door"].centerx,
            self.interactables_rects["lab_door"].centery,
            color=(0, 255, 140),
        )

        self.set_message(
            "ACCESS GRANTED - Neural Lab exit open."
        )

    def set_message(self, text):

        self.message = text
        self.message_timer = 4.5

    # =========================================================
    # UI
    # =========================================================

    def draw_ui(self, screen):

        panel = pygame.Surface(
            (420, 168),
            pygame.SRCALPHA,
        )

        panel.fill((12, 15, 22, 225))

        pygame.draw.rect(
            panel,
            (80, 255, 240, 90),
            panel.get_rect(),
            2,
            border_radius=8,
        )

        screen.blit(panel, (12, 12))

        title = self.title_font.render(
            "NEURAL LAB",
            True,
            (120, 255, 255),
        )

        screen.blit(title, (30, 26))

        y = 67

        states = [
            self.chemistry_done,
            self.circuit_done,
            self.formula_solved,
            self.completed,
        ]

        for objective, state in zip(
            self.objectives,
            states,
        ):

            color = (
                (0, 255, 140)
                if state
                else (255, 220, 120)
            )

            mark = "X" if state else " "

            txt = self.font.render(
                f"[{mark}] {objective}",
                True,
                color,
            )

            screen.blit(txt, (35, y))

            y += 25

        if self.message_timer > 0:
            self.draw_message(screen)

        if (
            self.interactions.near_target
            and self.input_mode == InputMode.NONE
            and not self.inventory.open
        ):
            self.draw_interaction_label(screen)

        if self.input_mode != InputMode.NONE:
            self.draw_terminal(screen)

        self.inventory.draw(
            screen,
            self.font,
            title="Inventory",
        )

    def draw_message(self, screen):

        msg = self.font.render(
            self.message,
            True,
            (235, 235, 235),
        )

        background = pygame.Surface(
            (msg.get_width() + 24, 34),
            pygame.SRCALPHA,
        )

        background.fill((10, 12, 18, 185))

        x = 20
        y = screen.get_height() - 48

        screen.blit(background, (x, y))
        screen.blit(msg, (x + 12, y + 8))

    def draw_interaction_label(self, screen):

        target_name = self.interactions.near_target
        obj = self.interactable_objects.get(target_name)

        if obj:
            text = f"[E] {obj.interact_text}"
        else:
            text = "[E] INTERACT"

        label = self.font.render(
            text,
            True,
            (255, 255, 255),
        )

        label_bg = pygame.Surface(
            (label.get_width() + 18, 30),
            pygame.SRCALPHA,
        )

        label_bg.fill((0, 0, 0, 170))

        x = self.player.rect.centerx - label_bg.get_width() // 2
        y = self.player.rect.top - 34

        screen.blit(label_bg, (x, y))
        screen.blit(label, (x + 9, y + 7))

    def draw_terminal(self, screen):

        rect = pygame.Rect(
            230,
            150,
            screen.get_width() - 460,
            270,
        )

        pygame.draw.rect(
            screen,
            (8, 15, 12),
            rect,
            border_radius=8,
        )

        pygame.draw.rect(
            screen,
            (0, 255, 120),
            rect,
            2,
            border_radius=8,
        )

        title = self.big_font.render(
            "ACCESS TERMINAL",
            True,
            (0, 255, 120),
        )

        screen.blit(
            title,
            (rect.x + 20, rect.y + 20),
        )

        lines = self.input_prompt.split("\n")

        y = rect.y + 95

        for line in lines:
            txt = self.font.render(
                line,
                True,
                (0, 255, 120),
            )

            screen.blit(txt, (rect.x + 24, y))

            y += 32

        value = self.font.render(
            "> " + self.input_buffer,
            True,
            (255, 255, 255),
        )

        screen.blit(
            value,
            (
                rect.x + 24,
                rect.y + 205,
            ),
        )

        hint = self.font.render(
            "Press ENTER to submit / ESC to cancel",
            True,
            (170, 170, 170),
        )

        screen.blit(
            hint,
            (
                rect.x + 24,
                rect.y + 235,
            ),
        )

    def draw_glow(
        self,
        screen,
        rect,
    ):

        pulse = (
            math.sin(
                pygame.time.get_ticks() * 0.008
            )
            * 20
        )

        alpha = int(55 + pulse)

        glow = pygame.Surface(
            (
                rect.width + 22,
                rect.height + 22,
            ),
            pygame.SRCALPHA,
        )

        pygame.draw.rect(
            glow,
            (255, 220, 120, alpha),
            glow.get_rect(),
            border_radius=10,
        )

        screen.blit(
            glow,
            (
                rect.x - 11,
                rect.y - 11,
            ),
        )