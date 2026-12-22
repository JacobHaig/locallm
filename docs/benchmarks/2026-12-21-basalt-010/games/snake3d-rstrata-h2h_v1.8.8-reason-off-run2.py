from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.005

window.title = '3D Snake'
window.color = color.rgb(30, 30, 30)
window.fps_counter.enabled = False
window.exit_button.visible = False

camera.position = (10, 22, 22)
camera.rotation = (50, 0, 0)
camera.fov = 50

EntityModel = Entity
wall_mat = color.rgb(80, 80, 80)
floor_mat = color.rgb(40, 80, 40)
snake_head_mat = color.rgb(0, 220, 0)
snake_body_mat = color.rgb(0, 170, 0)
food_mat = color.rgb(220, 50, 50)

floor = Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
               position=(GRID_SIZE / 2 - 0.5, -0.5, GRID_SIZE / 2 - 0.5),
               color=floor_mat, texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE))

grid_lines = Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
                    position=(GRID_SIZE / 2 - 0.5, -0.49, GRID_SIZE / 2 - 0.5),
                    color=color.rgb(50, 100, 50), texture='white_cube',
                    texture_scale=(GRID_SIZE, GRID_SIZE))

walls = []
wall_height = 1.0
for i in range(GRID_SIZE):
    walls.append(Entity(model='cube', scale=(1, wall_height, 1),
                        position=(i, wall_height / 2 - 0.5, -1), color=wall_mat))
    walls.append(Entity(model='cube', scale=(1, wall_height, 1),
                        position=(i, wall_height / 2 - 0.5, GRID_SIZE), color=wall_mat))
    walls.append(Entity(model='cube', scale=(1, wall_height, 1),
                        position=(-1, wall_height / 2 - 0.5, i), color=wall_mat))
    walls.append(Entity(model='cube', scale=(1, wall_height, 1),
                        position=(GRID_SIZE, wall_height / 2 - 0.5, i), color=wall_mat))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow, origin=(-0.5, 0.5))

class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake_entities = []
        self.snake = []
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        self.direction = (0, 1)
        self.next_direction = (0, 1)
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.move_interval = SPEED_START
        self.paused = False

        for seg in [(start_x, start_z), (start_x, start_z - 1), (start_x, start_z - 2)]:
            self.snake.append(seg)
            is_head = (seg == self.snake[0])
            mat = snake_head_mat if is_head else snake_body_mat
            e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                       position=(seg[0], 0, seg[1]), color=mat)
            self.snake_entities.append(e)

        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        game_over_text.text = ''
        speed_text.text = ''

        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free_cells.append((x, z))
        if free_cells:
            self.food_pos = random.choice(free_cells)
            if not hasattr(self, 'food_entity'):
                self.food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                                          color=food_mat)
            self.food_entity.position = (self.food_pos[0], 0.1, self.food_pos[1])
            self.food_entity.enabled = True
        else:
            self.food_pos = None
            if hasattr(self, 'food_entity'):
                self.food_entity.enabled = False

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def update_snake(self):
        if self.game_over:
            return

        self.direction = self.next_direction

        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
            self.end_game()
            return

        if new_head in self.snake[1:]:
            self.end_game()
            return

        ate = (new_head == self.food_pos)

        if not ate:
            tail = self.snake[-1]
            self.snake.pop()
            removed_entity = self.snake_entities.pop()
            destroy(removed_entity)

        self.snake.insert(0, new_head)

        is_head = True
        mat = snake_head_mat if is_head else snake_body_mat
        new_entity = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                            position=(new_head[0], 0, new_head[1]), color=snake_body_mat)
        self.snake_entities.insert(0, new_entity)

        if len(self.snake_entities) > 1:
            self.snake_entities[0].color = snake_head_mat

        if ate:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.move_interval = max(SPEED_MIN, SPEED_START - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {1.0/self.move_interval:.1f}'
            self.spawn_food()

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return
        self.move_timer += dt
        if self.move_timer >= self.move_interval:
            self.move_timer = 0
            self.update_snake()

game = SnakeGame()

def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))
    elif key == 'r':
        for e in game.snake_entities:
            destroy(e)
        game.reset()

def update():
    game.update(time.dt)

app.run()
