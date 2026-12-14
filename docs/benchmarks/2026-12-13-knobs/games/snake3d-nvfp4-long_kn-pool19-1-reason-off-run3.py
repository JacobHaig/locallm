from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# --- Scene Setup ---
window.color = color.rgb(20, 20, 30)
editor_camera = None

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 50

# --- Lighting ---
DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0), color=color.white)
AmbientLight(color=color.rgb(40, 40, 60))

# --- Ground / Board ---
ground = Entity(
    model='cube',
    scale=(GRID_SIZE, 0.1, GRID_SIZE),
    y=-0.05,
    color=color.rgb(30, 80, 30),
    shader=lit_with_shadows_shader
)

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = i - HALF
    Entity(model='cube', scale=(GRID_SIZE, 0.02, 0.02), y=0.01, x=pos, color=color.rgb(50, 110, 50))
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE), y=0.01, z=pos, color=color.rgb(50, 110, 50))

# Walls
wall_color = color.rgb(80, 80, 100)
wall_h = 0.6
wall_t = 0.3
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), y=wall_h / 2, z=HALF + wall_t / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), y=wall_h / 2, z=-HALF - wall_t / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE), y=wall_h / 2, x=HALF + wall_t / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE), y=wall_h / 2, x=-HALF - wall_t / 2, color=wall_color, shader=lit_with_shadows_shader)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.gray)

# --- Game State ---
class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        # Clear old snake segments
        for seg in self.snake_entities:
            destroy(seg)
        self.snake_entities.clear()

        if self.food_entity:
            destroy(self.food_entity)

        # Snake starts in center, length 3, moving right
        cx, cz = 0, 0
        self.snake = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        self.direction = (1, 0)  # (dx, dz)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.base_speed = 0.2  # seconds per step
        self.speed = self.base_speed
        self.timer = 0
        self.snake_entities = []

        # Create initial snake visuals
        for i, (x, z) in enumerate(self.snake):
            c = color.lerp(color.green, color.rgb(0, 100, 0), i / max(len(self.snake) - 1, 1))
            seg = Entity(
                model='cube',
                scale=(0.9, 0.9, 0.9),
                position=(x * CELL_SIZE, 0.45, z * CELL_SIZE),
                color=color.green if i == 0 else c,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(seg)

        self.food_entity = None
        self.spawn_food()
        score_text.text = 'Score: 0'
        speed_text.text = ''
        game_over_text.enabled = False

    def grid_to_world(self, gx, gz):
        return (gx * CELL_SIZE, 0.45, gz * CELL_SIZE)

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
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(0.7, 0.7, 0.7),
            position=self.grid_to_world(pos[0], pos[1]),
            y=0.35,
            color=color.red,
            shader=lit_with_shadows_shader
        )
        self.food_pos = pos

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.enabled = True

    def set_direction(self, new_dir):
        # Prevent reversing
        dx, dz = self.direction
        ndx, ndz = new_dir
        if (ndx != 0 and ndx == -dx) or (ndz != 0 and ndz == -dz):
            return  # ignore reverse
        self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        dx, dz = self.direction
        head_x, head_z = self.snake[0]
        new_head = (head_x + dx, head_z + dz)

        # Check wall collision
        if new_head[0] < -HALF or new_head[0] >= HALF or new_head[1] < -HALF or new_head[1] >= HALF:
            self.die()
            return

        # Check self collision (tail will move, so exclude last segment unless eating)
        eating = new_head == self.food_pos
        check_body = self.snake if eating else self.snake[:-1]
        if new_head in check_body:
            self.die()
            return

        # Move snake
        self.snake.insert(0, new_head)

        if eating:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            # Increase speed
            self.speed = max(0.06, self.base_speed - self.score * 0.008)
            speed_text.text = f'Speed: {1.0/self.speed:.1f} steps/s'
            self.spawn_food()
        else:
            self.snake.pop()

        # Update visuals
        self.update_visuals()

    def update_visuals(self):
        # Destroy excess entities if needed
        while len(self.snake_entities) < len(self.snake):
            i = len(self.snake_entities)
            seg = Entity(
                model='cube',
                scale=(0.9, 0.9, 0.9),
                color=color.rgb(0, 100, 0),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(seg)

        for i, (gx, gz) in enumerate(self.snake):
            seg = self.snake_entities[i]
            seg.position = self.grid_to_world(gx, gz)
            if i == 0:
                seg.color = color.green
                seg.scale = (0.9, 0.9, 0.9)
            else:
                t = i / max(len(self.snake) - 1, 1)
                seg.color = color.lerp(color.green, color.rgb(0, 80, 0), t)
                s = 0.9 - t * 0.2
                seg.scale = (s, s, s)

    def die(self):
        self.game_over = True
        game_over_text.text = f'GAME OVER\nScore: {self.score}\nPress R to restart'
        game_over_text.enabled = True
        # Flash snake red
        for seg in self.snake_entities:
            seg.color = color.rgb(150, 30, 30)

game = SnakeGame()

# --- Food animation ---
def animate_food():
    if game.food_entity and not game.game_over:
        game.food_entity.y = 0.35 + 0.15 * abs(sin(time.real_time * 3))
        game.food_entity.rotation_y += time.dt * 90

invoke(animate_food, repeats=True)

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
        game.restart()

# --- Update Loop ---
def update():
    if game.game_over:
        return
    game.timer += time.dt
    if game.timer >= game.speed:
        game.timer -= game.speed
        game.step()

app.run()
