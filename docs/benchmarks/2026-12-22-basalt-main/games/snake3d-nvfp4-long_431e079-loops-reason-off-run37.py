from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)
Sky(color=color.rgb(40, 40, 60))

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(parent=grid_lines, model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 110, 50))
    Entity(parent=grid_lines, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0.01, pos), color=color.rgb(50, 110, 50))

wall_color = color.rgb(100, 100, 100)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, half + 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, -half - 0.1), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0), anchor='center', scale=3,
                      color=color.red, enabled=False, font='Consolas')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  font='Consolas')

snake_material = lit_with_shadows_shader
food_material = lit_with_shadows_shader


class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        global game_over_text, score_text, speed_text
        game_over_text.enabled = False
        score_text.text = 'Score: 0'
        speed_text.text = ''

        if hasattr(self, 'snake_segments'):
            for seg in self.snake_segments:
                destroy(seg)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        self.snake_segments = []
        self.current_speed = BASE_SPEED
        self.move_timer = 0
        self.game_over = False
        self.score = 0
        self.pending_direction = None

        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.direction = (0, 1)

        for i in range(3):
            gx = start_x - i
            seg = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=self.grid_to_world(gx, start_y),
                color=color.rgb(0, 200, 0) if i == 0 else color.rgb(0, 160, 0),
                shader=snake_material
            )
            self.snake_segments.append(seg)

        self.snake_grid = [(start_x - i, start_y) for i in range(3)]
        self.spawn_food()

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (wx, CELL_SIZE * 0.45, wz)

    def spawn_food(self):
        occupied = set(self.snake_grid)
        free = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free.append((x, y))
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=self.grid_to_world(*self.food_pos),
            color=color.rgb(255, 50, 50),
            shader=food_material
        )

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.pending_direction = new_dir

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        if self.move_timer < self.current_speed:
            return
        self.move_timer = 0

        if self.pending_direction:
            self.direction = self.pending_direction
            self.pending_direction = None

        head = self.snake_grid[0]
        dx, dy = self.direction
        new_head = (head[0] + dx, head[1] + dy)

        nx, ny = new_head
        if nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE:
            self.end_game()
            return

        if new_head in self.snake_grid[1:]:
            self.end_game()
            return

        self.snake_grid.insert(0, new_head)

        ate = (new_head == self.food_pos)
        if not ate:
            self.snake_grid.pop()

        for i, seg in enumerate(self.snake_segments):
            gx, gy = self.snake_grid[i]
            seg.position = self.grid_to_world(gx, gy)
            if i == 0:
                seg.color = color.rgb(0, 220, 0)
            else:
                shade = max(80, 180 - i * 3)
                seg.color = color.rgb(0, shade, 0)

        if ate:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            gx, gy = self.snake_grid[-1]
            new_seg = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=self.grid_to_world(gx, gy),
                color=color.rgb(0, 160, 0),
                shader=snake_material
            )
            self.snake_segments.append(new_seg)
            self.spawn_food()

            self.current_speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {self.current_speed:.3f}s'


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
        game.restart()


def update(dt):
    game.update(dt)


app.run()
