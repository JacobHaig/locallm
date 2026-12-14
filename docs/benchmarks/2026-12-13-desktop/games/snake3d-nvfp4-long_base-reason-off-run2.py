from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.3
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))

floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, -0.5, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader,
    receive_cullback=True
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = i * CELL_SIZE - CELL_SIZE / 2 - CELL_SIZE / 2
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        position=(GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, -0.49, pos),
        parent=grid_lines,
        color=color.from_hex('#1a3a1a')
    )
    Entity(
        model='cube',
        scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        position=(pos, -0.49, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2),
        parent=grid_lines,
        color=color.from_hex('#1a3a1a')
    )

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.from_hex('#8B4513')

wall_positions = [
    ((GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, wall_height / 2 - 0.5, -CELL_SIZE / 2 - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2, wall_height / 2 - 0.5, GRID_SIZE * CELL_SIZE - CELL_SIZE / 2 + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((-CELL_SIZE / 2 - wall_thickness / 2, wall_height / 2 - 0.5, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ((GRID_SIZE * CELL_SIZE - CELL_SIZE / 2 + wall_thickness / 2, wall_height / 2 - 0.5, GRID_SIZE * CELL_SIZE / 2 - CELL_SIZE / 2), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
]

for pos, scale in wall_positions:
    Entity(model='cube', position=pos, scale=scale, color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.5), scale=3, color=color.red, origin=(0, 0))
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow, origin=(-0.5, 0.5))

class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake_entities = []
        self.snake_positions = []
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.speed = BASE_SPEED
        self.move_timer = 0
        self.grow_pending = 0

        game_over_text.text = ''
        score_text.text = 'Score: 0'
        speed_text.text = ''

        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        for i in range(3):
            pos = (start_x - i, start_y)
            self.snake_positions.append(pos)
            self.create_snake_segment(pos, i == 0)

        self.spawn_food()

    def grid_to_world(self, grid_pos):
        x = grid_pos[0] * CELL_SIZE
        z = grid_pos[1] * CELL_SIZE
        return (x, 0.25, z)

    def create_snake_segment(self, grid_pos, is_head=False):
        seg_color = color.from_hex('#00cc00') if not is_head else color.from_hex('#00ff00')
        seg = Entity(
            model='cube',
            position=self.grid_to_world(grid_pos),
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.5, CELL_SIZE * 0.9),
            color=seg_color,
            shader=lit_with_shadows_shader
        )
        self.snake_entities.append(seg)

    def spawn_food(self):
        occupied = set(self.snake_positions)
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free_cells.append((x, y))

        if not free_cells:
            self.end_game()
            return

        self.food_pos = random.choice(free_cells)
        if hasattr(self, 'food_entity') and self.food_entity:
            self.food_entity.position = self.grid_to_world(self.food_pos)
            self.food_entity.color = color.red
        else:
            self.food_entity = Entity(
                model='cube',
                position=self.grid_to_world(self.food_pos),
                scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                color=color.red,
                shader=lit_with_shadows_shader
            )

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        for seg in self.snake_entities:
            seg.color = color.gray

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        move_interval = 1.0 / self.speed

        if self.move_timer >= move_interval:
            self.move_timer = 0
            self.step()

        if hasattr(self, 'food_entity') and self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = 0.25 + 0.1 * abs(sin(time.real_time * 3))

    def step(self):
        self.direction = self.next_direction

        head = self.snake_positions[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
            self.end_game()
            return

        if new_head in self.snake_positions[1:]:
            self.end_game()
            return

        self.snake_positions.insert(0, new_head)
        self.snake_entities[0].position = self.grid_to_world(new_head)

        ate = (new_head == self.food_pos)

        if ate:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = min(MAX_SPEED, BASE_SPEED + self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {self.speed:.1f}'
            self.spawn_food()
            tail = self.snake_positions[-1]
            self.create_snake_segment(tail, False)
        else:
            tail = self.snake_positions.pop()
            if self.snake_entities:
                destroy(self.snake_entities.pop())

        for i, seg in enumerate(self.snake_entities):
            seg.position = self.grid_to_world(self.snake_positions[i])
            if i == 0:
                seg.color = color.from_hex('#00ff00')
            else:
                brightness = max(0.3, 1.0 - i * 0.03)
                seg.color = color.rgb(int(0 * brightness), int(204 * brightness), int(0 * brightness))

game = SnakeGame()

def input(key):
    if game.game_over:
        if key == 'r':
            for seg in game.snake_entities:
                destroy(seg)
            if hasattr(game, 'food_entity') and game.food_entity:
                destroy(game.food_entity)
            game.reset()
        return

    if key in ('up arrow', 'w'):
        if game.direction != (0, 1):
            game.next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, -1):
            game.next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if game.direction != (1, 0):
            game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (-1, 0):
            game.next_direction = (1, 0)

def update():
    game.update(time.dt)

app.run()
