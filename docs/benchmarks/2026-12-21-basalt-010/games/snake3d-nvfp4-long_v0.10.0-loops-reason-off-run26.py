from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(34, 100, 34)
SNAKE_HEAD_COLOR = color.rgb(0, 200, 0)

base_speed = 0.18
speed_increase = 0.003
min_speed = 0.06

directions = {
    'up': Vec3(0, 0, 1),
    'down': Vec3(0, 0, -1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0),
}

opposite = {
    'up': 'down',
    'down': 'up',
    'left': 'right',
    'right': 'left',
}

key_map = {
    'w': 'up', 'up arrow': 'up',
    's': 'down', 'down arrow': 'down',
    'a': 'left', 'left arrow': 'left',
    'd': 'right', 'right arrow': 'right',
}

class Game:
    def __init__(self):
        self.score = 0
        self.speed = base_speed
        self.game_over = False
        self.paused = False
        self.move_timer = 0
        self.snake = []
        self.direction = 'right'
        self.next_direction = 'right'
        self.food_pos = None
        self.snake_entities = []
        self.food_entity = None
        self.setup()

    def setup(self):
        mid = GRID_SIZE // 2
        self.snake = [
            Vec3(mid, 0, mid),
            Vec3(mid - 1, 0, mid),
            Vec3(mid - 2, 0, mid),
        ]
        self.direction = 'right'
        self.next_direction = 'right'
        self.score = 0
        self.speed = base_speed
        self.game_over = False
        self.move_timer = 0
        self.spawn_food()
        self.update_visuals()
        score_text.text = f'Score: {self.score}'
        game_over_text.enabled = False

    def grid_to_world(self, pos):
        return Vec3(
            (pos.x - GRID_SIZE // 2 + 0.5) * CELL_SIZE,
            0.5,
            (pos.y - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        )

    def spawn_food(self):
        occupied = set((s.x, s.y) for s in self.snake)
        free = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free.append(Vec3(x, 0, y))
        if free:
            self.food_pos = random.choice(free)

    def update_visuals(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        for i, seg in enumerate(self.snake):
            world_pos = self.grid_to_world(seg)
            c = SNAKE_HEAD_COLOR if i == 0 else SNAKE_COLOR
            e = Entity(
                model='cube',
                position=world_pos,
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=c,
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_entities.append(e)

        if self.food_entity:
            destroy(self.food_entity)
        if self.food_pos:
            world_pos = self.grid_to_world(self.food_pos)
            self.food_entity = Entity(
                model='cube',
                position=world_pos,
                scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                color=FOOD_COLOR,
                shader=lit_with_shadows_shader,
                collider='box'
            )

    def move(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head = self.snake[0]
        d = directions[self.direction]
        new_head = Vec3(head.x + d.x, head.y + d.z, head.z)

        # Check wall collision
        if new_head.x < 0 or new_head.x >= GRID_SIZE or new_head.z < 0 or new_head.z >= GRID_SIZE:
            self.end_game()
            return

        # Check self collision
        for seg in self.snake:
            if new_head.x == seg.x and new_head.z == seg.z:
                self.end_game()
                return

        # Check food
        ate = False
        if self.food_pos and new_head.x == self.food_pos.x and new_head.z == self.food_pos.z:
            ate = True
            self.score += 1
            self.speed = max(min_speed, base_speed - self.score * speed_increase)
            score_text.text = f'Score: {self.score}'

        # Move snake
        self.snake.insert(0, new_head)
        if not ate:
            self.snake.pop()
        else:
            self.spawn_food()

        self.update_visuals()

    def end_game(self):
        self.game_over = True
        game_over_text.enabled = True

    def restart(self):
        self.setup()

game = Game()

# Camera
camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

# Floor
floor = Entity(
    model='cube',
    position=(0, 0, 0),
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    color=FLOOR_COLOR,
    shader=lit_with_shadows_shader,
    receiver=True
)

# Grid lines for visual reference
for i in range(GRID_SIZE + 1):
    offset = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        model='cube',
        position=(offset, 0.06, 0),
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        color=color.rgb(50, 130, 50),
        unlit=True
    )
    Entity(
        model='cube',
        position=(0, 0.06, offset),
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        color=color.rgb(50, 130, 50),
        unlit=True
    )

# Walls
wall_height = 1.0
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

wall_positions = [
    ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
]

for pos, scale in wall_positions:
    Entity(
        model='cube',
        position=pos,
        scale=scale,
        color=WALL_COLOR,
        shader=lit_with_shadows_shader,
        collider='box'
    )

# Lighting
DirectionalLight(position=(5, 15, -5), shadows=True)
AmbientLight(color=color.rgb(60, 60, 80), intensity=0.5)

# UI
score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white,
    font='Consolas'
)

game_over_text = Text(
    text='GAME OVER\nPress R to restart',
    position=(0, 0.05),
    origin=(0, 0),
    scale=2.5,
    color=color.red,
    font='Consolas',
    enabled=False
)

def input(key):
    if key in key_map:
        new_dir = key_map[key]
        if new_dir != opposite[game.direction]:
            game.next_direction = new_dir
    if key == 'r':
        game.restart()

def update(input):
    if game.game_over:
        return
    game.move_timer += time.dt
    if game.move_timer >= game.speed:
        game.move_timer = 0
        game.move()

app.run()
