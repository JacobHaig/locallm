from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# --- Scene Setup ---
window.color = color.rgb(20, 20, 30)
camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0), direction=Vec3(0, -1, 0.5))
AmbientLight(intensity=0.4)

# --- Floor ---
floor = Entity(
    model='cube',
    scale=(GRID_SIZE, 0.1, GRID_SIZE),
    y=-0.05,
    color=color.rgb(40, 80, 40),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = i - HALF
    Entity(model='cube', scale=(GRID_SIZE, 0.02, 0.02), y=0.01, x=pos, color=color.rgb(60, 110, 60))
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE), y=0.01, z=pos, color=color.rgb(60, 110, 60))

# --- Walls ---
wall_color = color.rgb(100, 60, 30)
wall_h = 0.6
wall_t = 0.3
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), y=wall_h / 2, z=HALF, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), y=wall_h / 2, z=-HALF, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE), y=wall_h / 2, x=HALF, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE), y=wall_h / 2, x=-HALF, color=wall_color, shader=lit_with_shadows_shader)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.gray)
game_over_text = Text(text='', position=(0, 0), anchor='center', scale=3, color=color.red)
restart_text = Text(text='', position=(0, -0.12), anchor='center', scale=1.8, color=color.yellow)

# --- Game State ---
class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        # Clear old entities
        for e in list(self.snake_entities) + [self.food_entity]:
            if e:
                destroy(e)
        self.snake_entities = []

        mid = 0
        self.snake = [(mid, 0), (mid - 1, 0), (mid - 2, 0)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.base_speed = 0.22
        self.move_timer = 0
        self.speed_level = 1

        # Create snake body entities
        for i, (x, z) in enumerate(self.snake):
            c = color.lerp(color.rgb(0, 220, 0), color.rgb(0, 140, 0), i / max(len(self.snake) - 1, 1))
            e = Entity(
                model='cube',
                scale=(0.9, 0.9, 0.9),
                position=(x * CELL_SIZE, 0.45, z * CELL_SIZE),
                color=c,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        # Head marker (eyes)
        self.head_marker = Entity(parent=self.snake_entities[0], model='cube', scale=(0.5, 0.3, 0.5), y=0.5, color=color.rgb(255, 255, 100))

        game_over_text.text = ''
        restart_text.text = ''
        self.update_ui()
        self.spawn_food()

    def update_ui(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.speed_level}'

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(-HALF, HALF) for z in range(-HALF, HALF) if (x, z) not in occupied]
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        self.food_entity = Entity(
            model='cube',
            scale=(0.7, 0.7, 0.7),
            position=(self.food_pos[0] * CELL_SIZE, 0.45, self.food_pos[1] * CELL_SIZE),
            color=color.rgb(220, 30, 30),
            shader=lit_with_shadows_shader
        )
        self.food_entity.rotation_y = 45

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'

    def set_direction(self, d):
        opposite = (-self.direction[0], -self.direction[1])
        if d != opposite:
            self.next_direction = d

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        hx, hz = self.snake[0]
        nx = hx + self.direction[0]
        nz = hz + self.direction[1]

        # Wall collision
        if nx < -HALF or nx >= HALF or nz < -HALF or nz >= HALF:
            self.end_game()
            return

        # Self collision
        if (nx, nz) in self.snake:
            self.end_game()
            return

        # Move snake
        self.snake.insert(0, (nx, nz))

        # Check food
        ate = (nx, nz) == self.food_pos
        if not ate:
            self.snake.pop()

        # Rebuild entities
        self.rebuild_snake()

        if ate:
            self.score += 10
            self.speed_level = 1 + self.score // 50
            destroy(self.food_entity)
            self.spawn_food()
            self.update_ui()

    def rebuild_snake(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        n = len(self.snake)
        for i, (x, z) in enumerate(self.snake):
            t = i / max(n - 1, 1)
            c = color.lerp(color.rgb(0, 255, 50), color.rgb(0, 100, 0), t)
            e = Entity(
                model='cube',
                scale=(0.9, 0.9, 0.9),
                position=(x * CELL_SIZE, 0.45, z * CELL_SIZE),
                color=c,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        # Head decoration
        self.head_marker = Entity(parent=self.snake_entities[0], model='cube', scale=(0.5, 0.3, 0.5), y=0.5, color=color.rgb(255, 255, 100))

        # Rotate head to face direction
        dx, dz = self.direction
        if dx == 1:
            self.snake_entities[0].rotation_y = 90
        elif dx == -1:
            self.snake_entities[0].rotation_y = -90
        elif dz == 1:
            self.snake_entities[0].rotation_y = 0
        elif dz == -1:
            self.snake_entities[0].rotation_y = 180

    def get_speed(self):
        return max(0.07, self.base_speed - self.speed_level * 0.015)

    def update(self, dt):
        if self.game_over:
            return
        self.move_timer += dt
        if self.move_timer >= self.get_speed():
            self.move_timer = 0
            self.step()
        # Animate food
        if self.food_entity and not self.game_over:
            self.food_entity.rotation_y += 60 * dt
            self.food_entity.y = 0.45 + 0.15 * abs(sin(time.real_time * 3))


game = SnakeGame()


def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))
    elif key == 'r':
        game.reset()


def update(dt):
    game.update(dt)


app.run()
