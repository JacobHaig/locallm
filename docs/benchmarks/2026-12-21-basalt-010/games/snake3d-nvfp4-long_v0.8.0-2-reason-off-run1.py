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
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 120, 50)
    )
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 120, 50)
    )

wall_color = color.rgb(100, 70, 40)
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

for wall_data in [
    ((GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.4), (0, wall_height / 2, half + 0.2)),
    ((GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.4), (0, wall_height / 2, -half - 0.2)),
    ((0.4, wall_height, GRID_SIZE * CELL_SIZE + 0.4), (half + 0.2, wall_height / 2, 0)),
    ((0.4, wall_height, GRID_SIZE * CELL_SIZE + 0.4), (-half - 0.2, wall_height / 2, 0)),
]:
    Entity(
        model='cube',
        scale=wall_data[0],
        position=wall_data[1],
        color=wall_color,
        shader=lit_with_shadows_shader
    )

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white,
    background=True
)

speed_text = Text(
    text='',
    position=(-0.85, 0.38),
    scale=1.5,
    color=color.orange,
    background=True
)

game_over_text = Text(
    text='GAME OVER\nPress R to restart',
    position=(0, 0),
    scale=3,
    color=color.red,
    origin=(0, 0),
    background=True,
    enabled=False
)

start_text = Text(
    text='Arrow Keys / WASD to move',
    position=(0, -0.4),
    scale=1.8,
    color=color.yellow,
    origin=(0, 0),
    background=True
)


class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.restart = False
        self.init_game()

    def init_game(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = [(10, 10), (10, 11), (10, 12)]
        self.direction = (0, -1)
        self.next_direction = (0, -1)
        self.score = 0
        self.speed = BASE_SPEED
        self.game_over = False
        self.move_timer = 0
        self.started = False

        score_text.text = 'Score: 0'
        speed_text.text = ''
        game_over_text.enabled = False
        start_text.enabled = True

        for i, (x, y) in enumerate(self.snake):
            wx, wz = self.grid_to_world(x, y)
            seg_color = color.rgb(0, 200, 0) if i == 0 else color.rgb(0, 160, 0)
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(wx, CELL_SIZE * 0.45, wz),
                color=seg_color,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        self.spawn_food()

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free.append((x, y))
        if not free:
            self.win()
            return
        pos = random.choice(free)
        wx, wz = self.grid_to_world(pos[0], pos[1])
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(wx, CELL_SIZE * 0.5, wz),
            color=color.rgb(220, 30, 30),
            shader=lit_with_shadows_shader
        )
        self.food_pos = pos

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.color = color.gold
        game_over_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return

        if not self.started:
            return

        self.move_timer += dt
        if self.move_timer < self.speed:
            return
        self.move_timer = 0

        self.direction = self.next_direction
        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_x = head_x + dx
        new_y = head_y + dy

        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_y) in self.snake:
            self.end_game()
            return

        self.snake.insert(0, (new_x, new_y))

        if (new_x, new_y) == self.food_pos:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {len(self.snake)}'
            self.spawn_food()
        else:
            self.snake.pop()

        while len(self.snake_entities) < len(self.snake):
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=color.rgb(0, 160, 0),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        while len(self.snake_entities) > len(self.snake):
            destroy(self.snake_entities.pop())

        for i, (gx, gy) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gy)
            e = self.snake_entities[i]
            e.animate_position(
                (wx, CELL_SIZE * 0.45, wz),
                duration=self.speed * 0.8,
                curve=curve.linear
            )
            if i == 0:
                e.color = color.rgb(0, 220, 50)
            else:
                e.color = color.rgb(0, 140 + (i * 3) % 60, 0)

        if self.food_entity:
            self.food_entity.animate_scale(
                (CELL_SIZE * 0.75, CELL_SIZE * 0.75, CELL_SIZE * 0.75),
                duration=0.3,
                curve=curve.in_out_sine
            )
            self.food_entity.animate_scale(
                (CELL_SIZE * 0.6, CELL_SIZE * 0.6, CELL_SIZE * 0.6),
                duration=0.3,
                curve=curve.in_out_sine,
                delay=0.3
            )

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.color = color.red
        game_over_text.enabled = True
        if self.snake_entities:
            self.snake_entities[0].color = color.rgb(200, 0, 0)

    def set_direction(self, d):
        if self.game_over:
            return
        opposite = (-d[0], -d[1])
        if d == opposite:
            return
        self.next_direction = d
        if not self.started:
            self.started = True
            start_text.enabled = False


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
        game.init_game()


def update(dt):
    game.update(dt)


app.run()
