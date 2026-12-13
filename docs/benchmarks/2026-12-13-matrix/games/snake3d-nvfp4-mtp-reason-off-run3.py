from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
MIN_SPEED = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=10, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.3))

Entity.model = Mesh()
Entity.shader = lit_with_shadows_shader

floor = Entity(
    model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.5, 0), color=color.hex('2d5a27'),
    texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(model='plane', scale=(0.03, 1, GRID_SIZE * CELL_SIZE),
           position=(pos, -0.49, 0), color=color.hex('3a7a33'))
    Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.03),
           position=(0, -0.49, pos), color=color.hex('3a7a33'))

wall_thickness = 0.3
wall_height = 1.0
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2 - 0.5, half + wall_thickness / 2), color=color.hex('8B4513')),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2 - 0.5, -half - wall_thickness / 2), color=color.hex('8B4513')),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2 - 0.5, 0), color=color.hex('8B4513')),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2 - 0.5, 0), color=color.hex('8B4513')),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.5), scale=3, color=color.red, origin='center')
restart_text = Text(text='', position=(0, 0.4), scale=2, color=color.white, origin='center')

class SnakeGame:
    def __init__(self):
        self.init()

    def init(self):
        self.snake_entities = []
        self.food_entity = None
        self.restart()

    def restart(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        game_over_text.text = ''
        restart_text.text = ''

        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.speed = BASE_SPEED
        self.move_timer = 0
        self.game_over = False
        self.level = 1

        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1'

        head = self.create_snake_segment(self.snake[0], is_head=True)
        self.snake_entities.append(head)

        self.spawn_food()

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (wx, 0, wz)

    def create_snake_segment(self, grid_pos, is_head=False):
        world_pos = self.grid_to_world(*grid_pos)
        if is_head:
            e = Entity(
                model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(world_pos[0], world_pos[1] + CELL_SIZE * 0.45, world_pos[2]),
                color=color.hex('00cc00'),
                collider='box'
            )
        else:
            e = Entity(
                model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                position=(world_pos[0], world_pos[1] + CELL_SIZE * 0.4, world_pos[2]),
                color=color.hex('009900')
            )
        return e

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                      if (x, y) not in occupied]
        if not free_cells:
            self.end_game()
            return
        pos = random.choice(free_cells)
        world_pos = self.grid_to_world(*pos)
        self.food_pos = pos
        self.food_entity = Entity(
            model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(world_pos[0], world_pos[1] + CELL_SIZE * 0.35, world_pos[2]),
            color=color.red
        )
        self.food_entity.rotation_y = 45

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        for e in self.snake_entities:
            e.color = color.hex('660000')
        if self.food_entity:
            self.food_entity.color = color.hex('660000')

    def update(self, dt):
        if self.game_over:
            return

        if self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y += 0.002 * math.sin(time.real_time * 3)

        self.move_timer += dt
        if self.move_timer < self.speed:
            return
        self.move_timer = 0

        self.direction = self.next_direction
        dx, dy = self.direction
        head_x, head_y = self.snake[-1]
        new_x = head_x + dx
        new_y = head_y + dy

        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_y) in self.snake:
            self.end_game()
            return

        self.snake.append((new_x, new_y))

        ate = (new_x == self.food_pos[0] and new_y == self.food_pos[1])

        if ate:
            self.score += 10
            score_text.text = f'Score: {self.score}'
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            self.level = int((BASE_SPEED - self.speed) / SPEED_INCREMENT) + 1
            speed_text.text = f'Speed: {self.level}'
            destroy(self.food_entity)
            self.food_entity = None
            self.spawn_food()
            new_seg = self.create_snake_segment(self.snake[-1])
            self.snake_entities.append(new_seg)
        else:
            old_seg = self.snake_entities.pop(0)
            destroy(old_seg)

        new_seg = self.create_snake_segment(self.snake[-1], is_head=False)
        self.snake_entities.append(new_seg)

        if len(self.snake_entities) > 0:
            old_head = self.snake_entities[-2] if len(self.snake_entities) >= 2 else None
            if old_head:
                old_head.color = color.hex('009900')

game = SnakeGame()

def input(key):
    if game.game_over:
        if key == 'r':
            game.init()
        return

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

def update():
    game.update(time.dt)

app.run()
