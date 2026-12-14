from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# --- Scene Setup ---
window.color = color.rgb(20, 20, 40)
EditorCamera.active = False

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)

# --- Lighting ---
DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

# --- Board ---
board = Entity(
    model='cube',
    scale=(GRID_SIZE, 0.1, GRID_SIZE),
    y=-0.05,
    color=color.rgb(30, 80, 50),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = -HALF + i * CELL_SIZE
    Entity(model='cube', scale=(GRID_SIZE, 0.02, 0.04), y=0.01,
           x=pos, color=color.rgb(50, 120, 70), unlit=True)
    Entity(model='cube', scale=(0.04, 0.02, GRID_SIZE), y=0.01,
           z=pos, color=color.rgb(50, 120, 70), unlit=True)

# Walls
wall_color = color.rgb(100, 60, 40)
wall_h = 0.6
wall_t = 0.3
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t),
       y=wall_h / 2, z=HALF + wall_t / 2, color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t),
       y=wall_h / 2, z=-HALF - wall_t / 2, color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE),
       y=wall_h / 2, x=HALF + wall_t / 2, color=wall_color,
       shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE),
       y=wall_h / 2, x=-HALF - wall_t / 2, color=wall_color,
       shader=lit_with_shadows_shader)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  scale=1.5, color=color.white)
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38),
                  scale=1.2, color=color.gray)
game_over_text = Text(text='', position=(0, 0.05), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1),
                    scale=1.5, color=color.yellow, origin=(0, 0), enabled=False)

# --- Game State ---
class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.reset()

    def reset(self):
        # Clear old entities
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        # Snake starts at center, length 3, moving right
        cx, cy = GRID_SIZE // 2, GRID_SIZE // 2
        self.snake = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
        self.direction = (1, 0)  # (dx, dy)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.base_speed = 0.18  # seconds per step
        self.move_timer = 0.0
        self.speed_level = 1

        # Create snake visuals
        for i, (x, y) in enumerate(self.snake):
            shade = max(0.4, 1.0 - i * 0.03)
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=self.grid_to_world(x, y),
                color=color.lerp(color.rgb(0, 200, 80), color.rgb(0, 100, 40),
                                 min(i / 10.0, 1.0)),
                shader=lit_with_shadows_shader,
                cast_shadows=True
            )
            self.snake_entities.append(e)

        # Spawn food
        self.spawn_food()

        # UI
        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1'
        game_over_text.enabled = False
        restart_text.enabled = False

    def grid_to_world(self, gx, gy):
        wx = (gx - HALF + 0.5) * CELL_SIZE
        wz = (gy - HALF + 0.5) * CELL_SIZE
        return (wx, CELL_SIZE * 0.45, wz)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                if (x, y) not in occupied]
        if not free:
            self.win()
            return
        fx, fy = random.choice(free)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=self.grid_to_world(fx, fy),
            color=color.rgb(255, 50, 50),
            shader=lit_with_shadows_shader,
            cast_shadows=True
        )
        self.food_pos = (fx, fy)

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        game_over_text.color = color.gold
        game_over_text.enabled = True
        restart_text.enabled = True

    def get_speed(self):
        return max(0.06, self.base_speed - (self.speed_level - 1) * 0.012)

    def update(self, dt):
        if self.game_over:
            return

        # Animate food bobbing
        if self.food_entity:
            t = time.time()
            self.food_entity.y = CELL_SIZE * 0.45 + 0.15 * abs(
                (t * 3) % 2 - 1)
            self.food_entity.rotation_y += 90 * dt

        self.move_timer += dt
        speed = self.get_speed()
        if self.move_timer < speed:
            return
        self.move_timer = 0.0

        # Apply direction
        self.direction = self.next_direction
        dx, dy = self.direction
        hx, hy = self.snake[0]
        nx, ny = hx + dx, hy + dy

        # Wall collision
        if nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE:
            self.die()
            return

        # Self collision
        if (nx, ny) in self.snake:
            self.die()
            return

        # Move snake
        self.snake.insert(0, (nx, ny))

        # Check food
        ate = (nx, ny) == self.food_pos
        if not ate:
            self.snake.pop()

        # Update visuals
        for i, (x, y) in enumerate(self.snake):
            if i < len(self.snake_entities):
                self.snake_entities[i].position = self.grid_to_world(x, y)

        if ate:
            self.score += 10
            score_text.text = f'Score: {self.score}'

            # Increase speed every 50 points
            new_level = 1 + self.score // 50
            if new_level != self.speed_level:
                self.speed_level = new_level
                speed_text.text = f'Speed: {self.speed_level}'

            # Add new segment visual
            shade_idx = len(self.snake) - 1
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=self.grid_to_world(self.snake[-1][0], self.snake[-1][1]),
                color=color.lerp(color.rgb(0, 200, 80), color.rgb(0, 100, 40),
                                 min(shade_idx / 10.0, 1.0)),
                shader=lit_with_shadows_shader,
                cast_shadows=True
            )
            self.snake_entities.append(e)
            self.spawn_food()

    def die(self):
        self.game_over = True
        # Flash snake red
        for e in self.snake_entities:
            e.color = color.rgb(200, 30, 30)
        game_over_text.text = 'GAME OVER'
        game_over_text.color = color.red
        game_over_text.enabled = True
        restart_text.enabled = True

    def set_direction(self, new_dir):
        if self.game_over:
            return
        dx, dy = new_dir
        # Prevent 180-degree turn
        if dx + self.direction[0] == 0 and dy + self.direction[1] == 0:
            return
        self.next_direction = new_dir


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


def update():
    game.update(time.dt)


app.run()
