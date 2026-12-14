from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(34, 85, 34)
BODY_COLOR = color.rgb(0, 180, 0)
HEAD_COLOR = color.rgb(50, 255, 50)

base_speed = 0.18
speed_increment = 0.002
min_speed = 0.06

class SnakeGame:
    def __init__(self):
        self.setup_scene()
        self.reset()

    def setup_scene(self):
        Camera.position = (0, 22, -18)
        Camera.rotation = (50, 0, 0)
        EditorCamera.active = False

        floor = Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            y=-0.05,
            color=FLOOR_COLOR,
            shader=lit_with_shadows_shader
        )

        for x in range(-GRID_SIZE // 2 + 1, GRID_SIZE // 2, 2):
            Entity(
                model='cube',
                position=(x * CELL_SIZE, 0.01, 0),
                scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
                color=color.rgb(50, 100, 50)
            )
            Entity(
                model='cube',
                position=(0, 0.01, x * CELL_SIZE),
                scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
                color=color.rgb(50, 100, 50)
            )

        half = GRID_SIZE * CELL_SIZE / 2
        wall_h = 0.5
        wall_t = 0.3

        walls = [
            ((0, wall_h / 2, half + wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
            ((0, wall_h / 2, -half - wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
            ((half + wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE)),
            ((-half - wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE)),
        ]

        for pos, sc in walls:
            Entity(
                model='cube',
                position=pos,
                scale=sc,
                color=WALL_COLOR,
                shader=lit_with_shadows_shader
            )

        self.snake_entities = []
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
            color=FOOD_COLOR,
            shader=lit_with_shadows_shader
        )

        self.score_text = Text(
            text='Score: 0',
            position=(-0.85, 0.45),
            scale=2,
            color=color.white,
            font='VeraMono.ttf'
        )

        self.game_over_text = Text(
            text='',
            position=(0, 0.05),
            scale=3,
            color=color.red,
            origin=(0, 0),
            font='VeraMono.ttf'
        )

        self.restart_text = Text(
            text='',
            position=(0, -0.05),
            scale=2,
            color=color.yellow,
            origin=(0, 0),
            font='VeraMono.ttf'
        )

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        self.game_over = False
        self.score = 0
        self.move_timer = 0
        self.current_speed = base_speed

        cx = GRID_SIZE // 2
        cy = GRID_SIZE // 2
        self.snake = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)

        self.create_snake_visuals()
        self.spawn_food()
        self.update_score()
        self.game_over_text.text = ''
        self.restart_text.text = ''

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

    def create_snake_visuals(self):
        for i, (gx, gy) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gy)
            if i == 0:
                c = HEAD_COLOR
                sc = CELL_SIZE * 0.9
            else:
                c = BODY_COLOR
                sc = CELL_SIZE * 0.85
            e = Entity(
                model='cube',
                position=(wx, sc / 2, wz),
                scale=(sc, sc, sc),
                color=c,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

    def rebuild_snake_visuals(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        self.create_snake_visuals()

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free.append((x, y))
        if not free:
            self.end_game()
            return
        pos = random.choice(free)
        wx, wz = self.grid_to_world(pos[0], pos[1])
        sc = CELL_SIZE * 0.8
        self.food_entity.position = (wx, sc / 2 + 0.1, wz)
        self.food_pos = pos

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER'
        self.restart_text.text = 'Press R to restart'

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.reset()
            return

        if key in ('up', 'w'):
            if self.direction != (0, -1):
                self.next_direction = (0, 1)
        elif key in ('down', 's'):
            if self.direction != (0, 1):
                self.next_direction = (0, -1)
        elif key in ('left', 'a'):
            if self.direction != (1, 0):
                self.next_direction = (-1, 0)
        elif key in ('right', 'd'):
            if self.direction != (-1, 0):
                self.next_direction = (1, 0)

    def update(self):
        if self.game_over:
            return

        self.move_timer += time.dt
        if self.move_timer < self.current_speed:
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

        new_head = (new_x, new_y)

        if new_head in self.snake[1:]:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 1
            self.update_score()
            self.current_speed = max(min_speed, base_speed - self.score * speed_increment)
            self.spawn_food()
        else:
            self.snake.pop()

        self.rebuild_snake_visuals()

        self.food_entity.rotation_y += 90
        self.food_entity.y = CELL_SIZE * 0.4 + 0.1 + sin(time.time() * 3) * 0.15


game = SnakeGame()
app.run()
