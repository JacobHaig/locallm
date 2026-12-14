from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 50

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.3), intensity=1)

floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.01, 0),
    color=color.color(30, 60, 0.4),
    shader=lit_with_shadows_shader,
    double_sided=True
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        position=(pos, 0.01, 0),
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        color=color.color(0, 0, 0.7),
        parent=grid_lines
    )
    Entity(
        model='cube',
        position=(0, 0.01, pos),
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        color=color.color(0, 0, 0.7),
        parent=grid_lines
    )

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

wall_positions = [
    ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
    ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
    ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
]

for pos, scl in wall_positions:
    Entity(
        model='cube',
        position=pos,
        scale=scl,
        color=color.color(200, 70, 0.3),
        shader=lit_with_shadows_shader,
        collider='box'
    )

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    origin=(-0.5, 0.5),
    scale=1.5,
    color=color.white
)

game_over_text = Text(
    text='',
    position=(0, 0.1),
    origin=(0.5, 0.5),
    scale=2.5,
    color=color.red,
    visible=False
)

restart_text = Text(
    text='',
    position=(0, -0.1),
    origin=(0.5, 0.5),
    scale=1.5,
    color=color.yellow,
    visible=False
)

controls_text = Text(
    text='Arrow Keys / WASD to move',
    position=(-0.85, -0.45),
    origin=(-0.5, -0.5),
    scale=1.0,
    color=color.color(0, 0, 0.7)
)


class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.restart()

    def grid_to_world(self, gx, gz):
        x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (x, 0.4, z)

    def restart(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()

        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.game_over = False
        self.score = 0
        self.speed = BASE_SPEED
        self.move_timer = 0.0

        mid = GRID_SIZE // 2
        self.snake = [(mid, mid), (mid, mid + 1), (mid, mid + 2)]
        self.direction = (0, -1)
        self.next_direction = (0, -1)
        self.grow_pending = 0

        for i, (gx, gz) in enumerate(self.snake):
            shade = 0.6 - i * 0.02
            e = Entity(
                model='cube',
                position=self.grid_to_world(gx, gz),
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
                color=color.lerp(color.green, color.dark_green, i / max(len(self.snake), 1)),
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_entities.append(e)

        score_text.text = 'Score: 0'
        game_over_text.visible = False
        restart_text.visible = False

        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append((x, z))
        if not free:
            self.win()
            return
        pos = random.choice(free)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            position=self.grid_to_world(pos[0], pos[1]),
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            color=color.red,
            shader=lit_with_shadows_shader,
            y=0.5
        )
        self.food_pos = pos

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        game_over_text.color = color.gold
        game_over_text.visible = True
        restart_text.text = 'Press R to restart'
        restart_text.visible = True

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def update_snake_visuals(self):
        for i, e in enumerate(self.snake_entities):
            if i < len(self.snake):
                gx, gz = self.snake[i]
                e.position = self.grid_to_world(gx, gz)
                t = i / max(len(self.snake) - 1, 1)
                e.color = color.lerp(color.green, color.dark_green, t)

    def add_segment(self):
        last = self.snake[-1]
        e = Entity(
            model='cube',
            position=self.grid_to_world(last[0], last[1]),
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.8, CELL_SIZE * 0.9),
            color=color.dark_green,
            shader=lit_with_shadows_shader,
            collider='box'
        )
        self.snake_entities.append(e)

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
                new_head[1] < 0 or new_head[1] >= GRID_SIZE):
            self.trigger_game_over()
            return

        body_to_check = self.snake[:-1] if self.grow_pending <= 0 else self.snake
        if new_head in body_to_check:
            self.trigger_game_over()
            return

        self.snake.insert(0, new_head)

        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            old = self.snake.pop()

        if new_head == self.food_pos:
            self.score += 1
            self.grow_pending += 1
            self.add_segment()
            score_text.text = f'Score: {self.score}'
            self.speed = min(BASE_SPEED + self.score * SPEED_INCREMENT, MAX_SPEED)
            self.spawn_food()

        self.update_snake_visuals()

        if self.food_entity:
            self.food_entity.y = 0.5 + sin(time.real_time * 3) * 0.15
            self.food_entity.rotation_y += time.dt * 90

    def trigger_game_over(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.color = color.red
        game_over_text.visible = True
        restart_text.text = 'Press R to restart'
        restart_text.visible = True
        for e in self.snake_entities:
            e.color = color.red


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))


def update():
    if game.game_over:
        return
    game.move_timer += time.dt
    interval = 1.0 / game.speed
    while game.move_timer >= interval:
        game.move_timer -= interval
        game.step()


app.run()
