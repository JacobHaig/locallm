from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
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
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(28, 100, 28),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
        position=(0, 0.01, pos),
        color=color.rgb(28, 100, 28),
        parent=grid_lines
    )

wall_thickness = 0.3
wall_height = 1.0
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
        color=color.rgb(100, 60, 30),
        shader=lit_with_shadows_shader,
        collider='box'
    )

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45, -1),
    scale=1.5,
    color=color.white,
    origin=(-0.5, 0.5)
)

game_over_text = Text(
    text='',
    position=(0, 0.1, -1),
    scale=2,
    color=color.red,
    origin=(0, 0),
    enabled=False
)

restart_text = Text(
    text='',
    position=(0, -0.1, -1),
    scale=1.2,
    color=color.yellow,
    origin=(0, 0),
    enabled=False
)

speed_text = Text(
    text='',
    position=(0.85, 0.45, -1),
    scale=1.0,
    color=color.orange,
    origin=(0.5, 0.5)
)


class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        self.game_over = False
        self.score = 0
        self.speed = INITIAL_SPEED
        self.move_timer = 0
        self.move_interval = 1.0 / self.speed

        self.snake_entities = []
        self.snake_body = []

        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        self.snake_body = [
            (start_x, start_y),
            (start_x - 1, start_y),
            (start_x - 2, start_y),
        ]

        self.direction = (1, 0)
        self.next_direction = (1, 0)

        for entity in self.snake_entities:
            destroy(entity)
        self.snake_entities = []

        for i, (x, y) in enumerate(self.snake_body):
            world_pos = self.grid_to_world(x, y)
            if i == 0:
                e = Entity(
                    model='cube',
                    scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                    position=world_pos,
                    color=color.rgb(0, 200, 50),
                    shader=lit_with_shadows_shader
                )
            else:
                e = Entity(
                    model='cube',
                    scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
                    position=world_pos,
                    color=color.rgb(0, 160, 40),
                    shader=lit_with_shadows_shader
                )
            self.snake_entities.append(e)

        self.food = None
        self.spawn_food()

        score_text.text = 'Score: 0'
        speed_text.text = f'Speed: {self.speed:.1f}'
        game_over_text.enabled = False
        restart_text.enabled = False

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (wx, CELL_SIZE * 0.35, wz)

    def spawn_food(self):
        occupied = set(self.snake_body)
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free_cells.append((x, y))

        if not free_cells:
            self.end_game()
            return

        cell = random.choice(free_cells)
        world_pos = self.grid_to_world(cell[0], cell[1])
        world_pos = (world_pos[0], CELL_SIZE * 0.4, world_pos[2])

        if self.food:
            destroy(self.food)

        self.food = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=world_pos,
            color=color.rgb(220, 30, 30),
            shader=lit_with_shadows_shader
        )
        self.food_cell = cell

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.text = 'Press R to restart'
        restart_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        if self.move_timer >= self.move_interval:
            self.move_timer = 0
            self.step()

        if self.food:
            self.food.rotation_y += time.time() * 90 % 360
            self.food.y = CELL_SIZE * 0.4 + sin(time.time() * 3) * 0.15

    def step(self):
        self.direction = self.next_direction

        head_x, head_y = self.snake_body[0]
        dx, dy = self.direction
        new_x = head_x + dx
        new_y = head_y + dy

        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.end_game()
            return

        new_head = (new_x, new_y)

        if new_head in self.snake_body:
            self.end_game()
            return

        self.snake_body.insert(0, new_head)

        ate = False
        if new_head == self.food_cell:
            self.score += 10
            ate = True
            score_text.text = f'Score: {self.score}'
            self.speed = min(self.speed + SPEED_INCREMENT, MAX_SPEED)
            self.move_interval = 1.0 / self.speed
            speed_text.text = f'Speed: {self.speed:.1f}'

        if not ate:
            tail = self.snake_body.pop()
        else:
            self.spawn_food()

        for i, entity in enumerate(self.snake_entities):
            if i < len(self.snake_body):
                entity.position = self.grid_to_world(*self.snake_body[i])

        while len(self.snake_entities) < len(self.snake_body):
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
                position=self.grid_to_world(*self.snake_body[len(self.snake_entities)]),
                color=color.rgb(0, 160, 40),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        if len(self.snake_entities) > 0:
            self.snake_entities[0].position = self.grid_to_world(*self.snake_body[0])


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
    game.update(time.dt)


app.run()
