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

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
Direction = Vec3

Direction.up = Vec3(0, 1, 0)
Direction.down = Vec3(0, -1, 0)
Direction.left = Vec3(-1, 0, 0)
Direction.right = Vec3(1, 0, 0)

Direction.opposite = {
    Direction.up: Direction.down,
    Direction.down: Direction.up,
    Direction.left: Direction.right,
    Direction.right: Direction.left
}

def grid_to_world(x, z):
    offset = (GRID_SIZE - 1) * CELL_SIZE / 2.0
    return Vec3(x * CELL_SIZE - offset, 0.5, z * CELL_SIZE - offset)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader,
    receive_cull=False
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    offset = GRID_SIZE * CELL_SIZE / 2.0
    pos = i * CELL_SIZE - offset
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.from_hex('#1a3a1a')
    )
    Entity(
        parent=grid_lines,
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.from_hex('#1a3a1a')
    )

wall_thickness = 0.5
wall_height = 1.5
wall_offset = GRID_SIZE * CELL_SIZE / 2.0 + wall_thickness / 2.0

wall_color = color.from_hex('#8B4513')

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, wall_offset), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -wall_offset), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(wall_offset, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-wall_offset, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader),
]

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
    color=color.gray
)

game_over_text = Text(
    text='',
    position=(0, 0.1),
    anchor='center',
    scale=3,
    color=color.red,
    background=True,
    enabled=False
)

restart_text = Text(
    text='',
    position=(0, -0.05),
    anchor='center',
    scale=2,
    color=color.yellow,
    enabled=False
)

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

        self.snake = []
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        for i in range(3):
            self.snake.append((start_x - i, start_z))

        self.direction = Direction.right
        self.next_direction = Direction.right
        self.score = 0
        self.speed = INITIAL_SPEED
        self.game_over = False
        self.move_timer = 0.0

        for i, (x, z) in enumerate(self.snake):
            pos = grid_to_world(x, z)
            if i == 0:
                head_color = color.from_hex('#00cc00')
                scale = (0.9, 0.9, 0.9)
            else:
                brightness = max(0.3, 1.0 - i * 0.03)
                head_color = color(0, int(180 * brightness), 0)
                scale = (0.85, 0.85, 0.85)

            seg = Entity(
                model='cube',
                position=pos,
                scale=scale,
                color=head_color,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(seg)

        score_text.text = 'Score: 0'
        speed_text.text = ''
        game_over_text.enabled = False
        restart_text.enabled = False

        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free_cells.append((x, z))

        if not free_cells:
            self.end_game()
            return

        fx, fz = random.choice(free_cells)
        pos = grid_to_world(fx, fz)

        if self.food_entity:
            destroy(self.food_entity)

        self.food_entity = Entity(
            model='cube',
            position=(pos.x, 0.5, pos.z),
            scale=(0.7, 0.7, 0.7),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        self.food_pos = (fx, fz)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.text = 'Press R to restart'
        restart_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return

        if self.food_entity:
            self.food_entity.rotation_y += time.time() * 100 % 360
            self.food_entity.y = 0.5 + 0.1 * sin(time.time() * 3)

        self.move_timer += dt
        move_interval = 1.0 / self.speed

        if self.move_timer >= move_interval:
            self.move_timer -= move_interval
            self.step()

    def step(self):
        self.direction = self.next_direction

        head_x, head_z = self.snake[0]
        new_x = head_x + int(self.direction.x)
        new_z = head_z + int(self.direction.z)

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        new_pos = (new_x, new_z)

        if new_pos in self.snake[1:]:
            self.end_game()
            return

        self.snake.insert(0, new_pos)

        ate = False
        if new_pos == self.food_pos:
            self.score += 1
            ate = True
            score_text.text = f'Score: {self.score}'
            self.speed = min(MAX_SPEED, INITIAL_SPEED + self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {self.speed:.1f}'
            self.spawn_food()

        if not ate:
            self.snake.pop()

        while len(self.snake_entities) < len(self.snake):
            i = len(self.snake_entities)
            if i == 0:
                seg_color = color.from_hex('#00cc00')
                seg_scale = (0.9, 0.9, 0.9)
            else:
                brightness = max(0.3, 1.0 - i * 0.03)
                seg_color = color(0, int(180 * brightness), 0)
                seg_scale = (0.85, 0.85, 0.85)

            seg = Entity(
                model='cube',
                position=(0, -10, 0),
                scale=seg_scale,
                color=seg_color,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(seg)

        for i, (x, z) in enumerate(self.snake):
            pos = grid_to_world(x, z)
            self.snake_entities[i].position = pos
            if i == 0:
                self.snake_entities[i].color = color.from_hex('#00cc00')
                self.snake_entities[i].scale = (0.9, 0.9, 0.9)
            else:
                brightness = max(0.3, 1.0 - i * 0.02)
                self.snake_entities[i].color = color(0, int(180 * brightness), 0)
                self.snake_entities[i].scale = (0.85, 0.85, 0.85)

def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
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

game = SnakeGame()

def update():
    game.update(time.dt)

app.run()
