from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

wall_color = color.rgb(80, 80, 80)
floor_color = color.rgb(34, 120, 34)
snake_head_color = color.rgb(255, 200, 0)
snake_body_color = color.rgb(50, 180, 50)
food_color = color.rgb(255, 50, 50)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=floor_color,
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

grid_line_color = color.rgb(28, 100, 28)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, 0, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, 0, pos), color=grid_line_color)

wall_height = 0.8
wall_thickness = 0.3
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
]

camera.position = (0, 22, 18)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 50

Direction = namedtuple('Direction', 'x z')
UP = Direction(0, -1)
DOWN = Direction(0, 1)
LEFT = Direction(-1, 0)
RIGHT = Direction(1, 0)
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

        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = RIGHT
        self.next_direction = RIGHT
        self.score = 0
        self.game_over = False
        self.speed = BASE_SPEED
        self.move_timer = 0.0
        self.grow_pending = 0

        self.create_snake_visuals()
        self.spawn_food()
        self.update_score_text()
        self.update_game_over_text()

    def create_snake_visuals(self):
        for i, (x, z) in enumerate(self.snake):
            if i == 0:
                e = Entity(
                    model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                    position=self.grid_to_world(x, z),
                    color=snake_head_color, shader=lit_with_shadows_shader,
                    collider='box'
                )
            else:
                e = Entity(
                    model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                    position=self.grid_to_world(x, z),
                    color=snake_body_color, shader=lit_with_shadows_shader,
                    collider='box'
                )
            self.snake_entities.append(e)

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return Vec3(wx, CELL_SIZE * 0.45, wz)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
        if not free:
            self.win()
            return
        fx, fz = random.choice(free)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=self.grid_to_world(fx, fz),
            color=food_color, shader=lit_with_shadows_shader,
            collider='box'
        )
        self.food_pos = (fx, fz)

    def set_direction(self, new_dir):
        if OPPOSITE.get(new_dir) != self.direction:
            self.next_direction = new_dir

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        interval = 1.0 / self.speed
        if self.move_timer < interval:
            return
        self.move_timer -= interval

        self.direction = self.next_direction
        hx, hz = self.snake[0]
        dx, dz = self.direction.x, self.direction.z
        nx, nz = hx + dx, hz + dz

        if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
            self.end_game()
            return

        if (nx, nz) in self.snake:
            self.end_game()
            return

        self.snake.insert(0, (nx, nz))

        ate = (nx == self.food_pos[0] and nz == self.food_pos[1])
        if ate:
            self.score += 1
            self.speed = min(MAX_SPEED, BASE_SPEED + self.score * SPEED_INCREMENT)
            self.update_score_text()
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_snake_visuals()

    def update_snake_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            i = len(self.snake_entities)
            e = Entity(
                model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                position=(0, -10, 0),
                color=snake_body_color, shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_entities.append(e)

        for i, e in enumerate(self.snake_entities):
            if i < len(self.snake):
                e.position = self.grid_to_world(*self.snake[i])
                e.color = snake_head_color if i == 0 else snake_body_color
                e.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9) if i == 0 else \
                          (CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85)
            else:
                e.position = Vec3(0, -10, 0)

    def end_game(self):
        self.game_over = True
        self.update_game_over_text()

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!\n\nScore: {}\n\nPress R to restart'.format(self.score)
        game_over_text.enabled = True

    def update_score_text(self):
        score_text.text = 'Score: {}'.format(self.score)

    def update_game_over_text(self):
        if self.game_over:
            game_over_text.text = 'GAME OVER\n\nScore: {}\n\nPress R to restart'.format(self.score)
            game_over_text.enabled = True
        else:
            game_over_text.enabled = False


score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=1.5,
    color=color.white,
    origin=(-0.5, 0.5)
)

game_over_text = Text(
    text='',
    position=(0, 0.05),
    scale=2,
    color=color.red,
    origin=(0, 0),
    enabled=False,
    background=True
)

game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        game.set_direction(UP)
    elif key in ('down arrow', 's'):
        game.set_direction(DOWN)
    elif key in ('left arrow', 'a'):
        game.set_direction(LEFT)
    elif key in ('right arrow', 'd'):
        game.set_direction(RIGHT)


def update(dt):
    game.update(dt)


app.run()
