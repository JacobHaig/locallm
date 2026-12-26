import random
import time
from ursina import *

class Game(Ursina):
    def __init__(self):
        super().__init__(title="3D Snake")
        self.grid_size = 20
        self.snake = []
        self.snake_entities = []
        self.food = None
        self.food_pos = None
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.move_interval = 0.25
        self.next_move_time = 0.0
        self.game_over = False

        self.score_text = Text(text="Score: 0", position=(0.5, 0.95), origin=(0.5, 0.5), scale=1.2, color=color.white)
        self.game_over_text = Text(text="Game Over! Press R to restart", position=(0.5, 0.5), origin=(0.5, 0.5), scale=2, color=color.red, visible=False)

        camera.position = (0, 22, -18)
        camera.look_at(0, 0, 0)
        camera.fov = 65

        self.build_board()
        self.reset()

    def build_board(self):
        for gx in range(self.grid_size):
            for gz in range(self.grid_size):
                tile_color = color(0.25, 0.25, 0.28) if (gx + gz) % 2 == 0 else color(0.38, 0.38, 0.42)
                Entity(model='cube', scale=(1, 0.2, 1), position=(gx - 9.5, -0.1, gz - 9.5), color=tile_color)

        wall_color = color(0.9, 0.2, 0.2)
        Entity(model='cube', scale=(21, 1, 1), position=(0, 0.5, -10.5), color=wall_color)
        Entity(model='cube', scale=(21, 1, 1), position=(0, 0.5, 10.5), color=wall_color)
        Entity(model='cube', scale=(1, 1, 21), position=(-10.5, 0.5, 0), color=wall_color)
        Entity(model='cube', scale=(1, 1, 21), position=(10.5, 0.5, 0), color=wall_color)

    def world_pos(self, gx, gz):
        return (gx - 9.5, 0.5, gz - 9.5)

    def reset(self):
        for entity in self.snake_entities:
            entity.destroy()
        self.snake_entities = []
        if self.food:
            self.food.destroy()
        self.food = None
        self.food_pos = None

        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.move_interval = 0.25
        self.game_over = False
        self.next_move_time = time.time() + self.move_interval
        self.score_text.content = "Score: 0"
        self.game_over_text.visible = False

        for i, pos in enumerate(self.snake):
            segment_color = color(1.0, 0.9, 0.2) if i == 0 else color(0.2, 0.8, 0.3)
            entity = Entity(model='cube', scale=(1, 1, 1), position=self.world_pos(pos[0], pos[1]), color=segment_color)
            self.snake_entities.append(entity)

        self.spawn_food()

    def spawn_food(self):
        if self.food:
            self.food.destroy()
        self.food = None
        free_cells = [(x, z) for x in range(self.grid_size) for z in range(self.grid_size) if (x, z) not in self.snake]
        if not free_cells:
            self.game_over = True
            self.game_over_text.visible = True
            return
        self.food_pos = random.choice(free_cells)
        self.food = Entity(model='cube', scale=(0.8, 0.8, 0.8), position=(self.food_pos[0] - 9.5, 0.4, self.food_pos[1] - 9.5), color=color(1.0, 0.2, 0.2))

    def try_set_direction(self, desired):
        if desired == (-self.direction[0], -self.direction[1]) or desired == (-self.next_direction[0], -self.next_direction[1]):
            return
        self.next_direction = desired

    def move_step(self):
        self.direction = self.next_direction
        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        if not (0 <= new_head[0] < self.grid_size and 0 <= new_head[1] < self.grid_size) or new_head in self.snake[:-1]:
            self.game_over = True
            self.game_over_text.visible = True
            return

        eating = new_head == self.food_pos

        new_entity = Entity(model='cube', scale=(1, 1, 1), position=self.world_pos(new_head[0], new_head[1]), color=color(1.0, 0.9, 0.2))
        self.snake.insert(0, new_head)
        self.snake_entities.insert(0, new_entity)

        if eating:
            self.score += 1
            self.score_text.content = f"Score: {self.score}"
            self.move_interval = max(0.08, 0.25 - self.score * 0.006)
            self.spawn_food()
        else:
            tail_entity = self.snake_entities.pop()
            tail_entity.destroy()
            self.snake.pop()

    def update(self):
        if self.game_over:
            if held_keys['r']:
                self.reset()
            return

        if held_keys['up'] or held_keys['w']:
            self.try_set_direction((0, -1))
        elif held_keys['down'] or held_keys['s']:
            self.try_set_direction((0, 1))
        elif held_keys['left'] or held_keys['a']:
            self.try_set_direction((-1, 0))
        elif held_keys['right'] or held_keys['d']:
            self.try_set_direction((1, 0))

        if time.time() >= self.next_move_time:
            self.move_step()
            if not self.game_over:
                self.next_move_time = time.time() + self.move_interval

Game().run()
