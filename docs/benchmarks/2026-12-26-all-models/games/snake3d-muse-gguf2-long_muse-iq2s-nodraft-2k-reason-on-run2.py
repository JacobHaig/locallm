from ursina import *
import random


class SnakeGame(Ursina):
    def __init__(self):
        super().__init__()
        self.title = "3D Snake"
        self.grid = 20
        self.cell = 1.0

        # Camera looking down at an angle
        camera.position = Vector3(0, 22, 22)
        camera.look_at(Vector3(0, 0, 0))

        # Board base
        Entity(model='cube', scale=(self.grid, 0.5, self.grid),
               position=(0, -0.25, 0), color=color.dark_gray)

        # Walls
        wall_thickness = 1.0
        half = self.grid / 2.0 + 0.5
        Entity(model='cube', scale=(self.grid + 2, 1, wall_thickness),
               position=(0, 0.5, -half), color=color.red)
        Entity(model='cube', scale=(self.grid + 2, 1, wall_thickness),
               position=(0, 0.5, half), color=color.red)
        Entity(model='cube', scale=(wall_thickness, 1, self.grid),
               position=(-half, 0.5, 0), color=color.red)
        Entity(model='cube', scale=(wall_thickness, 1, self.grid),
               position=(half, 0.5, 0), color=color.red)

        # HUD
        self.score_text = Text("Score: 0", position=(0.5, 0.92), scale=0.7,
                               alignment='center', origin=(0, 0))
        self.game_over_text = Text("GAME OVER\nPress R to restart",
                                   position=(0.5, 0.5), scale=1.2,
                                   alignment='center', origin=(0, 0),
                                   visible=False)

        self.reset_game()

    def world_pos(self, gx, gz):
        return Vector3((gx - (self.grid - 1) / 2.0) * self.cell,
                       0.5,
                       (gz - (self.grid - 1) / 2.0) * self.cell)

    def reset_game(self):
        # Clear old snake entities
        for ent in getattr(self, 'snake_entities', []):
            destroy(ent)
        self.snake_entities = []

        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)  # east / right
        self.next_direction = (1, 0)
        self.score = 0
        self.move_interval = 0.35
        self.timer = 0.0
        self.game_over = False
        self.game_over_text.visible = False
        self.score_text.text = "Score: 0"

        for pos in self.snake:
            ent = Entity(model='cube', scale=1.0, position=self.world_pos(*pos),
                         color=color.green)
            self.snake_entities.append(ent)

        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = [(x, z) for x in range(self.grid) for z in range(self.grid)
                      if (x, z) not in occupied]
        if not free_cells:
            return
        pos = random.choice(free_cells)
        if hasattr(self, 'food') and self.food:
            destroy(self.food)
        self.food = Entity(model='cube', scale=0.9, position=self.world_pos(*pos),
                           color=color.red)
        self.food_pos = pos

    def step(self):
        self.direction = self.next_direction
        hx, hz = self.snake[0]
        dx, dz = self.direction
        new_head = (hx + dx, hz + dz)

        # Wall collision
        if not (0 <= new_head[0] < self.grid and 0 <= new_head[1] < self.grid):
            self.do_game_over()
            return

        eating = (new_head == self.food_pos)

        # Self collision (tail vacates if not eating)
        body_to_check = self.snake if eating else self.snake[:-1]
        if new_head in body_to_check:
            self.do_game_over()
            return

        if eating:
            self.snake.insert(0, new_head)
            self.score += 1
            self.score_text.text = f"Score: {self.score}"
            self.move_interval = max(0.12, self.move_interval - 0.01)
            new_ent = Entity(model='cube', scale=1.0,
                             position=self.world_pos(*new_head),
                             color=color.green)
            self.snake_entities.insert(0, new_ent)
            self.spawn_food()
        else:
            self.snake.insert(0, new_head)
            self.snake.pop()

        for ent, pos in zip(self.snake_entities, self.snake):
            ent.position = self.world_pos(*pos)

    def do_game_over(self):
        self.game_over = True
        self.game_over_text.visible = True

    def update(self):
        if self.game_over:
            if held_keys['r']:
                self.reset_game()
            return

        # Steering: arrows and WASD
        # Up/W: north (-z), Down/S: south (+z), Left/A: west (-x), Right/D: east (+x)
        if held_keys['up'] or held_keys['w']:
            if self.direction != (0, 1):
                self.next_direction = (0, -1)
        elif held_keys['down'] or held_keys['s']:
            if self.direction != (0, -1):
                self.next_direction = (0, 1)
        elif held_keys['left'] or held_keys['a']:
            if self.direction != (1, 0):
                self.next_direction = (-1, 0)
        elif held_keys['right'] or held_keys['d']:
            if self.direction != (-1, 0):
                self.next_direction = (1, 0)

        self.timer += dt
        if self.timer >= self.move_interval:
            self.timer = 0.0
            self.step()


SnakeGame()
