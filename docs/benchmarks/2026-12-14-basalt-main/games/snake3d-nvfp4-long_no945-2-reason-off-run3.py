from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# --- Scene Setup ---
window.color = color.rgb(20, 20, 40)
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
camera.fov = 50

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

# --- Board ---
board = Entity(
    model='cube',
    scale=(GRID_SIZE, 0.2, GRID_SIZE),
    y=-0.1,
    color=color.rgb(30, 80, 50),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = -HALF + i * CELL_SIZE
    Entity(model='cube', scale=(GRID_SIZE, 0.01, 0.03), y=0.01, position=(0, 0.01, pos), color=color.rgb(50, 120, 70))
    Entity(model='cube', scale=(0.03, 0.01, GRID_SIZE), y=0.01, position=(pos, 0.01, 0), color=color.rgb(50, 120, 70))

# Walls
wall_color = color.rgb(100, 60, 30)
wall_h = 0.6
wall_t = 0.3
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), y=wall_h / 2, position=(0, wall_h / 2, -HALF - wall_t / 2), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), y=wall_h / 2, position=(0, wall_h / 2, HALF + wall_t / 2), color=wall_color)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE), y=wall_h / 2, position=(-HALF - wall_t / 2, wall_h / 2, 0), color=wall_color)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE), y=wall_h / 2, position=(HALF + wall_t / 2, wall_h / 2, 0), color=wall_color)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, font='Consolas')
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.gray, font='Consolas')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), font='Consolas')
restart_text = Text(text='', position=(0, -0.15), scale=1.8, color=color.yellow, origin=(0, 0), font='Consolas')

# --- Game State ---
class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = []
        start_x = 0
        start_z = 0
        for i in range(3):
            self.snake.append((start_x - i, start_z))

        self.direction = (1, 0)  # moving right (x, z)
        self.next_direction = (1, 0)
        self.grow_pending = 0
        self.score = 0
        self.game_over = False
        self.base_speed = 0.2
        self.move_timer = 0.0
        self.speed_level = 1

        # Clear old snake visuals
        for e in list(snake_entities):
            destroy(e)
        snake_entities.clear()

        # Clear old food
        if food_entity and food_entity.exists():
            destroy(food_entity)

        # Create snake visuals
        for i, seg in enumerate(self.snake):
            self.create_segment(seg, i)

        # Spawn food
        self.spawn_food()

        # UI
        game_over_text.text = ''
        restart_text.text = ''
        self.update_score()

    def create_segment(self, pos, index):
        x, z = pos
        if index == 0:
            c = color.rgb(0, 220, 80)
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                position=(x * CELL_SIZE, CELL_SIZE * 0.35, z * CELL_SIZE),
                color=c
            )
        else:
            shade = max(80, 200 - index * 8)
            c = color.rgb(0, shade, int(shade * 0.4))
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
                position=(x * CELL_SIZE, CELL_SIZE * 0.3, z * CELL_SIZE),
                color=c
            )
        snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(-HALF, HALF):
            for z in range(-HALF, HALF):
                if (x, z) not in occupied:
                    free.append((x, z))
        if not free:
            self.win()
            return
        pos = random.choice(free)
        global food_entity
        food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(pos[0] * CELL_SIZE, CELL_SIZE * 0.35, pos[1] * CELL_SIZE),
            color=color.rgb(255, 50, 50),
            rotation=(0, 45, 0)
        )
        self.food_pos = pos

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        game_over_text.color = color.gold
        restart_text.text = 'Press R to restart'

    def update_score(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.speed_level}'

    def get_speed(self):
        return max(0.06, self.base_speed - (self.speed_level - 1) * 0.015)

    def set_direction(self, new_dir):
        # Prevent reversing
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        # Wall collision
        if new_head[0] < -HALF or new_head[0] >= HALF or new_head[1] < -HALF or new_head[1] >= HALF:
            self.die()
            return

        # Self collision
        if new_head in self.snake:
            self.die()
            return

        # Move snake
        self.snake.insert(0, new_head)

        # Check food
        ate = False
        if new_head == self.food_pos:
            self.score += 10
            ate = True
            # Increase speed every 50 points
            new_level = 1 + self.score // 50
            if new_level > self.speed_level:
                self.speed_level = new_level
            self.update_score()
            self.spawn_food()

        if not ate:
            self.snake.pop()

        # Rebuild visuals
        self.rebuild_visuals()

    def rebuild_visuals(self):
        for e in list(snake_entities):
            destroy(e)
        snake_entities.clear()
        for i, seg in enumerate(self.snake):
            self.create_segment(seg, i)

    def die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.color = color.red
        restart_text.text = 'Press R to restart'

snake_entities = []
food_entity = None

game = SnakeGame()

# --- Input ---
def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))

# --- Update Loop ---
def update(dt):
    if game.game_over:
        return

    game.move_timer += dt
    speed = game.get_speed()

    while game.move_timer >= speed:
        game.move_timer -= speed
        game.step()
        if game.game_over:
            break

    # Animate food
    if food_entity and food_entity.exists():
        food_entity.rotation_y += 90 * dt
        food_entity.y = CELL_SIZE * 0.35 + 0.1 * abs(sin(time.real_time * 3))

def sin(x):
    import math
    return math.sin(x)

app.run()
