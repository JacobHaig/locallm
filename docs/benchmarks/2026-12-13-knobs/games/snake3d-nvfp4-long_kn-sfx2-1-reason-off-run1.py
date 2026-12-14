from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# --- Scene Setup ---
sky.color = color.rgb(30, 30, 50)
camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=30, shadows=True, rotation=(55, 30, 0))
AmbientLight(intensity=0.4)

# --- Board ---
board = Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
               position=(0, -0.01, 0), color=color.rgb(40, 80, 40),
               texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE))

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = -HALF + i * CELL_SIZE
    Entity(model='plane', scale=(GRID_SIZE, 1, 0.02), position=(pos, 0.01, 0),
           color=color.rgb(60, 110, 60))
    Entity(model='plane', scale=(0.02, 1, GRID_SIZE), position=(0, 0.01, pos),
           color=color.rgb(60, 110, 60))

# Walls
wall_h = 0.6
wall_color = color.rgb(100, 60, 30)
Entity(model='cube', scale=(GRID_SIZE + 1, wall_h, 0.3), position=(0, wall_h / 2, -HALF - 0.15), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE + 1, wall_h, 0.3), position=(0, wall_h / 2, HALF + 0.15), color=wall_color)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE + 1), position=(-HALF - 0.15, wall_h / 2, 0), color=wall_color)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE + 1), position=(HALF + 0.15, wall_h / 2, 0), color=wall_color)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow)

# --- Game State ---
class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        # Clear existing snake segments
        for e in self.segments:
            destroy(e)
        self.segments = []

        self.snake = [(HALF, 0), (HALF - 1, 0), (HALF - 2, 0)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.base_speed = 0.2
        self.move_timer = 0
        self.speed = self.base_speed

        # Create initial snake body
        for i, (x, z) in enumerate(self.snake):
            c = color.lerp(color.rgb(0, 200, 0), color.rgb(0, 120, 0), i / max(len(self.snake) - 1, 1))
            seg = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                         position=(x * CELL_SIZE, 0.45, z * CELL_SIZE),
                         color=color.rgb(0, 200, 0))
            self.segments.append(seg)

        # Head color
        self.segments[0].color = color.rgb(50, 255, 50)

        game_over_text.enabled = False
        score_text.text = 'Score: 0'
        speed_text.text = ''

        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                if (x, z) not in occupied]
        if not free:
            self.win()
            return
        self.food_pos = random.choice(free)
        if not hasattr(self, 'food_entity') or self.food_entity is None:
            self.food_entity = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                                      color=color.rgb(255, 50, 50))
        self.food_entity.position = (self.food_pos[0] * CELL_SIZE, 0.45,
                                     self.food_pos[1] * CELL_SIZE)
        self.food_entity.enabled = True

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!\nPress R to restart'
        game_over_text.enabled = True

    def change_direction(self, new_dir):
        # Prevent reversing
        if (new_dir[0] + self.direction[0] == 0 and
                new_dir[1] + self.direction[1] == 0):
            return
        self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_head = (head_x + dx, head_z + dz)

        # Wall collision
        if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
                new_head[1] < 0 or new_head[1] >= GRID_SIZE):
            self.die()
            return

        # Self collision
        if new_head in self.snake:
            self.die()
            return

        # Move snake
        self.snake.insert(0, new_head)

        # Check food
        if new_head == self.food_pos:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            # Increase speed
            self.speed = max(0.06, self.base_speed - self.score * 0.008)
            speed_text.text = f'Speed: {1.0/self.speed:.1f} steps/s'
            self.spawn_food()
            # Add new segment visual
            c = color.rgb(0, 120, 0)
            seg = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                         position=(self.snake[-1][0] * CELL_SIZE, 0.45,
                                   self.snake[-1][1] * CELL_SIZE),
                         color=c)
            self.segments.append(seg)
        else:
            self.snake.pop()

        # Update visuals
        for i, seg in enumerate(self.segments):
            if i < len(self.snake):
                seg.position = (self.snake[i][0] * CELL_SIZE, 0.45,
                                self.snake[i][1] * CELL_SIZE)
                # Color gradient
                t = i / max(len(self.snake) - 1, 1)
                if i == 0:
                    seg.color = color.rgb(50, 255, 50)
                else:
                    seg.color = color.lerp(color.rgb(0, 200, 0), color.rgb(0, 100, 0), t)

    def die(self):
        self.game_over = True
        game_over_text.text = f'GAME OVER\nScore: {self.score}\nPress R to restart'
        game_over_text.enabled = True
        # Flash snake red
        for seg in self.segments:
            seg.color = color.rgb(200, 0, 0)

game = SnakeGame()

# --- Input ---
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
        game.restart()

# --- Update Loop ---
def update():
    if game.game_over:
        return
    game.move_timer += time.dt
    if game.move_timer >= game.speed:
        game.move_timer = 0
        game.step()

    # Rotate food for visual flair
    if game.food_entity:
        game.food_entity.rotation_y += 90 * time.dt
        game.food_entity.y = 0.45 + 0.1 * sin(time.time() * 3)

app.run()
