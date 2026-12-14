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

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.5)

floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.01, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_cull=False
)

grid_line_parent = Entity()
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        model='cube',
        position=(pos, 0.01, 0),
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        color=color.rgb(50, 120, 50),
        parent=grid_line_parent
    )
    Entity(
        model='cube',
        position=(0, 0.01, pos),
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        color=color.rgb(50, 120, 50),
        parent=grid_line_parent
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

for pos, scale in wall_positions:
    Entity(
        model='cube',
        position=pos,
        scale=scale,
        color=color.rgb(100, 60, 30),
        shader=lit_with_shadows_shader,
        collider='box'
    )

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=1.5,
    color=color.white,
    background=True
)

game_over_text = Text(
    text='',
    position=(0, 0.1),
    scale=2,
    color=color.red,
    origin=(0, 0),
    background=True
)

restart_text = Text(
    text='',
    position=(0, -0.1),
    scale=1.2,
    color=color.yellow,
    origin=(0, 0),
    background=True
)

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

        self.snake = [(0, 0), (0, -1), (0, -2)]
        self.direction = (0, 1)
        self.next_direction = (0, 1)
        self.score = 0
        self.speed = INITIAL_SPEED
        self.game_over = False
        self.move_timer = 0.0
        self.occupied = set(self.snake)

        for i, (x, z) in enumerate(self.snake):
            wx, wz = self.grid_to_world(x, z)
            shade = max(0.4, 1.0 - i * 0.03)
            e = Entity(
                model='cube',
                position=(wx, 0.5, wz),
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=color.lerp(color.green, color.dark_green, min(i / 10.0, 1.0)),
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_entities.append(e)

        self.spawn_food()
        score_text.text = 'Score: 0'
        game_over_text.text = ''
        restart_text.text = ''

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        return wx, wz

    def spawn_food(self):
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in self.occupied:
                    free.append((x, z))
        if not free:
            self.win()
            return
        pos = random.choice(free)
        wx, wz = self.grid_to_world(pos[0], pos[1])
        self.food_entity = Entity(
            model='cube',
            position=(wx, 0.5, wz),
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            color=color.red,
            shader=lit_with_shadows_shader
        )
        self.food_pos = pos

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        restart_text.text = 'Press R to restart'

    def change_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def update(self, dt):
        if self.game_over:
            return

        if self.food_entity:
            self.food_entity.rotation_y += time.time() * 90 % 360
            self.food_entity.y = 0.5 + 0.1 * sin(time.time() * 3)

        self.move_timer += dt
        interval = 1.0 / self.speed

        if self.move_timer >= interval:
            self.move_timer -= interval
            self.step()

    def step(self):
        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_z) in self.occupied:
            self.end_game()
            return

        self.snake.insert(0, (new_x, new_z))
        self.occupied.add((new_x, new_z))

        ate = False
        if (new_x, new_z) == self.food_pos:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = min(self.speed + SPEED_INCREMENT, MAX_SPEED)
            destroy(self.food_entity)
            self.food_entity = None
            self.spawn_food()
            ate = True

        if not ate:
            removed = self.snake.pop()
            self.occupied.discard(removed)

        while len(self.snake_entities) < len(self.snake):
            idx = len(self.snake_entities)
            shade = max(0.4, 1.0 - idx * 0.03)
            e = Entity(
                model='cube',
                position=(0, -10, 0),
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                color=color.lerp(color.green, color.dark_green, min(idx / 10.0, 1.0)),
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_entities.append(e)

        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gz)
            e = self.snake_entities[i]
            e.x = wx
            e.y = 0.5
            e.z = wz
            if i == 0:
                e.color = color.lerp(color.green, color.lime, 0.5)
                e.scale = (CELL_SIZE * 0.95, CELL_SIZE * 0.95, CELL_SIZE * 0.95)
            else:
                e.color = color.lerp(color.green, color.dark_green, min(i / 15.0, 1.0))
                e.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'

game = SnakeGame()

def input(key):
    if key in ('up arrow', 'w'):
        game.change_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.change_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.change_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.change_direction((1, 0))
    elif key == 'r':
        game.reset()

def update(dt):
    game.update(dt)

app.run()
