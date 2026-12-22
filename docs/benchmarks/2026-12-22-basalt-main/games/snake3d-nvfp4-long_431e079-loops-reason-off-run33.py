from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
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

Direction = Entity(parent=camera, ui=True, position=(-0.85, 0.45), text='Direction: RIGHT', scale=1.2, color=color.white)
Score = Entity(parent=camera, ui=True, position=(-0.85, 0.35), text='Score: 0', scale=1.2, color=color.white)
Speed_display = Entity(parent=camera, ui=True, position=(-0.85, 0.25), text='Speed: 5.0', scale=1.2, color=color.white)
GameOver_text = Entity(parent=camera, ui=True, position=(0, 0), text='', scale=2, color=color.red, origin=(0, 0))
Restart_text = Entity(parent=camera, ui=True, position=(0, -0.15), text='', scale=1.2, color=color.yellow, origin=(0, 0))

floor = Entity(
    model='cube',
    position=(0, -0.5, 0),
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader,
    receiver=True
)

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    h_line = Entity(
        model='cube',
        position=(0, 0.01, pos),
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.05),
        color=color.rgb(50, 150, 50)
    )
    v_line = Entity(
        model='cube',
        position=(pos, 0.01, 0),
        scale=(0.05, 0.02, GRID_SIZE * CELL_SIZE),
        color=color.rgb(50, 150, 50)
    )

wall_thickness = 0.5
wall_height = 1.5
half = GRID_SIZE * CELL_SIZE / 2

wall_n = Entity(model='cube', position=(0, wall_height / 2 - 0.5, half + wall_thickness / 2), scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness), color=color.rgb(100, 100, 100), shader=lit_with_shadows_shader, collider='box')
wall_s = Entity(model='cube', position=(0, wall_height / 2 - 0.5, -half - wall_thickness / 2), scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness), color=color.rgb(100, 100, 100), shader=lit_with_shadows_shader, collider='box')
wall_e = Entity(model='cube', position=(half + wall_thickness / 2, wall_height / 2 - 0.5, 0), scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE), color=color.rgb(100, 100, 100), shader=lit_with_shadows_shader, collider='box')
wall_w = Entity(model='cube', position=(-half - wall_thickness / 2, wall_height / 2 - 0.5, 0), scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE), color=color.rgb(100, 100, 100), shader=lit_with_shadows_shader, collider='box')

Direction_light = DirectionalLight()
Direction_light.rotation = (45, -30, 0)
Direction_light.shadow = True

Ambient_light = Entity()


class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.game_over = False
        self.score = 0
        self.speed = INITIAL_SPEED
        self.move_timer = 0

        mid = GRID_SIZE // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]

        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.direction_name = 'RIGHT'

        self.snake_entities = []
        for i, (x, z) in enumerate(self.snake):
            if i == 0:
                col = color.rgb(0, 200, 0)
                scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
            else:
                col = color.rgb(0, 160, 0)
                scale = (CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8)
            e = Entity(
                model='cube',
                position=self.grid_to_world(x, z),
                scale=scale,
                color=col,
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_entities.append(e)

        self.food = None
        self.food_entity = None
        self.spawn_food()

        GameOver_text.text = ''
        Restart_text.text = ''
        self.update_ui()

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        return (wx, 0, wz)

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append((x, z))
        if free:
            self.food = random.choice(free)
            if self.food_entity:
                destroy(self.food_entity)
            self.food_entity = Entity(
                model='cube',
                position=self.grid_to_world(*self.food),
                scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                color=color.red,
                shader=lit_with_shadows_shader
            )
            self.food_entity.rotation_y = 0

    def update_ui(self):
        Score.text = f'Score: {self.score}'
        Direction.text = f'Direction: {self.direction_name}'
        Speed_display.text = f'Speed: {self.speed:.1f}'

    def set_direction(self, new_dir, name):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir
            self.direction_name = name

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

        if new_head in self.snake[1:]:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food:
            self.score += 1
            self.speed = min(MAX_SPEED, INITIAL_SPEED + self.score * SPEED_INCREMENT)
            self.spawn_food()
        else:
            old = self.snake.pop()
            if len(self.snake_entities) > len(self.snake):
                destroy(self.snake_entities.pop())

        while len(self.snake_entities) < len(self.snake):
            e = Entity(
                model='cube',
                position=(0, 0, 0),
                scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                color=color.rgb(0, 160, 0),
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_entities.append(e)

        for i, (gx, gz) in enumerate(self.snake):
            self.snake_entities[i].position = self.grid_to_world(gx, gz)
            if i == 0:
                self.snake_entities[i].color = color.rgb(0, 200, 0)
                self.snake_entities[i].scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
            else:
                self.snake_entities[i].color = color.rgb(0, 160, 0)
                self.snake_entities[i].scale = (CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8)

        self.update_ui()

    def end_game(self):
        self.game_over = True
        GameOver_text.text = 'GAME OVER'
        Restart_text.text = 'Press R to restart'
        for e in self.snake_entities:
            e.color = color.rgb(150, 0, 0)


game = SnakeGame()


def update():
    if game.game_over:
        return

    game.move_timer += time.dt
    interval = 1.0 / game.speed
    while game.move_timer >= interval:
        game.move_timer -= interval
        game.step()

    if game.food_entity:
        game.food_entity.rotation_y += time.dt * 90
        game.food_entity.y = 0.1 + abs(sin(time.time() * 3)) * 0.3


def input(key):
    if game.game_over:
        if key == 'r':
            for e in game.snake_entities:
                destroy(e)
            if game.food_entity:
                destroy(game.food_entity)
            game.reset()
        return

    if key in ('up arrow', 'w'):
        game.set_direction((0, 1), 'UP')
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1), 'DOWN')
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0), 'LEFT')
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0), 'RIGHT')


app.run()
