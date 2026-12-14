from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

Direction = Vec3
UP = Vec3(0, 0, 1)
DOWN = Vec3(0, 0, -1)
LEFT = Vec3(-1, 0, 0)
RIGHT = Vec3(1, 0, 0)

OPPOSITE = {
    UP: DOWN,
    DOWN: UP,
    LEFT: RIGHT,
    RIGHT: LEFT
}

class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = []
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        self.snake.append((start_x, start_z))
        self.snake.append((start_x - 1, start_z))
        self.snake.append((start_x - 2, start_z))
        self.direction = RIGHT
        self.next_direction = RIGHT
        self.score = 0
        self.game_over = False
        self.speed = BASE_SPEED
        self.move_timer = 0.0
        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append((x, z))
        if free:
            self.food = random.choice(free)
        else:
            self.food = None
            self.game_over = True

    def set_direction(self, new_dir):
        if new_dir != OPPOSITE.get(self.direction):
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
        head = self.snake[-1]
        new_head = (head[0] + int(self.direction.x), head[1] + int(self.direction.z))

        # Wall collision
        if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
            self.game_over = True
            return

        # Self collision
        if new_head in self.snake:
            self.game_over = True
            return

        self.snake.append(new_head)

        if new_head == self.food:
            self.score += 1
            self.speed = min(MAX_SPEED, BASE_SPEED + self.score * SPEED_INCREMENT)
            self.spawn_food()
        else:
            self.snake.pop(0)


class SnakeSegment(Entity):
    def __init__(self, position, is_head=False):
        super().__init__(
            model='cube',
            position=position,
            scale=(0.9, 0.9, 0.9),
            color=color.lime if not is_head else color.green,
            shader=lit_with_shadows_shader,
            collider='box'
        )
        self.is_head = is_head


class FoodCube(Entity):
    def __init__(self, position):
        super().__init__(
            model='cube',
            position=position,
            scale=(0.8, 0.8, 0.8),
            color=color.red,
            shader=lit_with_shadows_shader,
            collider='box'
        )
        self.base_y = position[1]
        self.time = 0.0

    def update(self, dt):
        self.time += dt
        self.y = self.base_y + 0.3 + 0.15 * sin(self.time * 4)
        self.rotation_y += dt * 90


def grid_to_world(gx, gz):
    offset = GRID_SIZE / 2.0
    return Vec3(gx - offset + 0.5, 0.5, gz - offset + 0.5)


# Build floor
floor = Entity(
    model='cube',
    position=(0, 0, 0),
    scale=(GRID_SIZE, 0.1, GRID_SIZE),
    color=color.dark_gray,
    shader=lit_with_shadows_shader,
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

# Build walls
wall_color = color.rgb(80, 80, 80)
wall_height = 1.0
wall_thickness = 0.3
offset = GRID_SIZE / 2.0

walls = [
    Entity(model='cube', position=(0, wall_height/2, offset + wall_thickness/2), scale=(GRID_SIZE + wall_thickness*2, wall_height, wall_thickness), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(0, wall_height/2, -offset - wall_thickness/2), scale=(GRID_SIZE + wall_thickness*2, wall_height, wall_thickness), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(offset + wall_thickness/2, wall_height/2, 0), scale=(wall_thickness, wall_height, GRID_SIZE), color=wall_color, shader=lit_with_shadows_shader),
    Entity(model='cube', position=(-offset - wall_thickness/2, wall_height/2, 0), scale=(wall_thickness, wall_height, GRID_SIZE), color=wall_color, shader=lit_with_shadows_shader),
]

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = i - offset
    Entity(model='cube', position=(pos, 0.06, 0), scale=(0.02, 0.01, GRID_SIZE), color=color.rgb(60, 60, 60))
    Entity(model='cube', position=(0, 0.06, pos), scale=(GRID_SIZE, 0.01, 0.02), color=color.rgb(60, 60, 60))

# Camera
camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)

# Lighting
DirectionalLight(position=(5, 15, -5), rotation=(45, -30, 0), shadows=True)
AmbientLight(color=color.rgb(60, 60, 70), intensity=0.5)

# Game state
game = Game()
snake_entities = []
food_entity = None
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.3), anchor='center', scale=3, color=color.red)
restart_text = Text(text='', position=(0, 0.15), anchor='center', scale=1.5, color=color.yellow)


def rebuild_snake_visuals():
    global snake_entities
    for e in snake_entities:
        destroy(e)
    snake_entities = []
    for i, (gx, gz) in enumerate(game.snake):
        pos = grid_to_world(gx, gz)
        is_head = (i == len(game.snake) - 1)
        seg = SnakeSegment(pos, is_head)
        snake_entities.append(seg)


def rebuild_food_visual():
    global food_entity
    if food_entity:
        destroy(food_entity)
    if game.food:
        pos = grid_to_world(game.food[0], game.food[1])
        food_entity = FoodCube(pos)


def restart_game():
    global game
    game = Game()
    game_over_text.text = ''
    restart_text.text = ''
    rebuild_snake_visuals()
    rebuild_food_visual()


def input(key):
    if game.game_over:
        if key == 'r':
            restart_game()
        return

    if key in ('up arrow', 'w'):
        game.set_direction(UP)
    elif key in ('down arrow', 's'):
        game.set_direction(DOWN)
    elif key in ('left arrow', 'a'):
        game.set_direction(LEFT)
    elif key in ('right arrow', 'd'):
        game.set_direction(RIGHT)


def update():
    global food_entity
    prev_len = len(game.snake)
    prev_food = game.food
    prev_score = game.score
    prev_direction = game.direction

    game.update(time.dt)

    # Update score display
    score_text.text = f'Score: {game.score}'

    if game.game_over:
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        return

    # Rebuild snake if it changed
    if len(game.snake) != prev_len or game.direction != prev_direction:
        rebuild_snake_visuals()

    # Rebuild food if changed
    if game.food != prev_food or game.score != prev_score:
        rebuild_food_visual()


# Initial visual build
rebuild_snake_visuals()
rebuild_food_visual()

app.run()
