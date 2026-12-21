from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.2
MIN_SPEED = 0.07
SPEED_INCREMENT = 0.005

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)

floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.5, 0), color=color.from_hex('#2d5a27'), texture='white_cube',
               texture_scale=(GRID_SIZE, GRID_SIZE))

grid_lines = Entity(parent=scene)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='plane', scale=(0.02, 1, GRID_SIZE * CELL_SIZE),
           position=(pos, -0.49, 0), color=color.from_hex('#3a7a33'), parent=grid_lines)
    Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.02),
           position=(0, -0.49, pos), color=color.from_hex('#3a7a33'), parent=grid_lines)

wall_mat = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.4),
       position=(0, wall_height / 2 - 0.5, half + 0.2), color=wall_mat)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.4),
       position=(0, wall_height / 2 - 0.5, -half - 0.2), color=wall_mat)
Entity(model='cube', scale=(0.4, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.2, wall_height / 2 - 0.5, 0), color=wall_mat)
Entity(model='cube', scale=(0.4, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.2, wall_height / 2 - 0.5, 0), color=wall_mat)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0.5, 0.5), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.15), scale=2,
                    color=color.yellow, origin=(0.5, 0.5), enabled=False)


class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = (0, 1)
        self.next_direction = (0, 1)
        self.score = 0
        self.speed = BASE_SPEED
        self.game_over = False
        self.timer = 0
        self.move_interval = self.speed

        start_x, start_z = self.grid_to_world(GRID_SIZE // 2, GRID_SIZE // 2)
        head = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                      position=(start_x, 0, start_z), color=color.from_hex('#00cc00'))
        self.snake_entities.append(head)

        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        restart_text.enabled = False

        self.spawn_food()

    def grid_to_world(self, gx, gz):
        x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return x, z

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                      if (x, z) not in occupied]
        if not free_cells:
            self.end_game()
            return
        fx, fz = random.choice(free_cells)
        wx, wz = self.grid_to_world(fx, fz)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                  position=(wx, 0.1, wz), color=color.red)
        self.food_pos = (fx, fz)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.enabled = True
        for e in self.snake_entities:
            e.color = color.from_hex('#666666')

    def update(self, dt):
        if self.game_over:
            return

        self.timer += dt
        if self.timer >= self.move_interval:
            self.timer = 0
            self.step()

    def step(self):
        self.direction = self.next_direction

        head_x, head_z = self.snake[-1]
        dx, dz = self.direction
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_z) in self.snake:
            self.end_game()
            return

        self.snake.append((new_x, new_z))

        wx, wz = self.grid_to_world(new_x, new_z)
        new_head = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                          position=(wx, 0, wz), color=color.from_hex('#00ff00'))
        self.snake_entities.append(new_head)

        if (new_x, new_z) == self.food_pos:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            self.move_interval = self.speed
            self.spawn_food()
        else:
            old = self.snake.pop(0)
            if self.snake_entities:
                old_entity = self.snake_entities.pop(0)
                destroy(old_entity)

        for i, ent in enumerate(self.snake_entities):
            if i == len(self.snake_entities) - 1:
                ent.color = color.from_hex('#00ff00')
            else:
                shade = 0.3 + 0.5 * (i / max(len(self.snake_entities) - 1, 1))
                ent.color = color.Color(shade * 0.2, shade, shade * 0.2)


game = SnakeGame()


def input(key):
    if key in ('up arrow', 'w'):
        if game.direction != (0, -1):
            game.next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, 1):
            game.next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if game.direction != (1, 0):
            game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (-1, 0):
            game.next_direction = (1, 0)
    elif key == 'r':
        game.reset()


def update(dt):
    game.update(dt)


app.run()
