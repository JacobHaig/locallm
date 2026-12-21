from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.22
SPEED_MIN = 0.07
SPEED_INCREMENT = 0.004

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
camera.fov = 50

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.4), intensity=0.5)

floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.01, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    double_sided=True
)

grid_lines = []
half = GRID_SIZE * CELL_SIZE / 2
for i in range(GRID_SIZE + 1):
    pos = -half + i * CELL_SIZE
    grid_lines.append(Entity(
        model='cube', position=(pos, 0.005, 0),
        scale=(0.03, 0.01, GRID_SIZE * CELL_SIZE),
        color=color.rgb(50, 120, 50), unlit=True
    ))
    grid_lines.append(Entity(
        model='cube', position=(0, 0.005, pos),
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.03),
        color=color.rgb(50, 120, 50), unlit=True
    ))

wall_color = color.rgb(100, 70, 40)
wall_h = 0.6
wall_t = 0.3
walls = [
    Entity(model='cube', position=(0, wall_h / 2, half + wall_t / 2),
           scale=(GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t),
           color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(0, wall_h / 2, -half - wall_t / 2),
           scale=(GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t),
           color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(half + wall_t / 2, wall_h / 2, 0),
           scale=(wall_t, wall_h, GRID_SIZE * CELL_SIZE),
           color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(-half - wall_t / 2, wall_h / 2, 0),
           scale=(wall_t, wall_h, GRID_SIZE * CELL_SIZE),
           color=wall_color, shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  origin=(-0.5, 0.5), scale=1.8, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0.05), origin='center',
                      scale=2.5, color=color.red, font='Consolas',
                      enabled=False)
restart_text = Text(text='', position=(0, -0.12), origin='center',
                    scale=1.5, color=color.yellow, font='Consolas',
                    enabled=False)


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0
        self.current_speed = SPEED_START

        game_over_text.enabled = False
        restart_text.enabled = False
        score_text.text = 'Score: 0'

        self._create_snake_visuals()
        self._spawn_food()

    def _create_snake_visuals(self):
        for gx, gz in self.snake:
            wx, wz = grid_to_world(gx, gz)
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(wx, CELL_SIZE * 0.45, wz),
                color=color.rgb(0, 200, 0),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

    def _spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                if (x, z) not in occupied]
        if not free:
            self.game_over = True
            return
        fx, fz = random.choice(free)
        wx, wz = grid_to_world(fx, fz)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(wx, CELL_SIZE * 0.35, wz),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        self.food_pos = (fx, fz)

    def _update_visuals(self):
        for i, (e, (gx, gz)) in enumerate(zip(self.snake_entities, self.snake)):
            wx, wz = grid_to_world(gx, gz)
            e.position = (wx, CELL_SIZE * 0.45, wz)
            if i == 0:
                e.color = color.rgb(0, 255, 80)
            else:
                shade = max(0.3, 1.0 - i * 0.02)
                e.color = color.rgb(int(0 * shade), int(200 * shade), int(0 * shade))

    def _add_segment(self):
        last_gx, last_gz = self.snake[-1]
        wx, wz = grid_to_world(last_gx, last_gz)
        e = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=(wx, CELL_SIZE * 0.45, wz),
            color=color.rgb(0, 180, 0),
            shader=lit_with_shadows_shader
        )
        self.snake_entities.append(e)

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        dx, dz = self.direction
        head_x, head_z = self.snake[0]
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self._end_game()
            return

        new_head = (new_x, new_z)
        if new_head in self.snake[1:]:
            self._end_game()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.current_speed = max(SPEED_MIN, SPEED_START - self.score * SPEED_INCREMENT)
            self._add_segment()
            self._spawn_food()
        else:
            self.snake.pop()

        self._update_visuals()

    def _end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.text = 'Press R to restart'
        restart_text.enabled = True
        for e in self.snake_entities:
            e.color = color.rgb(150, 50, 50)


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        if game.direction != (0, 1):
            game.next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, -1):
            game.next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if game.direction != (1, 0):
            game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (-1, 0):
            game.next_direction = (1, 0)


def update(dt):
    if game.game_over:
        return
    game.move_timer += dt
    if game.move_timer >= game.current_speed:
        game.move_timer = 0.0
        game.step()


app.run()
