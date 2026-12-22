from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
MOVE_DELAY_START = 0.18
MOVE_DELAY_MIN = 0.06
SPEED_INCREMENT = 0.004

wall_color = color.rgb(80, 80, 80)
floor_color = color.rgb(34, 120, 34)
snake_head_color = color.rgb(255, 220, 40)
snake_body_color = color.rgb(40, 180, 40)
food_color = color.rgb(220, 40, 40)
grid_line_color = color.rgb(28, 100, 28)

board_center_x = (GRID_SIZE * CELL_SIZE) / 2
board_center_z = (GRID_SIZE * CELL_SIZE) / 2

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=floor_color,
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

for i in range(GRID_SIZE + 1):
    pos = i * CELL_SIZE
    Entity(
        model='cube',
        position=(pos, 0.01, board_center_z),
        scale=(0.04, 0.02, GRID_SIZE * CELL_SIZE),
        color=grid_line_color
    )
    Entity(
        model='cube',
        position=(board_center_x, 0.01, pos),
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.04),
        color=grid_line_color
    )

wall_thickness = 0.3
wall_height = 1.0
wall_y = wall_height / 2

Entity(
    model='cube',
    position=(-wall_thickness / 2, wall_y, board_center_z),
    scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2),
    color=wall_color,
    shader=lit_with_shadows_shader,
    cast_shadows=True
)
Entity(
    model='cube',
    position=(GRID_SIZE * CELL_SIZE + wall_thickness / 2, wall_y, board_center_z),
    scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE + wall_thickness * 2),
    color=wall_color,
    shader=lit_with_shadows_shader,
    cast_shadows=True
)
Entity(
    model='cube',
    position=(board_center_x, wall_y, -wall_thickness / 2),
    scale=(GRID_SIZE * CELL_SIZE, wall_height, wall_thickness),
    color=wall_color,
    shader=lit_with_shadows_shader,
    cast_shadows=True
)
Entity(
    model='cube',
    position=(board_center_x, wall_y, GRID_SIZE * CELL_SIZE + wall_thickness / 2),
    scale=(GRID_SIZE * CELL_SIZE, wall_height, wall_thickness),
    color=wall_color,
    shader=lit_with_shadows_shader,
    cast_shadows=True
)

camera.position = (board_center_x, 22, board_center_z + 14)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=1.5,
    color=color.white,
    background=True
)

speed_text = Text(
    text='',
    position=(-0.85, 0.38),
    scale=1.0,
    color=color.yellow,
    background=True
)

game_over_text = Text(
    text='',
    position=(0, 0),
    anchor='center',
    scale=2.5,
    color=color.red,
    background=True
)

restart_text = Text(
    text='',
    position=(0, -0.12),
    anchor='center',
    scale=1.5,
    color=color.white,
    background=True
)

start_text = Text(
    text='Arrow Keys / WASD to move',
    position=(0, -0.35),
    anchor='center',
    scale=1.2,
    color=color.light_gray,
    background=True
)

directions = {
    'up': (0, 1),
    'down': (0, -1),
    'left': (-1, 0),
    'right': (1, 0)
}

opposite = {
    'up': 'down',
    'down': 'up',
    'left': 'right',
    'right': 'left'
}

key_map = {
    'w': 'up', 'up arrow': 'up',
    's': 'down', 'down arrow': 'down',
    'a': 'left', 'left arrow': 'left',
    'd': 'right', 'right arrow': 'right'
}


