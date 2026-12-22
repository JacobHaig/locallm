from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID = 20
CELL = 1.0
HALF = GRID * CELL / 2.0

Direction = {
    'up': Vec3(0, 0, 1),
    'down': Vec3(0, 0, -1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0),
}

OPPOSITE = {
    'up': 'down',
    'down': 'up',
    'left': 'right',
    'right': 'left',
}

KEY_MAP = {
    'up': ['w', 'up arrow'],
    'down': ['s', 'down arrow'],
    'left': ['a', 'left arrow'],
    'right': ['d', 'right arrow'],
}


def grid_to_world(gx, gz):
    return Vec3(gx * CELL - HALF + CELL / 2, 0.5, gz * CELL - HALF + CELL / 2)


def in_bounds(gx, gz):
    return 0 <= gx < GRID and 0 <= gz < GRID


class SnakeGame:
    def __init__(self):
        self.snake = []
        self.snake_entities = []
        self.direction = 'right'
        self.pending_direction = 'right'
        self.score = 0
        self.game_over = False
        self.base_speed = 0.22
        self.move_timer = 0.0
        self.food = None
        self.food_entity = None
        self.food_pos = None
        self.build_board()
        self.build_ui()
        self.reset()

    def build_board(self):
        floor = Entity(
            model='cube',
            scale=(GRID * CELL, 0.1, GRID * CELL),
            y=0,
            color=color.from_hex('#2a2a3a'),
            texture='white_cube',
            texture_scale=(GRID, GRID),
        )

        wall_color = color.from_hex('#555577')
        wall_h = 1.0
        wall_t = 0.3
        for pos, scale in [
            ((0, wall_h / 2, HALF + wall_t / 2), (GRID * CELL + wall_t * 2, wall_h, wall_t)),
            ((0, wall_h / 2, -HALF - wall_t / 2), (GRID * CELL + wall_t * 2, wall_h, wall_t)),
            ((HALF + wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID * CELL)),
            ((-HALF - wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID * CELL)),
        ]:
            Entity(model='cube', position=pos, scale=scale, color=wall_color)

        for i in range(GRID + 1):
            x = i * CELL - HALF
            Entity(
                model='cube',
                position=(x, 0.06, 0),
                scale=(0.02, 0.02, GRID * CELL),
                color=color.from_hex('#3a3a4a'),
            )
            Entity(
                model='cube',
                position=(0, 0.06, x),
                scale=(GRID * CELL, 0.02, 0.02),
                color=color.from_hex('#3a3a4a'),
            )

    def build_ui(self):
        self.score_text = Text(
            text='Score: 0',
            position=(-0.85, 0.45),
            scale=1.5,
            color=color.white,
        )
        self.speed_text = Text(
            text='',
            position=(-0.85, 0.38),
            scale=1.0,
            color=color.gray,
        )
        self.game_over_text = Text(
            text='',
            position=(0, 0.05),
            scale=2.5,
            color=color.red,
            origin=(0, 0),
            enabled=False,
        )
        self.restart_text = Text(
            text='Press R to restart',
            position=(0, -0.1),
            scale=1.5,
            color=color.orange,
            origin=(0, 0),
            enabled=False,
        )

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = []
        start_x = GRID // 2
        start_z = GRID // 2
        for i in range(3):
            self.snake.append((start_x - i, start_z))

        for i, (gx, gz) in enumerate(self.snake):
            e = Entity(
                model='cube',
                position=grid_to_world(gx, gz),
                scale=(0.9, 0.9, 0.9),
                color=color.from_hex('#00cc44') if i == 0 else color.from_hex('#009933'),
            )
            self.snake_entities.append(e)

        self.direction = 'right'
        self.pending_direction = 'right'
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0
        self.food_pos = None

        self.score_text.text = 'Score: 0'
        self.speed_text.text = ''
        self.game_over_text.enabled = False
        self.restart_text.enabled = False

        self.spawn_food()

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
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            position=grid_to_world(*self.food_pos),
            scale=(0.8, 0.8, 0.8),
            color=color.red,
        )

    def win(self):
        self.game_over = True
        self.game_over_text.text = 'YOU WIN!'
        self.game_over_text.color = color.gold
        self.game_over_text.enabled = True
        self.restart_text.enabled = True

    def get_speed(self):
        speed = self.base_speed - self.score * 0.008
        return max(speed, 0.06)

    def set_direction(self, new_dir):
        if OPPOSITE[new_dir] != self.direction:
            self.pending_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.pending_direction
        head_x, head_z = self.snake[0]
        d = Direction[self.direction]
        new_x = head_x + int(d.x)
        new_z = head_z + int(d.z)

        if not in_bounds(new_x, new_z):
            self.die()
            return

        new_head = (new_x, new_z)
        if new_head in self.snake:
            self.die()
            return

        self.snake.insert(0, new_head)

        ate = (new_head == self.food_pos)
        if not ate:
            self.snake.pop()

        for i, (gx, gz) in enumerate(self.snake):
            self.snake_entities[i].position = grid_to_world(gx, gz)

        if ate:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.speed_text.text = f'Speed: {self.get_speed():.2f}s'
            new_seg = Entity(
                model='cube',
                position=grid_to_world(*self.snake[-1]),
                scale=(0.9, 0.9, 0.9),
                color=color.from_hex('#009933'),
            )
            self.snake_entities.append(new_seg)
            self.spawn_food()

    def die(self):
        self.game_over = True
        self.snake_entities[0].color = color.red
        self.game_over_text.text = 'GAME OVER'
        self.game_over_text.color = color.red
        self.game_over_text.enabled = True
        self.restart_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return
        self.move_timer += dt
        speed = self.get_speed()
        if self.move_timer >= speed:
            self.move_timer -= speed
            self.step()
        if self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = 0.5 + 0.15 * abs(sin(time.real_time * 3))


def input(key):
    for dir_name, keys in KEY_MAP.items():
        if key in keys:
            game.set_direction(dir_name)
    if key == 'r':
        game.reset()


game = SnakeGame()

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)

DirectionalLight(y=10, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)

app.run()
