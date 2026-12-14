from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID = 20
CELL = 1.0
HALF = GRID * CELL / 2.0

# --- Scene ---
sky.color = color.rgb(25, 25, 50)
camera.position = (0, 28, 22)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)

# --- Board ---
board = Entity(model='plane', scale=(GRID * CELL, 1, GRID * CELL),
               position=(0, -0.01, 0), color=color.rgb(30, 80, 30),
               texture='white_cube', texture_scale=(GRID, GRID))

# Grid lines
for i in range(GRID + 1):
    pos = -HALF + i * CELL
    Entity(model='plane', scale=(0.02, 1, GRID * CELL), position=(pos, 0.01, 0),
           color=color.rgb(50, 110, 50))
    Entity(model='plane', scale=(GRID * CELL, 1, 0.02), position=(0, 0.01, pos),
           color=color.rgb(50, 110, 50))

# Walls
wall_h = 0.5
wall_color = color.rgb(80, 80, 80)
Entity(model='cube', scale=(GRID * CELL + 0.4, wall_h, 0.2), position=(0, wall_h / 2, -HALF - 0.1), color=wall_color)
Entity(model='cube', scale=(GRID * CELL + 0.4, wall_h, 0.2), position=(0, wall_h / 2, HALF + 0.1), color=wall_color)
Entity(model='cube', scale=(0.2, wall_h, GRID * CELL + 0.4), position=(-HALF - 0.1, wall_h / 2, 0), color=wall_color)
Entity(model='cube', scale=(0.2, wall_h, GRID * CELL + 0.4), position=(HALF + 0.1, wall_h / 2, 0), color=wall_color)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)

# --- Game state ---
def grid_to_world(gx, gz):
    return (gx * CELL - HALF + CELL / 2, 0.25, gz * CELL - HALF + CELL / 2)

class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        # Clear old entities
        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                destroy(e)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        self.snake_entities = []
        self.game_over = False
        self.score = 0
        self.base_speed = 0.22
        self.speed = self.base_speed
        self.timer = 0.0

        # Snake starts at center, moving right
        cx, cz = GRID // 2, GRID // 2
        self.snake = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)

        # Create snake visuals
        for i, (gx, gz) in enumerate(self.snake):
            c = color.lime if i == 0 else color.rgb(0, 180, 0)
            s = 0.9 if i == 0 else 0.85
            e = Entity(model='cube', position=grid_to_world(gx, gz),
                       scale=(s, s, s), color=c)
            self.snake_entities.append(e)

        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', position=grid_to_world(*self.food_pos),
                                  scale=(0.8, 0.8, 0.8), color=color.red)

    def end_game(self):
        self.game_over = True
        game_over_text.text = f'GAME OVER\nScore: {self.score}\n\nPress R to restart'
        game_over_text.enabled = True

    def set_direction(self, d):
        # Prevent 180-degree turn
        if d[0] == -self.direction[0] and d[1] == -self.direction[1]:
            return
        self.next_direction = d

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        hx, hz = self.snake[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        # Wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.end_game()
            return

        # Self collision (exclude tail if not growing)
        new_snake = [(nx, nz)] + self.snake[:]
        if (nx, nz) not in new_snake[:-1]:
            pass
        else:
            # Check against body excluding the last segment (which will be removed)
            body_to_check = self.snake[:-1] if (nx, nz) != self.snake[-1] else self.snake
            if (nx, nz) in body_to_check:
                self.end_game()
                return

        # Actually check self collision properly
        if (nx, nz) in self.snake[1:]:
            self.end_game()
            return

        ate = (nx, nz) == self.food_pos

        # Move snake
        self.snake.insert(0, (nx, nz))
        if not ate:
            self.snake.pop()
        else:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            # Increase speed
            self.speed = max(0.07, self.base_speed - self.score * 0.005)
            self.spawn_food()

        # Update visuals
        # Remove excess entities if snake shrank (shouldn't happen but safety)
        while len(self.snake_entities) < len(self.snake):
            e = Entity(model='cube', color=color.rgb(0, 180, 0), scale=(0.85, 0.85, 0.85))
            self.snake_entities.append(e)

        for i, (gx, gz) in enumerate(self.snake):
            e = self.snake_entities[i]
            e.position = grid_to_world(gx, gz)
            if i == 0:
                e.color = color.lime
                e.scale = (0.9, 0.9, 0.9)
            else:
                e.color = color.rgb(0, 180, 0)
                e.scale = (0.85, 0.85, 0.85)

    def update(self, dt):
        if self.game_over:
            return
        self.timer += dt
        if self.timer >= self.speed:
            self.timer = 0.0
            self.step()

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
        game.restart()

def update(dt):
    game.update(dt)

app.run()
