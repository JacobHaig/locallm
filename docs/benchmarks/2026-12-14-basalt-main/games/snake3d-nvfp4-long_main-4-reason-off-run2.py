from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.22
SPEED_INCREMENT = 0.004
MIN_SPEED = 0.07

camera.position = (0, 28, -18)
camera.rotation = (60, 0, 0)
camera.fov = 50

Entity.default_shader = lit_with_shadows_shader

Direction = Vec3
DIR_MAP = {
    'up': Vec3(0, 0, 1),
    'down': Vec3(0, 0, -1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0),
}
OPPOSITE = {
    'up': 'down', 'down': 'up',
    'left': 'right', 'right': 'left',
}

grid_center = (GRID_SIZE - 1) / 2.0


def grid_to_world(gx, gz):
    return Vec3(gx - grid_center, 0.5, gz - grid_center)


def build_board():
    board = Entity(
        model='cube',
        position=(0, -0.01, 0),
        scale=(GRID_SIZE * CELL_SIZE, 0.02, GRID_SIZE * CELL_SIZE),
        color=color.from_hex('#2d5a27'),
        texture='white_cube',
        texture_scale=(GRID_SIZE, GRID_SIZE),
    )
    for i in range(GRID_SIZE + 1):
        pos = i * CELL_SIZE - grid_center * CELL_SIZE - CELL_SIZE / 2
        Entity(
            model='cube', position=(pos, 0.01, 0),
            scale=(0.04, 0.02, GRID_SIZE * CELL_SIZE),
            color=color.from_hex('#3a7a33'),
        )
        Entity(
            model='cube', position=(0, 0.01, pos),
            scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.04),
            color=color.from_hex('#3a7a33'),
        )
    wall_color = color.from_hex('#8B4513')
    wall_h = 0.8
    wall_t = 0.3
    half = GRID_SIZE * CELL_SIZE / 2
    Entity(model='cube', position=(0, wall_h / 2, half + wall_t / 2),
           scale=(GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t), color=wall_color)
    Entity(model='cube', position=(0, wall_h / 2, -half - wall_t / 2),
           scale=(GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t), color=wall_color)
    Entity(model='cube', position=(half + wall_t / 2, wall_h / 2, 0),
           scale=(wall_t, wall_h, GRID_SIZE * CELL_SIZE), color=wall_color)
    Entity(model='cube', position=(-half - wall_t / 2, wall_h / 2, 0),
           scale=(wall_t, wall_h, GRID_SIZE * CELL_SIZE), color=wall_color)


build_board()

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=1.8, color=color.white,
                  font='VeraMono.ttf')
speed_text = Text(text='', position=(-0.85, 0.38),
                  origin=(-0.5, 0.5), scale=1.2, color=color.light_gray,
                  font='VeraMono.ttf')
game_over_text = Text(text='', position=(0, 0.05), origin='center',
                      scale=3, color=color.red, font='VeraMono.ttf')
restart_text = Text(text='', position=(0, -0.12), origin='center',
                    scale=1.5, color=color.orange, font='VeraMono.ttf')
title_text = Text(text='3D SNAKE', position=(0, 0.45), origin='center',
                  scale=2.2, color=color.gold, font='VeraMono.ttf')

Direction = Vec3


