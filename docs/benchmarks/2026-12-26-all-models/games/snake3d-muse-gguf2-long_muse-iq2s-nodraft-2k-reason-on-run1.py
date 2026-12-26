from ursina import *
import random

GRID = 20
CELL = 1.0

def world_pos(gx, gz):
    return Vector3(gx - GRID / 2 + 0.5, 0.5, gz - GRID / 2 + 0.5)

class SnakeGame(Ursina):
    def __init__(self):
        super().__init__()
        self.title = "3D Snake"
        self.window.title = "3D Snake"

        camera.position = Vector3(0, 17, 13)
        camera.look_at(Vector3(0, 0, 0))
        camera.fov = 70

        # Board tiles
        for gx in range(GRID):
            for gz in range(GRID):
                color = rgb((0.12, 0.18, 0.14) if (gx + gz) % 2 == 0 else (0.18, 0.25, 0.2))
                Entity(model="cube", position=Vector3(gx - GRID / 2 + 0.5, 0.05, gz - GRID / 2 + 0.5),
                       scale=(0.9, 0.1, 0.9), color=color)

        # Border walls
        border_color = rgb(0.3, 0.3, 0.3)
        half = GRID / 2
        Entity(model="cube", position=(0, 0.5, -half - 0.5), scale=(GRID + 2, 1, 1), color=border_color)
        Entity(model="cube", position=(0, 0.5, half + 0.5), scale=(GRID + 2, 1, 1), color=border_color)
        Entity(model="cube", position=(-half - 0.5, 0.5, 0), scale=(1, 1, GRID + 2), color=border_color)
        Entity(model="cube", position=(half + 0.5, 0.5, 0), scale=(1, 1, GRID + 2), color=border_color)

        self.score_text = Text(text="Score: 0", parent=camera.ui,
                               position=(-0.85, 0.92, 0), scale=2.2, origin=(-1, 1),
                               color=rgb(1, 1, 1))
        self.info_text = Text(text="Arrows / WASD to move", parent=camera.ui,
                              position=(0.85, 0.92, 0), scale=1.4, origin=(1, 1),
                              color=rgb(0.8, 0.8, 0.8))
        self.game_over_text = Text(text="GAME OVER\nPress R to restart", parent=camera.ui,
                                   position=(0, 0, 0), scale=3.5, origin=(0, 0),
                                   color=rgb(1, 0.3, 0.3))
        self.game_over_text.enabled = False

        self.reset_game()

    def reset_game(self):
        # Remove old snake segments
        for seg in getattr(self, "segments", []):
            seg.destroy()
        self.segments = []

        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.pending_direction = (1, 0)
        self.score = 0
        self.move_interval = 0.35
        self.timer = 0.0
        self.game_over = False
        self.game_over_text.enabled = False
        self.score_text.text = "Score: 0"

        for i, (gx, gz) in enumerate(self.snake):
            seg = Entity(model="cube", position=world_pos(gx, gz),
                         scale=(0.85, 0.85, 0.85),
                         color=rgb(0.2, 0.9, 0.3) if i == 0 else rgb(0.15, 0.7, 0.2))
            self.segments.append(seg)

        self.spawn_food()

    def spawn_food(self):
        if hasattr(self, "food") and self.food:
            self.food.destroy()
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in self.snake]
        if not free:
            self.food = None
            self.game_over = True
            return
        gx, gz = random.choice(free)
        self.food_pos = (gx, gz)
        self.food = Entity(model="cube", position=world_pos(gx, gz),
                           scale=(0.8, 0.8, 0.8), color=rgb(1, 0.2, 0.2))

    def update_segment_positions(self):
        for i, (gx, gz) in enumerate(self.snake):
            if i < len(self.segments):
                self.segments[i].position = world_pos(gx, gz)
                self.segments[i].color = rgb(0.2, 0.9, 0.3) if i == 0 else rgb(0.15, 0.7, 0.2)

    def step(self):
        # Apply pending direction if not reversing
        if self.pending_direction != (-self.direction[0], -self.direction[1]):
            self.direction = self.pending_direction

        head_x, head_z = self.snake[0]
        new_head = (head_x + self.direction[0], head_z + self.direction[1])

        # Wall collision
        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            self.end_game()
            return

        # Self collision
        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if hasattr(self, "food_pos") and new_head == self.food_pos:
            self.score += 1
            self.score_text.text = f"Score: {self.score}"
            self.move_interval = max(0.12, 0.35 - self.score * 0.008)
            seg = Entity(model="cube", position=world_pos(new_head[0], new_head[1]),
                         scale=(0.85, 0.85, 0.85), color=rgb(0.2, 0.9, 0.3))
            self.segments.append(seg)
            self.spawn_food()
        else:
            self.snake.pop()
            if self.segments:
                self.segments.pop()

        self.update_segment_positions()

    def end_game(self):
        self.game_over = True
        self.game_over_text.enabled = True
        if hasattr(self, "food") and self.food:
            self.food.destroy()
            self.food = None

    def update(self):
        if self.game_over:
            return
        self.timer += dt
        if self.timer >= self.move_interval:
            self.timer = 0.0
            self.step()

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.reset_game()
            return

        if key in ('up', 'w'):
            self.pending_direction = (0, -1)
        elif key in ('down', 's'):
            self.pending_direction = (0, 1)
        elif key in ('left', 'a'):
            self.pending_direction = (-1, 0)
        elif key in ('right', 'd'):
            self.pending_direction = (1, 0)
        elif key == 'r':
            self.reset_game()

SnakeGame()
