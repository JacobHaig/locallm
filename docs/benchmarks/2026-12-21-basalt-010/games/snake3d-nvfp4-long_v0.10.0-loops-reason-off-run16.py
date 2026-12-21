from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

Direction = Vec3
UP = Vec3(0, 0, 1)
DOWN = Vec3(0, 0, -1)
LEFT = Vec3(-1, 0, 0)
RIGHT = Vec3(1, 0, 0)

OPPOSITE = {
    (0, 0, 1): (0, 0, -1),
    (0, 0, -1): (0, 0, 1),
    (-1, 0, 0): (1, 0, 0),
    (1, 0, 0): (-1, 0, 0),
}


def grid_to_world(x, z):
    wx = (x - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (z - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.5, wz)


class SnakeGame:
    def __init__(self):
        self.setup_scene()
        self.reset()

    def setup_scene(self):
        camera.position = (0, 22, -18)
        camera.rotation = (50, 0, 0)
        camera.fov = 50

        Entity(
            model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            y=-0.05, color=color.from_hex('#2d5a27'),
            shader=lit_with_shadows_shader
        )

        for i in range(GRID_SIZE + 1):
            offset = (i - GRID_SIZE / 2) * CELL_SIZE
            Entity(
                model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
                position=(0, 0.01, offset), color=color.from_hex('#3a7a33')
            )
            Entity(
                model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
                position=(offset, 0.01, 0), color=color.from_hex('#3a7a33')
            )

        wall_color = color.from_hex('#8B4513')
        wall_h = 0.8
        half = GRID_SIZE * CELL_SIZE / 2

        Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
               position=(0, wall_h / 2, half + 0.15), color=wall_color,
               shader=lit_with_shadows_shader)
        Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.3),
               position=(0, wall_h / 2, -half - 0.15), color=wall_color,
               shader=lit_with_shadows_shader)
        Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
               position=(half + 0.15, wall_h / 2, 0), color=wall_color,
               shader=lit_with_shadows_shader)
        Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
               position=(-half - 0.15, wall_h / 2, 0), color=wall_color,
               shader=lit_with_shadows_shader)

        self.score_text = Text(
            text='Score: 0', position=(-0.85, 0.45),
            scale=1.5, color=color.white, origin=(-0.5, 0.5)
        )
        self.speed_text = Text(
            text='Speed: 1', position=(-0.85, 0.38),
            scale=1.0, color=color.light_gray, origin=(-0.5, 0.5)
        )
        self.game_over_text = Text(
            text='', position=(0, 0.05), scale=2.5,
            color=color.red, origin='center', visible=False
        )
        self.restart_text = Text(
            text='', position=(0, -0.1), scale=1.5,
            color=color.orange, origin='center', visible=False
        )

    def reset(self):
        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                destroy(e)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        self.snake_entities = []
        self.game_over = False
        self.score = 0
        self.speed = BASE_SPEED
        self.move_timer = 0
        self.pending_direction = RIGHT

        cx, cz = GRID_SIZE // 2, GRID_SIZE // 2
        self.snake = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        self.direction = RIGHT

        for i, (x, z) in enumerate(self.snake):
            pos = grid_to_world(x, z)
            if i == 0:
                e = Entity(
                    model='cube', position=pos, scale=(0.9, 0.9, 0.9),
                    color=color.from_hex('#00cc44'),
                    shader=lit_with_shadows_shader
                )
            else:
                shade = max(0.3, 1.0 - i * 0.02)
                c = color.from_hex('#00cc44')
                e = Entity(
                    model='cube', position=pos, scale=(0.85, 0.85, 0.85),
                    color=color.lerp(color.black, c, shade),
                    shader=lit_with_shadows_shader
                )
            self.snake_entities.append(e)

        self.score_text.text = 'Score: 0'
        self.speed_text.text = 'Speed: 1'
        self.game_over_text.visible = False
        self.restart_text.visible = False

        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [
            (x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
            if (x, z) not in occupied
        ]
        if not free:
            self.win()
            return
        self.food_pos = random.choice(free)
        pos = grid_to_world(*self.food_pos)
        self.food_entity = Entity(
            model='cube', position=pos, scale=(0.7, 0.7, 0.7),
            color=color.red, shader=lit_with_shadows_shader
        )
        self.food_entity.rotation_y = 45

    def win(self):
        self.game_over = True
        self.game_over_text.text = 'YOU WIN!'
        self.game_over_text.color = color.gold
        self.game_over_text.visible = True
        self.restart_text.text = 'Press R to restart'
        self.restart_text.visible = True

    def game_over_trigger(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER'
        self.game_over_text.color = color.red
        self.game_over_text.visible = True
        self.restart_text.text = 'Press R to restart'
        self.restart_text.visible = True

    def update(self, time_delta):
        if self.game_over:
            return

        self.move_timer += time_delta
        interval = 1.0 / self.speed

        if self.move_timer >= interval:
            self.move_timer -= interval
            self.step()

        if hasattr(self, 'food_entity'):
            self.food_entity.rotation_y += time_delta * 90
            self.food_entity.y = 0.5 + 0.15 * abs(
                __import__('math').sin(held_time['time'] * 3)
            ) if hasattr(self, '_t') else 0.5
            try:
                self.food_entity.y = 0.5 + 0.15 * abs(
                    __import__('math').sin(time_delta * 0 + app.time * 3)
                )
            except Exception:
                pass

    def step(self):
        self.direction = self.pending_direction

        head_x, head_z = self.snake[0]
        dx, dy, dz = self.direction
        new_x = head_x + int(dx)
        new_z = head_z + int(dz)

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.game_over_trigger()
            return

        new_pos = (new_x, new_z)

        if new_pos in self.snake[1:]:
            self.game_over_trigger()
            return

        self.snake.insert(0, new_pos)

        ate = new_pos == self.food_pos

        if not ate:
            self.snake.pop()

        for i, e in enumerate(self.snake_entities):
            if i < len(self.snake):
                e.position = grid_to_world(*self.snake[i])

        if ate:
            self.score += 10
            self.score_text.text = f'Score: {self.score}'

            self.speed = min(MAX_SPEED, BASE_SPEED + self.score * SPEED_INCREMENT / 10)
            speed_level = int((self.speed - BASE_SPEED) / SPEED_INCREMENT) + 1
            self.speed_text.text = f'Speed: {speed_level}'

            pos = grid_to_world(*new_pos)
            new_seg = Entity(
                model='cube', position=pos, scale=(0.85, 0.85, 0.85),
                color=color.from_hex('#009933'),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(new_seg)

            destroy(self.food_entity)
            self.spawn_food()

    def set_direction(self, new_dir):
        if new_dir == OPPOSITE.get(self.direction):
            return
        self.pending_direction = new_dir


game = SnakeGame()

held_time = {'time': 0}


def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction(UP)
    elif key in ('down arrow', 's'):
        game.set_direction(DOWN)
    elif key in ('left arrow', 'a'):
        game.set_direction(LEFT)
    elif key in ('right arrow', 'd'):
        game.set_direction(RIGHT)
    elif key == 'r':
        game.reset()


def update():
    held_time['time'] += time.dt
    game.update(time.dt)


app.run()
