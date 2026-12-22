from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.005

wall_color = color.rgb(80, 80, 80)
floor_color = color.rgb(34, 120, 34)
snake_head_color = color.rgb(255, 200, 0)
snake_body_color = color.rgb(0, 180, 50)
food_color = color.rgb(255, 50, 50)

Entity.default_shader = lit_with_shadows_shader

Direction = {
    'up': Vec3(0, 0, 1),
    'down': Vec3(0, 0, -1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0)
}

opposite = {
    'up': 'down',
    'down': 'up',
    'left': 'right',
    'right': 'left'
}


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.5, wz)


class SnakeGame:
    def __init__(self):
        self.score = 0
        self.speed = SPEED_START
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
            Vec3(mid - 1, 0, mid),
            Vec3(mid - 2, 0, mid),
            Vec3(mid - 3, 0, mid),
        ]
        self.direction = 'right'
        self.next_direction = 'right'
        self.score = 0
        self.speed = SPEED_START
        self.game_over = False
        self.move_timer = 0
        self.spawn_food()
        self.update_visuals()
        score_text.text = f'Score: {self.score}'
        game_over_text.enabled = False
        restart_text.enabled = False

    def spawn_food(self):
        occupied = set((s.x, s.z) for s in self.snake)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append(Vec3(x, 0, z))
        if free:
            self.food_pos = random.choice(free)
        else:
            self.food_pos = None

    def update_visuals(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        for i, seg in enumerate(self.snake):
            pos = grid_to_world(seg.x, seg.z)
            if i == 0:
                e = Entity(model='cube', position=pos, color=snake_head_color,
                           scale=CELL_SIZE * 0.9, shader=Entity.default_shader)
            else:
                e = Entity(model='cube', position=pos, color=snake_body_color,
                           scale=CELL_SIZE * 0.85, shader=Entity.default_shader)
            self.snake_entities.append(e)

        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None
        if self.food_pos:
            pos = grid_to_world(self.food_pos.x, self.food_pos.z)
            self.food_entity = Entity(model='cube', position=pos, color=food_color,
                                      scale=CELL_SIZE * 0.7, shader=Entity.default_shader)

    def change_direction(self, new_dir):
        if new_dir != opposite.get(self.direction, ''):
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head = self.snake[0]
        delta = Direction[self.direction]
        new_head = Vec3(head.x + int(delta.x), 0, head.z + int(delta.z))

        # Wall collision
        if new_head.x < 0 or new_head.x >= GRID_SIZE or new_head.z < 0 or new_head.z >= GRID_SIZE:
            self.end_game()
            return

        # Self collision
        for seg in self.snake:
            if seg.x == new_head.x and seg.z == new_head.z:
                self.end_game()
                return

        # Move snake
        self.snake.insert(0, new_head)

        # Check food
        if self.food_pos and new_head.x == self.food_pos.x and new_head.z == self.food_pos.z:
            self.score += 1
            self.speed = max(SPEED_MIN, self.speed - SPEED_INCREMENT)
            score_text.text = f'Score: {self.score}'
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_visuals()

    def end_game(self):
        self.game_over = True
        game_over_text.enabled = True
        restart_text.enabled = True

    def restart(self):
        self.setup()

    def update(self):
        if self.game_over:
            return
        self.move_timer += time.dt
        if self.move_timer >= self.speed:
            self.move_timer = 0
            self.step()


# --- Build the scene ---

# Floor
floor = Entity(
    model='cube',
    position=Vec3(0, 0, 0),
    scale=Vec3(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    color=floor_color,
    shader=Entity.default_shader
)

# Grid lines (subtle)
for i in range(GRID_SIZE + 1):
    offset = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', position=Vec3(offset, 0.06, 0),
           scale=Vec3(0.02, 0.02, GRID_SIZE * CELL_SIZE), color=color.rgb(50, 100, 50))
    Entity(model='cube', position=Vec3(0, 0.06, offset),
           scale=Vec3(GRID_SIZE * CELL_SIZE, 0.02, 0.02), color=color.rgb(50, 100, 50))

# Walls
wall_height = 1.5
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    (Vec3(0, wall_height / 2, half + wall_thickness / 2), Vec3(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    (Vec3(0, wall_height / 2, -half - wall_thickness / 2), Vec3(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    (Vec3(half + wall_thickness / 2, wall_height / 2, 0), Vec3(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    (Vec3(-half - wall_thickness / 2, wall_height / 2, 0), Vec3(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
]

for pos, scale in walls:
    Entity(model='cube', position=pos, scale=scale, color=wall_color, shader=Entity.default_shader)

# Camera
Camera.position = Vec3(0, 22, -18)
Camera.rotation = Vec3(50, 0, 0)
Camera.fov = 50

# Lighting
DirectionalLight(position=Vec3(5, 20, -5), rotation=Vec3(50, -30, 0), shadows=True)
AmbientLight(color=color.rgb(60, 60, 80), intensity=0.5)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
game_over_text = Text(text='GAME OVER', origin=(-0.5, 0.5), position=(0, 0.05),
                      scale=3, color=color.red, font='VeraMono.ttf', enabled=False)
restart_text = Text(text='Press R to restart', origin=(-0.5, 0.5), position=(0, -0.1),
                    scale=1.5, color=color.yellow, font='VeraMono.ttf', enabled=False)

# Game instance
game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        game.change_direction('up')
    elif key in ('down arrow', 's'):
        game.change_direction('down')
    elif key in ('left arrow', 'a'):
        game.change_direction('left')
    elif key in ('right arrow', 'd'):
        game.change_direction('right')


def update():
    game.update()


app.run()
