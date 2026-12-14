from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# --- Scene Setup ---
window.title = '3D Snake'
window.borderless = False
window.color = color.rgb(20, 20, 40)
scene.background.color = color.rgb(20, 20, 40)

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

# --- Lighting ---
DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

# --- Ground / Board ---
ground = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = (i - HALF) * CELL_SIZE
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
           position=(0, 0.01, pos), color=color.rgb(50, 120, 50))
    Entity(model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(50, 120, 50))

# Walls
wall_color = color.rgb(100, 60, 30)
wall_h = 0.5
wall_t = 0.3
for x, y, sx, sz in [
    (0, HALF * CELL_SIZE + wall_t / 2, GRID_SIZE * CELL_SIZE + wall_t * 2, wall_t),
    (0, -HALF * CELL_SIZE - wall_t / 2, GRID_SIZE * CELL_SIZE + wall_t * 2, wall_t),
    (HALF * CELL_SIZE + wall_t / 2, 0, wall_t, GRID_SIZE * CELL_SIZE),
    (-HALF * CELL_SIZE - wall_t / 2, 0, wall_t, GRID_SIZE * CELL_SIZE),
]:
    Entity(model='cube', scale=(sx, wall_h, sz), position=(x, wall_h / 2, y),
           color=wall_color, shader=lit_with_shadows_shader, collider='box')

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.gray)
game_over_text = Text(text='', position=(0, 0.05), scale=4, color=color.red,
                      origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2,
                    color=color.yellow, origin=(0, 0), enabled=False)

# --- Game State ---
class SnakeGame:
    def __init__(self):
        self.snake = []
        self.direction = (0, 1)  # (dx, dz)
        self.next_direction = (0, 1)
        self.food = None
        self.food_entity = None
        self.score = 0
        self.game_over = False
        self.base_speed = 0.2
        self.move_timer = 0
        self.snake_entities = []
        self.init()

    def init(self):
        self.snake = [(0, 0), (0, -1), (0, -2)]
        self.direction = (0, 1)
        self.next_direction = (0, 1)
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.base_speed = 0.2

        # Clear old entities
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        # Create snake visuals
        for i, (x, z) in enumerate(self.snake):
            c = color.lerp(color.rgb(0, 200, 0), color.rgb(0, 120, 0), i / max(len(self.snake) - 1, 1))
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=self.grid_to_world(x, z),
                color=c if i == 0 else color.rgb(0, 180, 0),
                shader=lit_with_shadows_shader,
                collider='box'
            )
            if i == 0:
                e.color = color.rgb(50, 255, 50)
            self.snake_entities.append(e)

        self.spawn_food()
        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1'
        game_over_text.enabled = False
        restart_text.enabled = False

    def grid_to_world(self, gx, gz):
        return (gx * CELL_SIZE, CELL_SIZE * 0.45, gz * CELL_SIZE)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(-HALF, HALF) for z in range(-HALF, HALF)
                if (x, z) not in occupied]
        if not free:
            self.win()
            return
        self.food = random.choice(free)
        if self.food_entity:
            self.food_entity.position = self.grid_to_world(*self.food)
        else:
            self.food_entity = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                position=self.grid_to_world(*self.food),
                color=color.rgb(255, 50, 50),
                shader=lit_with_shadows_shader,
                rotation=(0, 45, 0)
            )

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        game_over_text.color = color.gold
        game_over_text.enabled = True
        restart_text.enabled = True

    def get_speed(self):
        return max(0.06, self.base_speed - self.score * 0.008)

    def update(self, dt):
        if self.game_over:
            return

        # Animate food
        if self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = CELL_SIZE * 0.45 + 0.15 * abs(sin(time.real_time * 3))

        self.move_timer += dt
        if self.move_timer < self.get_speed():
            return
        self.move_timer = 0

        self.direction = self.next_direction
        dx, dz = self.direction
        head_x, head_z = self.snake[0]
        new_head = (head_x + dx, head_z + dz)

        # Wall collision
        if (new_head[0] < -HALF or new_head[0] >= HALF or
                new_head[1] < -HALF or new_head[1] >= HALF):
            self.die()
            return

        # Self collision
        if new_head in self.snake:
            self.die()
            return

        # Move snake
        self.snake.insert(0, new_head)

        # Check food
        if new_head == self.food:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            speed_text.text = f'Speed: {1 + self.score // 3}'
            self.spawn_food()
            # Grow: add new segment entity
            idx = len(self.snake) - 1
            c = color.rgb(0, 180, 0)
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=self.grid_to_world(*self.snake[-1]),
                color=c,
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_entities.append(e)
        else:
            self.snake.pop()

        # Update visuals
        for i, e in enumerate(self.snake_entities):
            if i < len(self.snake):
                e.position = self.grid_to_world(*self.snake[i])
                if i == 0:
                    e.color = color.rgb(50, 255, 50)
                else:
                    t = i / max(len(self.snake) - 1, 1)
                    e.color = color.lerp(color.rgb(0, 200, 0), color.rgb(0, 100, 0), t)

    def die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.color = color.red
        game_over_text.enabled = True
        restart_text.enabled = True

    def restart(self):
        self.init()

game = SnakeGame()

# --- Input ---
def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        if game.direction != (0, -1):
            game.next_direction = (0, 1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, 1):
            game.next_direction = (0, -1)
    elif key in ('left arrow', 'a'):
        if game.direction != (1, 0):
            game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (-1, 0):
            game.next_direction = (1, 0)

def update():
    game.update(time.dt)

app.run()
