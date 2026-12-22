from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
MOVE_DELAY_START = 0.18
MOVE_DELAY_MIN = 0.06
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    offset = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(offset, 0.01, 0),
        color=color.from_hex('#3a7a33')
    )
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, offset),
        color=color.from_hex('#3a7a33')
    )

wall_color = color.from_hex('#8b4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5,
                  color=color.yellow, origin=(-0.5, 0.5))


class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                destroy(e)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        self.snake_entities = []
        self.score = 0
        self.game_over = False
        self.move_delay = MOVE_DELAY_START
        self.move_timer = 0.0

        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.snake = [(start_x, start_y), (start_x - 1, start_y), (start_x - 2, start_y)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)

        for i, (gx, gy) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gy)
            if i == 0:
                seg = Entity(
                    model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                    position=(wx, CELL_SIZE * 0.35, wz),
                    color=color.from_hex('#00cc44'),
                    shader=lit_with_shadows_shader
                )
            else:
                shade = max(0.3, 1.0 - i * 0.03)
                c = color.from_hex('#00cc44')
                seg = Entity(
                    model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
                    position=(wx, CELL_SIZE * 0.3, wz),
                    color=color.rgb(int(c[0] * shade * 255), int(c[1] * shade * 255), int(c[2] * shade * 255)),
                    shader=lit_with_shadows_shader
                )
            self.snake_entities.append(seg)

        self.spawn_food()
        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        speed_text.text = ''

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        wx, wz = self.grid_to_world(*self.food_pos)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(wx, CELL_SIZE * 0.5, wz),
            color=color.red,
            shader=lit_with_shadows_shader
        )

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True

    def set_direction(self, new_dir):
        opposite = {
            (1, 0): (-1, 0),
            (-1, 0): (1, 0),
            (0, 1): (0, -1),
            (0, -1): (0, 1),
        }
        if opposite.get(new_dir) != self.direction:
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        dx, dy = self.direction
        head_x, head_y = self.snake[0]
        new_head = (head_x + dx, head_y + dy)

        nx, ny = new_head
        if nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE:
            self.end_game()
            return

        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.move_delay = max(MOVE_DELAY_MIN, MOVE_DELAY_START - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {len(self.snake)}'
            self.spawn_food()
        else:
            self.snake.pop()

        while len(self.snake_entities) < len(self.snake):
            i = len(self.snake_entities)
            shade = max(0.3, 1.0 - i * 0.03)
            c = color.from_hex('#00cc44')
            seg = Entity(
                model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
                position=(0, -10, 0),
                color=color.rgb(int(c[0] * shade * 255), int(c[1] * shade * 255), int(c[2] * shade * 255)),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(seg)

        for i, (gx, gy) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gy)
            seg = self.snake_entities[i]
            seg.y = CELL_SIZE * 0.35 if i == 0 else CELL_SIZE * 0.3
            animate_value(seg, 'position', (wx, seg.y, wz), duration=0.05)

    def update(self):
        if self.game_over:
            return
        self.move_timer += time.dt
        if self.move_timer >= self.move_delay:
            self.move_timer = 0.0
            self.step()


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))


def update():
    game.update()
    if hasattr(game, 'food_entity') and game.food_entity and not game.game_over:
        game.food_entity.rotation_y += time.dt * 90
        game.food_entity.y = CELL_SIZE * 0.5 + 0.1 * sin(time.time() * 4)


app.run()
