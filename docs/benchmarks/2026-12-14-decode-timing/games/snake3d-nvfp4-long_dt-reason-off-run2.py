from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.3
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
Direction = Entity(parent=camera, position=(0, 0, 1))

Direction.entity.parent = camera
Direction.entity.position = (0, 0, 1)
Direction.entity.rotation = (0, 0, 0)

sky = Sky()

floor = Entity(
    model='cube',
    position=(0, -0.5, 0),
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

grid_line_color = color.from_hex('#1a3a18')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(model='cube', position=(pos, 0.01, 0), scale=(0.05, 0.02, GRID_SIZE * CELL_SIZE), color=grid_line_color)
    Entity(model='cube', position=(0, 0.01, pos), scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.05), color=grid_line_color)

wall_color = color.from_hex('#8B4513')
wall_height = 1.0
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', position=(0, wall_height / 2, half + 0.5), scale=(GRID_SIZE * CELL_SIZE + 2, wall_height, 1), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(0, wall_height / 2, -half - 0.5), scale=(GRID_SIZE * CELL_SIZE + 2, wall_height, 1), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(half + 0.5, wall_height / 2, 0), scale=(1, wall_height, GRID_SIZE * CELL_SIZE + 2), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(-half - 0.5, wall_height / 2, 0), scale=(1, wall_height, GRID_SIZE * CELL_SIZE + 2), color=wall_color, shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin='center', visible=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow, origin='center', visible=False)

class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = []
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        for i in range(3):
            self.snake.append((start_x - i, start_y))

        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.grow_pending = 0
        self.score = 0
        self.speed = INITIAL_SPEED
        self.game_over = False
        self.move_timer = 0.0

        self.snake_entities = []
        for i, (x, y) in enumerate(self.snake):
            if i == 0:
                col = color.from_hex('#00cc00')
            else:
                col = color.from_hex('#009900')
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=col,
                shader=lit_with_shadows_shader,
                cast_shadows=True
            )
            self.update_entity_position(e, x, y)
            self.snake_entities.append(e)

        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            color=color.red,
            shader=lit_with_shadows_shader,
            cast_shadows=True
        )
        self.spawn_food()

        score_text.text = 'Score: 0'
        game_over_text.visible = False
        restart_text.visible = False

    def update_entity_position(self, entity, gx, gy):
        wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        entity.position = (wx, CELL_SIZE * 0.45, wz)

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free_cells.append((x, y))
        if free_cells:
            self.food_pos = random.choice(free_cells)
            self.update_entity_position(self.food_entity, *self.food_pos)
            self.food_entity.color = color.red
        else:
            self.food_entity.enabled = False

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        interval = 1.0 / self.speed

        if self.move_timer >= interval:
            self.move_timer -= interval
            self.step()

    def step(self):
        self.direction = self.next_direction

        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_head = (head_x + dx, head_y + dy)

        nx, ny = new_head

        if nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE:
            self.end_game()
            return

        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        ate = False
        if new_head == self.food_pos:
            self.score += 1
            ate = True
            score_text.text = f'Score: {self.score}'
            self.speed = min(self.speed + SPEED_INCREMENT, MAX_SPEED)
            self.spawn_food()

        if not ate:
            old = self.snake.pop()
        else:
            old = None

        self.rebuild_snake_visuals()

    def rebuild_snake_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=color.from_hex('#009900'),
                shader=lit_with_shadows_shader,
                cast_shadows=True
            )
            self.snake_entities.append(e)

        for i, e in enumerate(self.snake_entities):
            if i < len(self.snake):
                e.enabled = True
                if i == 0:
                    e.color = color.from_hex('#00ff00')
                    e.scale = (CELL_SIZE * 0.95, CELL_SIZE * 0.95, CELL_SIZE * 0.95)
                else:
                    e.color = color.from_hex('#009900')
                    e.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
                self.update_entity_position(e, *self.snake[i])
            else:
                e.enabled = False

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.visible = True
        restart_text.visible = True
        self.food_entity.color = color.gray

    def restart(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
        self.reset()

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

def update(dt):
    game.update(dt)

app.run()
