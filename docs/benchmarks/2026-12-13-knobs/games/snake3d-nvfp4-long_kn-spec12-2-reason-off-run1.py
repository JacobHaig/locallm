from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.004

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
Direction = Vec3

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_line_color = color.rgb(28, 100, 28)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.04, 0.12, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.04),
           position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.rgb(80, 50, 20)
wall_height = 0.6
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, half + 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, -half - 0.15), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
       shader=lit_with_shadows_shader)

Direction.up = Direction(0, 0, 1)
Direction.down = Direction(0, 0, -1)
Direction.left = Direction(-1, 0, 0)
Direction.right = Direction(1, 0, 0)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.5), origin='center',
                      scale=3, color=color.red, enabled=False)
restart_text = Text(text='', position=(0, 0.35), origin='center',
                    scale=1.8, color=color.yellow, enabled=False)

Direction.up = Direction(0, 0, 1)
Direction.down = Direction(0, 0, -1)
Direction.left = Direction(-1, 0, 0)
Direction.right = Direction(1, 0, 0)


class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.direction = Direction.right
        self.next_direction = Direction.right
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.current_speed = SPEED_START
        self.snake_cells = []
        self.init()

    def init(self):
        self.clear()
        self.score = 0
        self.game_over = False
        self.current_speed = SPEED_START
        self.direction = Direction.right
        self.next_direction = Direction.right
        self.move_timer = 0
        self.snake_cells = []
        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        restart_text.enabled = False

        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        for i in range(3):
            cell = (start_x - i, start_y)
            self.snake_cells.append(cell)
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=self.cell_to_world(cell[0], cell[1]),
                color=color.rgb(0, 200, 50),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        self.spawn_food()

    def clear(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

    def cell_to_world(self, x, y):
        wx = (x - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (y - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (wx, CELL_SIZE * 0.45, wz)

    def spawn_food(self):
        occupied = set(self.snake_cells)
        free = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free.append((x, y))
        if not free:
            self.end_game()
            return
        pos = random.choice(free)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=self.cell_to_world(pos[0], pos[1]),
            color=color.rgb(220, 30, 30),
            shader=lit_with_shadows_shader
        )
        self.food_pos = pos

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.text = 'Press R to restart'
        restart_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        if self.move_timer < self.current_speed:
            return
        self.move_timer = 0

        self.direction = self.next_direction

        head = self.snake_cells[-1]
        new_head = (head[0] + self.direction.x, head[1] + self.direction.z)

        if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
                new_head[1] < 0 or new_head[1] >= GRID_SIZE):
            self.end_game()
            return

        if new_head in self.snake_cells:
            self.end_game()
            return

        self.snake_cells.append(new_head)

        new_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=self.cell_to_world(new_head[0], new_head[1]),
            color=color.rgb(0, 220, 70),
            shader=lit_with_shadows_shader
        )
        self.snake_entities.append(new_entity)

        if new_head == self.food_pos:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.current_speed = max(SPEED_MIN, SPEED_START - self.score * SPEED_INCREMENT)
            destroy(self.food_entity)
            self.food_entity = None
            self.spawn_food()
        else:
            old = self.snake_cells.pop(0)
            destroy(self.snake_entities.pop(0))

        for i, e in enumerate(self.snake_entities):
            cell = self.snake_cells[i]
            e.position = self.cell_to_world(cell[0], cell[1])
            if i == len(self.snake_entities) - 1:
                e.color = color.rgb(0, 255, 90)
            else:
                shade = 150 + int(80 * i / max(len(self.snake_entities) - 1, 1))
                e.color = color.rgb(0, shade, 30)


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.init()
        return

    if key in ('up arrow', 'w'):
        if game.direction != Direction.down:
            game.next_direction = Direction.up
    elif key in ('down arrow', 's'):
        if game.direction != Direction.up:
            game.next_direction = Direction.down
    elif key in ('left arrow', 'a'):
        if game.direction != Direction.right:
            game.next_direction = Direction.left
    elif key in ('right arrow', 'd'):
        if game.direction != Direction.left:
            game.next_direction = Direction.right


def update():
    game.update(time.dt)


app.run()
