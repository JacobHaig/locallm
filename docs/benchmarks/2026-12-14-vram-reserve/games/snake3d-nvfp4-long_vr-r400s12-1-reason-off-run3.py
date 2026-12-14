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
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, 30, 0))
AmbientLight(intensity=0.5)

board = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.2, GRID_SIZE * CELL_SIZE),
    position=(0, -0.1, 0),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader,
    receive_cullback=True
)

wall_thickness = 0.3
wall_height = 1.0
wall_color = color.rgb(100, 60, 30)

wall_north = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
    position=(0, wall_height / 2, GRID_SIZE * CELL_SIZE / 2 + wall_thickness / 2),
    color=wall_color,
    shader=lit_with_shadows_shader
)
wall_south = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
    position=(0, wall_height / 2, -GRID_SIZE * CELL_SIZE / 2 - wall_thickness / 2),
    color=wall_color,
    shader=lit_with_shadows_shader
)
wall_east = Entity(
    model='cube',
    scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
    position=(GRID_SIZE * CELL_SIZE / 2 + wall_thickness / 2, wall_height / 2, 0),
    color=wall_color,
    shader=lit_with_shadows_shader
)
wall_west = Entity(
    model='cube',
    scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
    position=(-GRID_SIZE * CELL_SIZE / 2 - wall_thickness / 2, wall_height / 2, 0),
    color=wall_color,
    shader=lit_with_shadows_shader
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    line_h = Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 140, 50)
    )
    line_v = Entity(
        model='cube',
        scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 140, 50)
    )


def grid_to_world(gx, gz):
    x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    z = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (x, 0.5, z)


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
            self.food_entity = None
        if self.score_text:
            destroy(self.score_text)
        if self.game_over_text:
            destroy(self.game_over_text)
        if self.restart_text:
            destroy(self.restart_text)

        self.snake = []
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        self.snake.append((start_x, start_z))
        self.snake.append((start_x - 1, start_z))
        self.snake.append((start_x - 2, start_z))

        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.speed = BASE_SPEED
        self.move_timer = 0.0

        for i, (gx, gz) in enumerate(self.snake):
            shade = 1.0 - i * 0.03
            c = color.rgb(int(50 * shade), int(200 * shade), int(50 * shade))
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=grid_to_world(gx, gz),
                color=c,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        self.spawn_food()
        self.update_score_display()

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

        self.food_pos = random.choice(free_cells)
        if self.food_entity:
            destroy(self.food_entity)

        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=grid_to_world(*self.food_pos),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        self.food_entity.y = 0.5
        self.food_anim_timer = 0.0

    def update_score_display(self):
        if self.score_text:
            destroy(self.score_text)
        self.score_text = Text(
            text=f'Score: {self.score}',
            position=(-0.85, 0.45),
            scale=2,
            color=color.white
        )

    def end_game(self):
        self.game_over = True
        self.game_over_text = Text(
            text='GAME OVER',
            position=(0, 0.1),
            origin=(0, 0),
            scale=4,
            color=color.red
        )
        self.restart_text = Text(
            text='Press R to restart',
            position=(0, -0.1),
            origin=(0, 0),
            scale=2,
            color=color.yellow
        )

    def change_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_head = (head_x + dx, head_z + dz)

        nx, nz = new_head
        if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
            self.end_game()
            return

        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_pos:
            self.score += 1
            self.speed = min(BASE_SPEED + self.score * SPEED_INCREMENT, MAX_SPEED)
            self.update_score_display()
            self.spawn_food()
        else:
            self.snake.pop()

        while len(self.snake_entities) < len(self.snake):
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(0, -10, 0),
                color=color.green,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        for i, (gx, gz) in enumerate(self.snake):
            e = self.snake_entities[i]
            e.position = grid_to_world(gx, gz)
            shade = max(0.3, 1.0 - i * 0.02)
            if i == 0:
                e.color = color.rgb(int(30 * shade), int(220 * shade), int(30 * shade))
            else:
                e.color = color.rgb(int(50 * shade), int(180 * shade), int(50 * shade))

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        interval = 1.0 / self.speed

        while self.move_timer >= interval:
            self.move_timer -= interval
            self.step()

        if self.food_entity and not self.game_over:
            self.food_anim_timer += dt
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = 0.5 + 0.15 * abs(sin(time.time() * 3))


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        game.change_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.change_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.change_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.change_direction((1, 0))


def update():
    game.update(time.dt)


app.run()
