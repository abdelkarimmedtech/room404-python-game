from __future__ import annotations

from pathlib import Path
import sys
import pygame

# =========================================================
# PROJECT PATH FIX
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# =========================================================
# IMPORTS
# =========================================================

from src.config import load_config, save_config
from src.game_state import GameState
from src.audio import AudioManager

from src.scenes.level1 import Level1Scene
from src.scenes.level2 import Level2Scene
from src.scenes.level3 import Level3Scene

from src.scenes.menu import StartMenuScene
from src.scenes.base import Scene
from src.ui.settings import SettingsMenu


# =========================================================
# DISPLAY
# =========================================================

def set_display(cfg) -> pygame.Surface:
    flags = pygame.SCALED

    if cfg.fullscreen:
        flags |= pygame.FULLSCREEN

    return pygame.display.set_mode(cfg.size, flags)


# =========================================================
# MAIN GAME
# =========================================================

def main() -> None:
    pygame.init()
    pygame.mixer.init()
    pygame.display.set_caption("Puzzle Room Game")

    cfg = load_config()

    screen = set_display(cfg)
    logical_size = cfg.size
    render_surface = pygame.Surface(logical_size)

    clock = pygame.time.Clock()
    audio = AudioManager(cfg)

    game_state = GameState()

    max_level = 3

    scenes = {
        1: Level1Scene,
        2: Level2Scene,
        3: Level3Scene,
    }

    def build_scene(level: int) -> Scene:
        if level == 1:
            return Level1Scene(logical_size, audio)

        return scenes[level](logical_size)

    current_level = 1

    settings = SettingsMenu(cfg)
    menu = StartMenuScene(cfg.size, audio)

    mode = "menu"
    scene = menu

    audio.play_music("menu")

    running = True

    while running:
        dt = clock.tick(60) / 1000.0

        screen_w, screen_h = screen.get_size()
        scale_x = logical_size[0] / screen_w
        scale_y = logical_size[1] / screen_h

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                running = False
                continue

            if event.type in (
                pygame.MOUSEMOTION,
                pygame.MOUSEBUTTONDOWN,
                pygame.MOUSEBUTTONUP,
            ):
                ex, ey = event.pos

                mapped = (
                    int(ex * scale_x),
                    int(ey * scale_y),
                )

                event = pygame.event.Event(
                    event.type,
                    {
                        **event.dict,
                        "pos": mapped,
                    },
                )

            if event.type == pygame.KEYDOWN:
                alt_pressed = event.mod & pygame.KMOD_ALT

                if event.key == pygame.K_F11 or (
                    event.key == pygame.K_RETURN and alt_pressed
                ):
                    cfg.fullscreen = not cfg.fullscreen
                    screen = set_display(cfg)

                    menu = StartMenuScene(cfg.size, audio)

                    if mode == "menu":
                        scene = menu
                    else:
                        scene = build_scene(current_level)

                    continue

                if event.key == pygame.K_ESCAPE and not settings.open:
                    settings.set_game_context(
                        current_level,
                        max_level=max_level,
                    )
                    settings.toggle()
                    continue

                # Quick level switching: only 1, 2, 3
                if event.key in (
                    pygame.K_1,
                    pygame.K_2,
                    pygame.K_3,
                ):
                    level = int(event.unicode)

                    mode = "game"
                    current_level = level
                    scene = build_scene(current_level)
                    audio.play_music("level")

                    continue

            if settings.handle_event(event):
                continue

            scene.handle_event(event)

        scene.update(dt)
        scene.draw(render_surface)
        settings.draw(render_surface)

        pygame.transform.smoothscale(
            render_surface,
            screen.get_size(),
            screen,
        )

        pygame.display.flip()

        # =====================================================
        # MENU ACTIONS
        # =====================================================

        if mode == "menu" and isinstance(scene, StartMenuScene):

            if scene.action == "start":
                mode = "game"
                current_level = 1
                scene = build_scene(current_level)
                audio.play_music("level")
                scene.action = None

            elif scene.action and scene.action.startswith("level:"):
                try:
                    selected_level = int(
                        scene.action.split(":", 1)[1]
                    )
                except ValueError:
                    selected_level = 1

                if selected_level > max_level:
                    selected_level = max_level

                mode = "game"
                current_level = selected_level
                scene = build_scene(current_level)
                audio.play_music("level")
                scene.action = None

            elif scene.action == "settings":
                settings.toggle()
                scene.action = None

            elif scene.action == "quit":
                running = False
                scene.action = None

        # =====================================================
        # LEVEL NEXT / REPEAT ACTIONS
        # =====================================================

        if (
            mode == "game"
            and hasattr(scene, "next_action")
            and scene.next_action
        ):
            if scene.next_action == "repeat":
                scene = build_scene(current_level)

            elif scene.next_action == "next":
                if current_level < max_level:
                    current_level += 1
                    scene = build_scene(current_level)
                else:
                    mode = "menu"
                    menu.reset()
                    scene = menu
                    audio.play_music("menu")

            scene.next_action = None

        # =====================================================
        # LEVEL COMPLETED
        # =====================================================

        if mode == "game" and scene.completed:

            if (
                scene.master_item
                and scene.master_item not in game_state.inventory_master
            ):
                game_state.inventory_master.append(scene.master_item)

            if current_level < max_level:
                current_level += 1
                scene = build_scene(current_level)
            else:
                mode = "menu"
                menu.reset()
                scene = menu
                audio.play_music("menu")

        # =====================================================
        # SETTINGS REQUESTS
        # =====================================================

        if settings.request_quit_to_menu:
            mode = "menu"
            menu.reset()
            scene = menu
            audio.play_music("menu")
            settings.request_quit_to_menu = False

        if settings.request_select_level is not None:
            selected_level = settings.request_select_level
            settings.request_select_level = None

            if selected_level > max_level:
                selected_level = max_level

            mode = "game"
            current_level = selected_level
            scene = build_scene(current_level)
            audio.play_music("level")

        if not settings.open and not settings.confirm_open:
            audio.refresh_volumes()
            save_config(cfg)

        if settings.request_quit:
            running = False

    save_config(cfg)
    pygame.quit()


if __name__ == "__main__":
    main()