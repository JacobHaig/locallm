from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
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

def grid_to_world(x, z):
    return Vec3((x - GRID_SIZE / 2 + 0.5) * CELL_SIZE, 0.5, (z - GRID_SIZE / 2 + 0.5) * CELL_SIZE)

def create_board():
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
        position=(0, 0, 0),
        color=color.rgb(34, 85, 34),
        shader=lit_with_shadows_shader,
        receive_shadow=True
    )
    for i in range(GRID_SIZE + 1):
        pos = (i - GRID_SIZE / 2) * CELL_SIZE
        Entity(
            model='cube',
            scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
            position=(pos, 0.01, 0),
            color=color.rgb(50, 120, 50)
        )
        Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
            position=(0, 0.01, pos),
            color=color.rgb(50, 120, 50)
        )
    wall_color = color.rgb(80, 80, 80)
    wall_h = 0.5
    half = GRID_SIZE * CELL_SIZE / 2
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2), position=(0, wall_h / 2, half + 0.1), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_h, 0.2), position=(0, wall_h / 2, -half - 0.1), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4), position=(half + 0.1, wall_h / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE * CELL_SIZE + 0.4), position=(-half - 0.1, wall_h / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

def create_checkerboard():
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x + z) % 2 == 0:
                w = grid_to_world(x, z)
                Entity(
                    model='cube',
                    scale=(CELL_SIZE * 0.98, 0.05, CELL_SIZE * 0.98),
                    position=(w.x, 0.06, w.z),
                    color=color.rgb(40, 100, 40)
                )

class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.score_text = None
        self.game_over_text = None
        self.restart_text = None
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
        if self.game_over_text:
            destroy(self.game_over_text)
        if self.restart_text:
            destroy(self.restart_text)
        self.game_over_text = None
        self.restart_text = None

        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = UP
        self.next_direction = UP
        self.score = 0
        self.speed = INITIAL_SPEED
        self.game_over = False
        self.move_timer = 0.0

        head_pos = grid_to_world(self.snake[0][0], self.snake[0][1])
        head = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=head_pos,
            color=color.rgb(0, 200, 0),
            shader=lit_with_shadows_shader,
            cast_shadow=True
        )
        self.snake_entities.append(head)

        body_pos = grid_to_world(self.snake[0][0], self.snake[0][1] - 1)
        body = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
            position=body_pos,
            color=color.rgb(0, 160, 0),
            shader=lit_with_shadows_shader,
            cast_shadow=True
        )
        self.snake_entities.append(body)
        self.snake.insert(1, (self.snake[0][0], self.snake[0][1] - 1))

        self.spawn_food()
        self.update_score_display()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
        if not free:
            self.win()
            return
        fx, fz = random.choice(free)
        w = grid_to_world(fx, fz)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(w.x, 0.6, w.z),
            color=color.rgb(220, 30, 30),
            shader=lit_with_shadows_shader,
            cast_shadow=True
        )
        self.food_entity.rotation_y = 45

    def update_score_display(self):
        if self.score_text:
            destroy(self.score_text)
        self.score_text = Text(
            text=f'Score: {self.score}',
            position=(-0.85, 0.45),
            scale=1.5,
            color=color.white
        )

    def show_game_over(self):
        self.game_over_text = Text(
            text='GAME OVER',
            position=(0, 0.1),
            scale=3,
            color=color.red,
            origin=(0, 0),
            anchor_v='center'
        )
        self.restart_text = Text(
            text='Press R to restart',
            position=(0, -0.1),
            scale=1.5,
            color=color.white,
            origin=(0, 0),
            anchor_v='center'
        )

    def win(self):
        self.game_over = True
        self.game_over_text = Text(
            text='YOU WIN!',
            position=(0, 0.1),
            scale=3,
            color=color.gold,
            origin=(0, 0),
            anchor_v='center'
        )
        self.restart_text = Text(
            text='Press R to restart',
            position=(0, -0.1),
            scale=1.5,
            color=color.white,
            origin=(0, 0),
            anchor_v='center'
        )

    def update(self, time_elapsed):
        if self.game_over:
            return

        self.move_timer += time_elapsed
        interval = 1.0 / self.speed

        if self.move_timer >= interval:
            self.move_timer -= interval
            self.step()

        if self.food_entity:
            self.food_entity.rotation_y += 90 * time_elapsed
            self.food_entity.y = 0.6 + 0.15 * abs(sin(time.time() * 3))

    def step(self):
        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, dz = int(self.direction.x), int(self.direction.z)
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.game_over = True
            self.show_game_over()
            return

        new_pos = (new_x, new_z)
        if new_pos in self.snake[1:]:
            self.game_over = True
            self.show_game_over()
            return

        self.snake.insert(0, new_pos)

        ate = False
        if self.food_entity:
            fw = self.food_entity.position
            nw = grid_to_world(new_x, new_z)
            if abs(fw.x - nw.x) < 0.1 and abs(fw.z - nw.z) < 0.1:
                ate = True

        if ate:
            self.score += 1
            self.speed = min(self.speed + SPEED_INCREMENT, MAX_SPEED)
            destroy(self.food_entity)
            self.food_entity = None
            self.spawn_food()
            self.update_score_display()
            new_body_pos = grid_to_world(self.snake[-1][0], self.snake[-1][1])
            body = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                position=new_body_pos,
                color=color.rgb(0, 160, 0),
                shader=lit_with_shadows_shader,
                cast_shadow=True
            )
            self.snake_entities.append(body)
        else:
            self.snake.pop()

        for i, (sx, sz) in enumerate(self.snake):
            w = grid_to_world(sx, sz)
            if i == 0:
                self.snake_entities[i].position = w
                self.snake_entities[i].color = color.rgb(0, 220, 0)
            else:
                self.snake_entities[i].position = w
                brightness = max(100, 180 - i * 3)
                self.snake_entities[i].color = color.rgb(0, brightness, 0)

    def set_direction(self, new_dir):
        if new_dir != OPPOSITE.get(self.direction):
            self.next_direction = new_dir

game = SnakeGame()

create_board()
create_checkerboard()

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(
    position=(10, 20, -10),
    rotation=(50, -30, 0),
    shadows=True
)
AmbientLight(color=color.rgb(100, 100, 120), intensity=0.5)

def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction(UP)
    elif key in ('down arrow', 's'):
        game.set_direction(DOWN)
    elif key in ('left arrow', 'a'):
        game.set_direction(LEFT)
    elif key in ('right arrow', 'd'):
        game.set_direction(RIGHT)
    elif key == 'r':
        game.reset()

def update():
    game.update(time.dt)

app.run()
