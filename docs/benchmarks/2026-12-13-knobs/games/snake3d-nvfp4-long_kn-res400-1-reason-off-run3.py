from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# --- Scene Setup ---
window.color = color.rgb(20, 20, 30)
editor_camera = EditorCamera()
editor_camera.active = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
camera.fov = 50

# --- Lighting ---
DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0), color=color.rgb(255, 240, 220))
AmbientLight(color=color.rgb(60, 60, 80), intensity=0.5)

# --- Board ---
board = Entity(
    model='cube',
    scale=(GRID_SIZE, 0.2, GRID_SIZE),
    y=-0.1,
    color=color.rgb(30, 80, 50),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = i - HALF
    Entity(model='cube', scale=(GRID_SIZE, 0.01, 0.02), y=0.01, x=pos, color=color.rgb(50, 120, 70))
    Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE), y=0.01, z=pos, color=color.rgb(50, 120, 70))

# Walls
wall_color = color.rgb(80, 80, 100)
wall_h = 0.6
Entity(model='cube', scale=(GRID_SIZE + 0.4, wall_h, 0.2), y=wall_h / 2, z=HALF, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE + 0.4, wall_h, 0.2), y=wall_h / 2, z=-HALF, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE + 0.4), y=wall_h / 2, x=HALF, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE + 0.4), y=wall_h / 2, x=-HALF, color=wall_color, shader=lit_with_shadows_shader)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, font='Consolas')
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.gray, font='Consolas')
game_over_text = Text(text='', position=(0, 0), anchor='center', scale=3, color=color.red, font='Consolas')
restart_text = Text(text='', position=(0, -0.12), anchor='center', scale=2, color=color.yellow, font='Consolas')

# --- Game State ---
class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = []
        start_x, start_z = 0, 0
        for i in range(3):
            self.snake.append((start_x - i, start_z))

        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.grow_pending = 0
        self.score = 0
        self.game_over = False
        self.base_speed = 0.2
        self.move_timer = 0.0
        self.speed_level = 1

        # Clear old snake visuals
        for e in list(scene()):
            if hasattr(e, 'is_snake') and e.is_snake:
                destroy(e)
            if hasattr(e, 'is_food') and e.is_food:
                destroy(e)

        game_over_text.text = ''
        restart_text.text = ''
        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1'

        # Create snake entities
        self.snake_entities = []
        for i, (x, z) in enumerate(self.snake):
            e = self.create_snake_segment(x, z, is_head=(i == 0))
            self.snake_entities.append(e)

        self.spawn_food()

    def create_snake_segment(self, gx, gz, is_head=False):
        wx = gx - HALF + 0.5
        wz = gz - HALF + 0.5
        c = color.rgb(0, 220, 80) if is_head else color.rgb(0, 180, 60)
        e = Entity(
            model='cube',
            scale=(0.9, 0.9, 0.9),
            position=(wx, 0.45, wz),
            color=c,
            shader=lit_with_shadows_shader,
            cast_shadows=True
        )
        e.is_snake = True
        return e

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
        self.food_pos = random.choice(free)
        wx = self.food_pos[0] - HALF + 0.5
        wz = self.food_pos[1] - HALF + 0.5
        self.food_entity = Entity(
            model='cube',
            scale=(0.7, 0.7, 0.7),
            position=(wx, 0.45, wz),
            color=color.rgb(255, 50, 50),
            shader=lit_with_shadows_shader,
            cast_shadows=True
        )
        self.food_entity.is_food = True

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        restart_text.text = 'Press R to restart'

    def get_speed(self):
        return max(0.06, self.base_speed - self.score * 0.008)

    def update(self, dt):
        if self.game_over:
            return

        # Rotate food
        if hasattr(self, 'food_entity') and self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = 0.45 + 0.15 * sin(time.real_time * 3)

        self.move_timer += dt
        speed = self.get_speed()
        self.speed_level = round(self.base_speed / speed, 1)
        speed_text.text = f'Speed: {self.speed_level}'

        if self.move_timer >= speed:
            self.move_timer = 0.0
            self.step()

    def step(self):
        self.direction = self.next_direction

        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_x = head_x + dx
        new_z = head_z + dz

        # Wall collision
        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.die()
            return

        new_head = (new_x, new_z)

        # Self collision (check against body that will exist after move)
        body_to_check = self.snake if self.grow_pending > 0 else self.snake[:-1]
        if new_head in body_to_check:
            self.die()
            return

        # Move snake
        self.snake.insert(0, new_head)

        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            self.snake.pop()

        # Check food
        if new_head == self.food_pos:
            self.score += 1
            self.grow_pending += 1
            score_text.text = f'Score: {self.score}'
            destroy(self.food_entity)
            self.food_entity = None
            self.spawn_food()

        # Update visuals
        self.update_visuals()

    def update_visuals(self):
        # Destroy excess entities
        while len(self.snake_entities) < len(self.snake):
            idx = len(self.snake_entities)
            gx, gz = self.snake[idx]
            e = self.create_snake_segment(gx, gz, is_head=False)
            self.snake_entities.append(e)

        while len(self.snake_entities) > len(self.snake):
            e = self.snake_entities.pop()
            destroy(e)

        for i, (gx, gz) in enumerate(self.snake):
            wx = gx - HALF + 0.5
            wz = gz - HALF + 0.5
            e = self.snake_entities[i]
            e.x = wx
            e.z = wz
            if i == 0:
                e.color = color.rgb(0, 255, 100)
                e.scale = (0.95, 0.95, 0.95)
            else:
                # Gradient from head to tail
                t = i / max(len(self.snake) - 1, 1)
                r = int(0 + t * 0)
                g = int(200 - t * 80)
                b = int(60 - t * 30)
                e.color = color.rgb(r, max(g, 40), max(b, 20))
                e.scale = (0.85 - t * 0.15, 0.85 - t * 0.15, 0.85 - t * 0.15)

    def die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        # Flash snake red
        for e in self.snake_entities:
            e.color = color.rgb(200, 30, 30)

    def set_direction(self, d):
        if self.game_over:
            return
        # Prevent reversing
        opposite = (-self.direction[0], -self.direction[1])
        if d != opposite:
            self.next_direction = d


game = SnakeGame()

# --- Input ---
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