class SnakeGame:
    def __init__(self):
        self.init()

    def init(self):
        self.game_over = False
        self.score = 0
        self.move_delay = MOVE_DELAY_START
        self.move_timer = 0.0
        self.direction = 'right'
        self.next_direction = 'right'

        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.snake = [
            (start_x, start_y),
            (start_x - 1, start_y),
            (start_x - 2, start_y)
        ]

        self.snake_entities = []
        self.food_entity = None

        self.create_snake_visuals()
        self.spawn_food()
        self.update_score_display()

        game_over_text.text = ''
        restart_text.text = ''
        start_text.text = 'Arrow Keys / WASD to move'
        speed_text.text = ''

    def grid_to_world(self, gx, gy):
        wx = gx * CELL_SIZE + CELL_SIZE / 2
        wz = gy * CELL_SIZE + CELL_SIZE / 2
        return Vec3(wx, CELL_SIZE / 2, wz)

    def create_snake_visuals(self):
        for i, (gx, gy) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gy)
            if i == 0:
                e = Entity(
                    model='cube',
                    position=pos,
                    scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                    color=snake_head_color,
                    shader=lit_with_shadows_shader,
                    cast_shadows=True
                )
            else:
                e = Entity(
                    model='cube',
                    position=pos,
                    scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                    color=snake_body_color,
                    shader=lit_with_shadows_shader,
                    cast_shadows=True
                )
            self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free_cells.append((x, y))

        if not free_cells:
            self.trigger_game_over()
            return

        fx, fy = random.choice(free_cells)
        pos = self.grid_to_world(fx, fy)

        if self.food_entity:
            destroy(self.food_entity)

        self.food_entity = Entity(
            model='cube',
            position=pos,
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            color=food_color,
            shader=lit_with_shadows_shader,
            cast_shadows=True
        )
        self.food_pos = (fx, fy)

    def update_score_display(self):
        score_text.text = f'Score: {self.score}'
        speed_pct = int(((MOVE_DELAY_START - self.move_delay) / (MOVE_DELAY_START - MOVE_DELAY_MIN)) * 100)
        speed_text.text = f'Speed: {max(0, speed_pct)}%'

    def trigger_game_over(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        start_text.text = ''
        for e in self.snake_entities:
            e.color = color.rgb(150, 50, 50)

    def set_direction(self, new_dir):
        if new_dir != opposite.get(self.direction, ''):
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        dx, dy = directions[self.direction]
        head_x, head_y = self.snake[0]
        new_x = head_x + dx
        new_y = head_y + dy

        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.trigger_game_over()
            return

        new_head = (new_x, new_y)

        if new_head in self.snake[1:]:
            self.trigger_game_over()
            return

        self.snake.insert(0, new_head)

        ate = (new_head == self.food_pos)

        if ate:
            self.score += 1
            self.move_delay = max(MOVE_DELAY_MIN, self.move_delay - SPEED_INCREMENT)
            self.update_score_display()
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_visuals()

    def update_visuals(self):
        needed = len(self.snake)

        while len(self.snake_entities) < needed:
            gx, gy = self.snake[len(self.snake_entities)]
            pos = self.grid_to_world(gx, gy)
            e = Entity(
                model='cube',
                position=pos,
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                color=snake_body_color,
                shader=lit_with_shadows_shader,
                cast_shadows=True
            )
            self.snake_entities.append(e)

        while len(self.snake_entities) > needed:
            e = self.snake_entities.pop()
            destroy(e)

        for i, (gx, gy) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gy)
            self.snake_entities[i].position = pos
            if i == 0:
                self.snake_entities[i].color = snake_head_color
                self.snake_entities[i].scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
            else:
                self.snake_entities[i].color = snake_body_color
                self.snake_entities[i].scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85)


game = SnakeGame()


def input(key):
    if key in key_map:
        if not game.game_over:
            game.set_direction(key_map[key])
            start_text.text = ''

    if key == 'r':
        for e in game.snake_entities:
            destroy(e)
        if game.food_entity:
            destroy(game.food_entity)
        game.snake_entities.clear()
        game.init()


def update(dt):
    if game.game_over:
        return

    game.move_timer += dt
    if game.move_timer >= game.move_delay:
        game.move_timer = 0.0
        game.step()

    if game.food_entity and not game.game_over:
        game.food_entity.rotation_y += 90 * dt
        game.food_entity.y = CELL_SIZE / 2 + 0.1 * abs(sin(time.real_time * 3))


app.run()
