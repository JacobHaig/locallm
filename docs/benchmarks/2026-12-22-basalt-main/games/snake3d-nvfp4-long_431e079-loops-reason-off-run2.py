from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
MOVE_DELAY_START = 0.18
MOVE_DELAY_MIN = 0.06
SPEED_INCREMENT = 0.004

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2e5e1e'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a7a2a')
for i in range(GRID_SIZE + 1):
    offset = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
           position=(0, 0.01, offset), color=grid_line_color, unlit=True)
    Entity(model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
           position=(offset, 0.01, 0), color=grid_line_color, unlit=True)

wall_color = color.from_hex('#8B4513')
wall_h = 0.6
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, half + 0.1), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2),
       position=(0, wall_h / 2, -half - 0.1), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_h / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_h / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='', position=(0, -0.15), scale=1.8,
                    color=color.yellow, origin=(0, 0), enabled=False)

UP = (0, 1)
DOWN = (0, -1)
LEFT = (-1, 0)
RIGHT = (1, 0)

OPPOSITE = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}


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

        self.score = 0
        self.move_delay = MOVE_DELAY_START
        self.game_over = False
        self.started = False

        mid = GRID_SIZE // 2
        self.snake_cells = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = RIGHT
        self.next_direction = RIGHT

        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        restart_text.enabled = False

        self._build_snake_visuals()
        self.spawn_food()

    def _grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

    def _build_snake_visuals(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        for i, (gx, gy) in enumerate(self.snake_cells):
            wx, wz = self._grid_to_world(gx, gy)
            if i == 0:
                col = color.from_hex('#00cc00')
                sc = 0.9
            else:
                shade = max(0.3, 1.0 - i * 0.02)
                col = color(0, int(180 * shade), 0)
                sc = 0.85
            e = Entity(
                model='cube',
                scale=(sc, sc, sc),
                position=(wx, sc / 2, wz),
                color=col,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

    def _update_snake_visuals(self):
        for i, (gx, gy) in enumerate(self.snake_cells):
            wx, wz = self._grid_to_world(gx, gy)
            if i < len(self.snake_entities):
                self.snake_entities[i].position = (wx, self.snake_entities[i].scale.y / 2, wz)

    def spawn_food(self):
        occupied = set(self.snake_cells)
        free = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free.append((x, y))
        if not free:
            self._win()
            return
        fx, fy = random.choice(free)
        wx, wz = self._grid_to_world(fx, fy)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(0.7, 0.7, 0.7),
            position=(wx, 0.35, wz),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        self.food_pos = (fx, fy)

    def _win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        game_over_text.color = color.gold
        game_over_text.enabled = True
        restart_text.text = 'Press R to restart'
        restart_text.enabled = True

    def _die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.color = color.red
        game_over_text.enabled = True
        restart_text.text = 'Press R to restart'
        restart_text.enabled = True

    def step(self):
        if self.game_over or not self.started:
            return

        self.direction = self.next_direction
        head_x, head_y = self.snake_cells[0]
        dx, dy = self.direction
        new_x = head_x + dx
        new_y = head_y + dy

        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self._die()
            return

        new_head = (new_x, new_y)
        if new_head in self.snake_cells:
            self._die()
            return

        self.snake_cells.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.move_delay = max(MOVE_DELAY_MIN, self.move_delay - SPEED_INCREMENT)
            self._grow_visual()
            self.spawn_food()
        else:
            self.snake_cells.pop()

        self._update_snake_visuals()

    def _grow_visual(self):
        last_gx, last_gy = self.snake_cells[-1]
        wx, wz = self._grid_to_world(last_gx, last_gy)
        idx = len(self.snake_entities)
        shade = max(0.3, 1.0 - idx * 0.02)
        e = Entity(
            model='cube',
            scale=(0.85, 0.85, 0.85),
            position=(wx, 0.425, wz),
            color=color(0, int(180 * shade), 0),
            shader=lit_with_shadows_shader
        )
        self.snake_entities.append(e)


game = SnakeGame()
move_timer = 0.0


def input(key):
    global game, move_timer

    if key == 'r':
        game.reset()
        move_timer = 0.0
        return

    if game.game_over:
        return

    if not game.started:
        game.started = True

    if key in ('up arrow', 'w'):
        if game.direction != DOWN:
            game.next_direction = UP
    elif key in ('down arrow', 's'):
        if game.direction != UP:
            game.next_direction = DOWN
    elif key in ('left arrow', 'a'):
        if game.direction != RIGHT:
            game.next_direction = LEFT
    elif key in ('right arrow', 'd'):
        if game.direction != LEFT:
            game.next_direction = RIGHT


def update():
    global move_timer
    if game.game_over or not game.started:
        return
    move_timer += time.dt
    if move_timer >= game.move_delay:
        move_timer = 0.0
        game.step()


app.run()
