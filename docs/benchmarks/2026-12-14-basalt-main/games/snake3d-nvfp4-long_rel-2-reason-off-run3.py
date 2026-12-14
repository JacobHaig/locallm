from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_DECREASE = 0.005

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
Direction = Entity(parent=camera, position=(0, 0, 1))

window.borderless = False
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.02, GRID_SIZE * CELL_SIZE),
    position=(0, 0.01, 0),
    color=color.from_hex('#3a6b33'),
    shader=lit_with_shadows_shader
)

for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.02, 0),
        color=color.from_hex('#4a7b43')
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        position=(0, 0.02, pos),
        color=color.from_hex('#4a7b43')
    )

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
       position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
       position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

DirectionLight = Entity(
    position=(10, 20, -10),
    model='cube',
    scale=(0.5, 0.5, 0.5),
    color=color.yellow,
    light_group=DirectionalLight
)

AmbientLight = Entity(
    color=color.rgba(180, 180, 200, 255),
    light_group=AmbientLight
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
    color=color.light_gray,
    background=True
)

game_over_text = Text(
    text='',
    position=(0, 0.1),
    scale=3,
    color=color.red,
    origin=(0, 0),
    background=True
)

restart_text = Text(
    text='',
    position=(0, -0.05),
    scale=2,
    color=color.white,
    origin=(0, 0),
    background=True
)


class SnakeGame:
    def __init__(self):
        self.init_game()

    def init_game(self):
        self.snake_entities = []
        self.snake = []
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.snake = [(start_x, start_y), (start_x - 1, start_y), (start_x - 2, start_y)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.speed = SPEED_START
        self.move_timer = 0
        self.food_entity = None
        self.food_pos = None

        for entity in self.snake_entities:
            destroy(entity)
        self.snake_entities = []

        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.create_snake_visuals()
        self.spawn_food()
        self.update_score()
        game_over_text.text = ''
        restart_text.text = ''

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (wx, 0.4, wz)

    def create_snake_visuals(self):
        for i, (gx, gy) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gy)
            if i == 0:
                col = color.from_hex('#00cc00')
            else:
                col = color.from_hex('#009900')
            entity = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
                position=pos,
                color=col,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(entity)

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free_cells.append((x, y))
        if not free_cells:
            self.win_game()
            return
        self.food_pos = random.choice(free_cells)
        pos = self.grid_to_world(*self.food_pos)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(pos[0], pos[1] + 0.1, pos[2]),
            color=color.red,
            shader=lit_with_shadows_shader
        )

    def update_score(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.speed:.2f}s'

    def win_game(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        restart_text.text = 'Press R to restart'

    def game_over_trigger(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        for entity in self.snake_entities:
            entity.color = color.from_hex('#660000')

    def update(self, time):
        if self.game_over:
            return

        self.move_timer += time
        if self.move_timer >= self.speed:
            self.move_timer = 0
            self.move_snake()

        if self.food_entity:
            self.food_entity.rotation_y += time * 90
            self.food_entity.y = self.grid_to_world(*self.food_pos)[1] + 0.1 + abs(sin(time.time() * 3)) * 0.2

    def move_snake(self):
        self.direction = self.next_direction
        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_x = head_x + dx
        new_y = head_y + dy

        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.game_over_trigger()
            return

        new_head = (new_x, new_y)
        if new_head in self.snake:
            self.game_over_trigger()
            return

        self.snake.insert(0, new_head)

        ate = False
        if self.food_pos and new_head == self.food_pos:
            self.score += 1
            ate = True
            self.speed = max(SPEED_MIN, self.speed - SPEED_DECREASE)
            self.update_score()

        if not ate:
            self.snake.pop()

        self.rebuild_snake_visuals()

        if ate:
            self.spawn_food()

    def rebuild_snake_visuals(self):
        for entity in self.snake_entities:
            destroy(entity)
        self.snake_entities = []

        for i, (gx, gy) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gy)
            if i == 0:
                col = color.from_hex('#00ff00')
                scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9)
            elif i == 1:
                col = color.from_hex('#00bb00')
                scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.75, CELL_SIZE * 0.85)
            else:
                ratio = max(0.5, 1.0 - (i / len(self.snake)) * 0.4)
                g = int(150 * ratio)
                col = color.rgb(0, g, 0)
                scale = (CELL_SIZE * 0.8, CELL_SIZE * 0.7, CELL_SIZE * 0.8)

            entity = Entity(
                model='cube',
                scale=scale,
                position=pos,
                color=col,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(entity)


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.init_game()
        return

    if key in ('up arrow', 'w'):
        if game.direction != (0, -1):
            game.next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, 1):
            game.next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if game.direction != (1, 0):
            game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (-1, 0):
            game.next_direction = (1, 0)


def update(time):
    game.update(time)


app.run()