class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.init()

    def init(self):
        self.clear()
        mid = GRID_SIZE // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = 'right'
        self.next_direction = 'right'
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.current_speed = BASE_SPEED
        self.grow_pending = 0

        game_over_text.text = ''
        restart_text.text = ''
        title_text.enabled = True

        self.build_snake_visuals()
        self.spawn_food()
        self.update_score_display()

    def clear(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

    def build_snake_visuals(self):
        for i, (gx, gz) in enumerate(self.snake):
            if i == 0:
                col = color.from_hex('#00cc44')
                scale = (0.9, 0.9, 0.9)
            else:
                t = i / max(len(self.snake) - 1, 1)
                g = int(180 - 80 * t)
                col = color(0, g, 60)
                scale = (0.85, 0.85, 0.85)
            e = Entity(
                model='cube',
                position=grid_to_world(gx, gz),
                scale=scale,
                color=col,
            )
            if i == 0:
                eye_l = Entity(parent=e, model='sphere', position=(-0.25, 0.25, 0.35),
                               scale=(0.18, 0.18, 0.18), color=color.white)
                eye_r = Entity(parent=e, model='sphere', position=(0.25, 0.25, 0.35),
                               scale=(0.18, 0.18, 0.18), color=color.white)
                pupil_l = Entity(parent=eye_l, model='sphere', position=(0, 0, 0.06),
                                 scale=(0.5, 0.5, 0.5), color=color.black)
                pupil_r = Entity(parent=eye_r, model='sphere', position=(0, 0, 0.06),
                                 scale=(0.5, 0.5, 0.5), color=color.black)
            self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                if (x, z) not in occupied]
        if not free:
            self.end_game()
            return
        fx, fz = random.choice(free)
        self.food_entity = Entity(
            model='cube',
            position=grid_to_world(fx, fz) + Vec3(0, 0.15, 0),
            scale=(0.7, 0.7, 0.7),
            color=color.red,
            rotation=(0, 45, 0),
        )
        self.food_pos = (fx, fz)

    def update_score_display(self):
        score_text.text = f'Score: {self.score}'
        speed_pct = int((BASE_SPEED - self.current_speed) / BASE_SPEED * 100)
        speed_text.text = f'Speed: {max(speed_pct, 0)}%'

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        title_text.enabled = False
        for e in self.snake_entities:
            e.color = color.from_hex('#666666')

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.init()
            return

        k = key.lower()
        if k in ('up', 'w'):
            new_dir = 'up'
        elif k in ('down', 's'):
            new_dir = 'down'
        elif k in ('left', 'a'):
            new_dir = 'left'
        elif k in ('right', 'd'):
            new_dir = 'right'
        else:
            return

        if OPPOSITE.get(new_dir) != self.direction:
            self.next_direction = new_dir

    def update(self):
        if self.game_over:
            return

        if self.food_entity:
            self.food_entity.rotation_y += time.dt * 90
            self.food_entity.y = 0.65 + math.sin(time.time() * 3) * 0.15

        self.move_timer += time.dt
        if self.move_timer < self.current_speed:
            return
        self.move_timer = 0

        self.direction = self.next_direction
        dir_vec = DIR_MAP[self.direction]
        head_x, head_z = self.snake[0]
        new_x = head_x + int(dir_vec.x)
        new_z = head_z + int(dir_vec.z)

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        new_head = (new_x, new_z)
        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        ate = (new_head == self.food_pos)
        if ate:
            self.score += 1
            self.current_speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            self.update_score_display()
            self.spawn_food()
        else:
            self.snake.pop()

        self.rebuild_visuals()

    def rebuild_visuals(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        for i, (gx, gz) in enumerate(self.snake):
            if i == 0:
                col = color.from_hex('#00cc44')
                sc = (0.9, 0.9, 0.9)
            else:
                t = i / max(len(self.snake) - 1, 1)
                g = int(180 - 80 * t)
                col = color(0, g, 60)
                sc = (0.85, 0.85, 0.85)
            e = Entity(
                model='cube',
                position=grid_to_world(gx, gz),
                scale=sc,
                color=col,
            )
            if i == 0:
                Entity(parent=e, model='sphere', position=(-0.25, 0.25, 0.35),
                       scale=(0.18, 0.18, 0.18), color=color.white)
                Entity(parent=e, model='sphere', position=(0.25, 0.25, 0.35),
                       scale=(0.18, 0.18, 0.18), color=color.white)
            self.snake_entities.append(e)


game = SnakeGame()
app.run()
