from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.3
MAX_SPEED = 15.0

floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.5, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader,
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        position=(pos, 0.01, 0),
        scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        color=color.from_hex('#1a3a1a'),
        parent=grid_lines
    )
    Entity(
        model='cube',
        position=(0, 0.01, pos),
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        color=color.from_hex('#1a3a1a'),
        parent=grid_lines
    )

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.from_hex('#8B4513')
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', position=(0, wall_height / 2 - 0.5, half), scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(0, wall_height / 2 - 0.5, -half), scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(half, wall_height / 2 - 0.5, 0), scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(-half, wall_height / 2 - 0.5, 0), scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE), color=wall_color, shader=lit_with_shadows_shader),
]

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)

DirectionalLight(position=(5, 20, -5), rotation=(50, -30, 0), shadows=True)
AmbientLight(color=color.rgba(100, 100, 120, 255))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
speed_text = Text(text='Speed: 1.0x', position=(-0.85, 0.38), scale=1.5, color=color.yellow)
game_over_text = Text(text='', position=(0, 0.3), scale=3, color=color.red, anchor='center', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, 0.2), scale=2, color=color.white, anchor='center', enabled=False)

class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.speed = INITIAL_SPEED
        self.game_over = False
        self.move_timer = 0.0

        head_grid = self.snake[0]
        head_world = self.grid_to_world(head_grid)
        head = Entity(
            model='cube',
            position=head_world,
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
        self.snake_entities.append(head)

        body_grid = self.snake[1] if len(self.snake) > 1 else (head_grid[0] - 1, head_grid[1])
        body_world = self.grid_to_world(body_grid)
        body = Entity(
            model='cube',
            position=body_world,
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
            color=color.from_hex('#009933'),
            shader=lit_with_shadows_shader
        )
        self.snake_entities.append(body)
        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2), (GRID_SIZE // 2 - 1, GRID_SIZE // 2)]

        self.spawn_food()
        self.update_ui()
        game_over_text.enabled = False
        restart_text.enabled = False

    def grid_to_world(self, grid_pos):
        x = (grid_pos[0] - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        z = (grid_pos[1] - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (x, 0, z)

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
        if not free_cells:
            self.end_game()
            return
        cell = random.choice(free_cells)
        world_pos = self.grid_to_world(cell)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            position=(world_pos[0], 0.3, world_pos[2]),
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        self.food_cell = cell

    def update_ui(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.speed / INITIAL_SPEED:.1f}x'

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.enabled = True

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def update(self, dt):
        if self.game_over:
            return

        if self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = 0.3 + 0.1 * sin(time.real_time * 3)

        self.move_timer += dt
        move_interval = 1.0 / self.speed

        if self.move_timer >= move_interval:
            self.move_timer -= move_interval
            self.step()

    def step(self):
        self.direction = self.next_direction
        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
            self.end_game()
            return

        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        ate = False
        if new_head == self.food_cell:
            self.score += 10
            self.speed = min(self.speed + SPEED_INCREMENT, MAX_SPEED)
            self.spawn_food()
            ate = True

        if not ate:
            self.snake.pop()

        self.update_snake_visuals()
        self.update_ui()

    def update_snake_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            idx = len(self.snake_entities)
            entity = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                color=color.from_hex('#009933'),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(entity)

        while len(self.snake_entities) > len(self.snake):
            extra = self.snake_entities.pop()
            destroy(extra)

        for i, (grid_pos, entity) in enumerate(zip(self.snake, self.snake_entities)):
            world_pos = self.grid_to_world(grid_pos)
            if i == 0:
                entity.position = (world_pos[0], 0.1, world_pos[2])
                entity.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
                entity.color = color.from_hex('#00ff55')
            else:
                entity.position = (world_pos[0], 0.05, world_pos[2])
                entity.scale = (CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8)
                brightness = max(0.3, 1.0 - i * 0.03)
                entity.color = color.rgb(int(0 * brightness), int(153 * brightness), int(51 * brightness))


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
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
