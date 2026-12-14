from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID = 20
CELL = 1.0
HALF = GRID * CELL / 2.0

Direction = Vec3
DIRS = {
    'up': Vec3(0, 0, 1),
    'down': Vec3(0, 0, -1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0),
}
OPPOSITE = {DIRS['up']: DIRS['down'], DIRS['down']: DIRS['up'],
            DIRS['left']: DIRS['right'], DIRS['right']: DIRS['left']}

# --- Scene ---
camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True)
AmbientLight(intensity=0.4)

# --- Board ---
board = Entity(model='plane', scale=(GRID * CELL, 1, GRID * CELL),
               position=(0, -0.01, 0), color=color.hex('#2d5a27'),
               texture_scale=(GRID, GRID))

# Checkerboard tiles
for x in range(GRID):
    for z in range(GRID):
        if (x + z) % 2 == 0:
            wx = -HALF + x * CELL + CELL / 2
            wz = -HALF + z * CELL + CELL / 2
            Entity(model='plane', scale=(CELL, 1, CELL), position=(wx, 0, wz),
                   color=color.hex('#3a6b33'))

# Walls
wall_h = 0.6
wall_t = 0.3
wall_color = color.hex('#8B4513')
Entity(model='cube', scale=(GRID * CELL + wall_t * 2, wall_h, wall_t),
       position=(0, wall_h / 2, HALF + wall_t / 2), color=wall_color)
Entity(model='cube', scale=(GRID * CELL + wall_t * 2, wall_h, wall_t),
       position=(0, wall_h / 2, -HALF - wall_t / 2), color=wall_color)
Entity(model='cube', scale=(wall_t, wall_h, GRID * CELL),
       position=(HALF + wall_t / 2, wall_h / 2, 0), color=wall_color)
Entity(model='cube', scale=(wall_t, wall_h, GRID * CELL),
       position=(-HALF - wall_t / 2, wall_h / 2, 0), color=wall_color)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5,
                  color=color.yellow, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=4,
                      color=color.red, origin=(0.5, 0.5))
restart_text = Text(text='', position=(0, -0.1), scale=2,
                    color=color.white, origin=(0.5, 0.5))

# --- Game State ---
class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = []
        start_x = GRID // 2
        start_z = GRID // 2
        self.direction = DIRS['up']
        self.next_direction = DIRS['up']
        self.grow_pending = 0
        self.score = 0
        self.game_over = False
        self.base_interval = 0.2
        self.interval = self.base_interval
        self.timer = 0
        self.speed_level = 1

        # Clear old snake segments
        for e in snake_entities:
            destroy(e)
        snake_entities.clear()

        # Clear old food
        if food_entity and food_entity.exists():
            destroy(food_entity)

        # Initial snake body (3 segments)
        for i in range(3):
            self.snake.append((start_x, start_z - i))

        self.create_snake_visuals()
        self.spawn_food()
        self.update_ui()
        game_over_text.text = ''
        restart_text.text = ''

    def create_snake_visuals(self):
        for i, (gx, gz) in enumerate(self.snake):
            wx = -HALF + gx * CELL + CELL / 2
            wz = -HALF + gz * CELL + CELL / 2
            if i == 0:
                col = color.hex('#00cc00')
            else:
                col = color.hex('#009900')
            e = Entity(model='cube', scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
                       position=(wx, CELL * 0.45, wz), color=col)
            snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID):
            for z in range(GRID):
                if (x, z) not in occupied:
                    free.append((x, z))
        if not free:
            self.win()
            return
        self.food_pos = random.choice(free)
        wx = -HALF + self.food_pos[0] * CELL + CELL / 2
        wz = -HALF + self.food_pos[1] * CELL + CELL / 2
        if food_entity and food_entity.exists():
            destroy(food_entity)
        food_entity = Entity(model='cube', scale=(CELL * 0.7, CELL * 0.7, CELL * 0.7),
                             position=(wx, CELL * 0.35, wz), color=color.red)

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        restart_text.text = 'Press R to restart'

    def update_ui(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.speed_level}'

    def set_direction(self, new_dir):
        if OPPOSITE.get(new_dir) != self.direction:
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, _, dz = self.direction
        new_x = head_x + int(dx)
        new_z = head_z + int(dz)

        # Wall collision
        if new_x < 0 or new_x >= GRID or new_z < 0 or new_z >= GRID:
            self.die()
            return

        new_head = (new_x, new_z)

        # Self collision (check against body that will exist after move)
        body_to_check = self.snake if self.grow_pending > 0 else self.snake[:-1]
        if new_head in body_to_check:
            self.die()
            return

        # Move snake
        self.snake.insert(0, new_head)
        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            self.snake.pop()

        # Food check
        if new_head == self.food_pos:
            self.score += 1
            self.grow_pending += 1
            # Increase speed every 5 points
            if self.score % 5 == 0:
                self.speed_level += 1
                self.interval = max(0.05, self.base_interval - self.speed_level * 0.015)
            self.spawn_food()
            self.update_ui()

        self.update_visuals()

    def update_visuals(self):
        # Remove excess entities
        while len(snake_entities) < len(self.snake):
            gx, gz = self.snake[len(snake_entities)]
            wx = -HALF + gx * CELL + CELL / 2
            wz = -HALF + gz * CELL + CELL / 2
            e = Entity(model='cube', scale=(CELL * 0.9, CELL * 0.9, CELL * 0.9),
                       position=(wx, CELL * 0.45, wz), color=color.hex('#009900'))
            snake_entities.append(e)

        # Update positions
        for i, (gx, gz) in enumerate(self.snake):
            wx = -HALF + gx * CELL + CELL / 2
            wz = -HALF + gz * CELL + CELL / 2
            if i < len(snake_entities):
                snake_entities[i].position = (wx, CELL * 0.45, wz)
                if i == 0:
                    snake_entities[i].color = color.hex('#00cc00')
                else:
                    snake_entities[i].color = color.hex('#009900')

    def die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'

snake_entities = []
food_entity = None
game = Game()


def update():
    if game.game_over:
        return
    game.timer += time.dt
    if game.timer >= game.interval:
        game.timer = 0
        game.step()


def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        game.set_direction(DIRS['up'])
    elif key in ('down arrow', 's'):
        game.set_direction(DIRS['down'])
    elif key in ('left arrow', 'a'):
        game.set_direction(DIRS['left'])
    elif key in ('right arrow', 'd'):
        game.set_direction(DIRS['right'])


app.run()
