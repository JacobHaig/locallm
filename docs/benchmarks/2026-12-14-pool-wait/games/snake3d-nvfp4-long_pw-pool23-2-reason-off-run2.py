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
editor_camera = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

# --- Floor ---
floor = Entity(
    model='plane',
    scale=(GRID_SIZE, 1, GRID_SIZE),
    position=(0, -0.5, 0),
    color=color.rgb(30, 80, 50),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE),
    collider='box'
)

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = -HALF + i * CELL_SIZE
    Entity(model='plane', scale=(GRID_SIZE, 1, 0.02), position=(0, -0.49, pos), color=color.rgb(50, 120, 70))
    Entity(model='plane', scale=(0.02, 1, GRID_SIZE), position=(pos, -0.49, 0), color=color.rgb(50, 120, 70))

# Wall borders
wall_color = color.rgb(100, 60, 30)
wall_h = 0.8
Entity(model='cube', scale=(GRID_SIZE + 1, wall_h, 0.5), position=(0, wall_h / 2 - 0.5, -HALF - 0.25), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE + 1, wall_h, 0.5), position=(0, wall_h / 2 - 0.5, HALF + 0.25), color=wall_color)
Entity(model='cube', scale=(0.5, wall_h, GRID_SIZE + 1), position=(-HALF - 0.25, wall_h / 2 - 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.5, wall_h, GRID_SIZE + 1), position=(HALF + 0.25, wall_h / 2 - 0.5, 0), color=wall_color)

# --- Game State ---
class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = [(HALF - 2, 0), (HALF - 3, 0), (HALF - 4, 0)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.grow_pending = 0
        self.score = 0
        self.game_over = False
        self.base_speed = 0.18
        self.move_timer = 0.0
        self.speed = self.base_speed

        # Clear old entities
        for e in list(snake_entities):
            destroy(e)
        snake_entities.clear()
        if food_entity:
            destroy(food_entity)

        # Create snake visuals
        for i, (x, z) in enumerate(self.snake):
            e = Entity(
                model='cube',
                scale=(0.9, 0.9, 0.9),
                position=self.grid_to_world(x, z),
                color=color.rgb(50, 200 - i * 5, 50) if i == 0 else color.rgb(30, 160 - i * 3, 30),
                shader=lit_with_shadows_shader
            )
            snake_entities.append(e)

        # Head marker
        if snake_entities:
            snake_entities[0].color = color.rgb(80, 255, 80)

        self.spawn_food()
        update_score()
        update_game_over_text()

    def grid_to_world(self, gx, gz):
        return (gx - HALF + 0.5, 0.0, gz - HALF + 0.5)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
        if not free:
            self.win()
            return
        self.food_pos = random.choice(free)
        global food_entity
        if food_entity:
            destroy(food_entity)
        food_entity = Entity(
            model='cube',
            scale=(0.7, 0.7, 0.7),
            position=self.grid_to_world(*self.food_pos),
            color=color.rgb(255, 50, 50),
            shader=lit_with_shadows_shader
        )
        food_entity.y = 0.1
        self.food_anim = 0.0

    def win(self):
        self.game_over = True
        global game_over_text
        game_over_text.text = 'YOU WIN!\nScore: {}\n\nPress R to restart'.format(self.score)
        game_over_text.enabled = True

    def set_direction(self, d):
        # Prevent reversing
        if (d[0] + self.direction[0], d[1] + self.direction[1]) == (0, 0):
            return
        self.next_direction = d

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        dx, dz = self.direction
        head_x, head_z = self.snake[0]
        new_x = head_x + dx
        new_z = head_z + dz

        # Wall collision
        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.die()
            return

        # Self collision (exclude tail if not growing)
        check = self.snake[:-1] if self.grow_pending == 0 else self.snake
        if (new_x, new_z) in check:
            self.die()
            return

        # Move
        self.snake.insert(0, (new_x, new_z))
        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            self.snake.pop()

        # Eat food
        if (new_x, new_z) == self.food_pos:
            self.score += 1
            self.grow_pending += 2
            self.speed = max(0.06, self.base_speed - self.score * 0.008)
            self.spawn_food()
            update_score()

        # Update visuals
        self.update_visuals()

    def update_visuals(self):
        # Remove excess entities
        while len(snake_entities) < len(self.snake):
            e = Entity(
                model='cube',
                scale=(0.9, 0.9, 0.9),
                color=color.rgb(30, 160, 30),
                shader=lit_with_shadows_shader
            )
            snake_entities.append(e)

        for i, (gx, gz) in enumerate(self.snake):
            e = snake_entities[i]
            e.position = self.grid_to_world(gx, gz)
            e.y = 0.0
            if i == 0:
                e.color = color.rgb(80, 255, 80)
                e.scale = (0.95, 0.95, 0.95)
            else:
                brightness = max(30, 180 - i * 4)
                e.color = color.rgb(30, brightness, 30)
                e.scale = (0.85, 0.85, 0.85)

    def die(self):
        self.game_over = True
        global game_over_text
        game_over_text.text = 'GAME OVER\nScore: {}\n\nPress R to restart'.format(self.score)
        game_over_text.enabled = True

snake_entities = []
food_entity = None
game = SnakeGame()

# --- UI ---
score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white
)

game_over_text = Text(
    text='',
    position=(0, 0.05),
    anchor='center',
    scale=2.5,
    color=color.rgb(255, 80, 80),
    origin=(0, 0),
    enabled=False
)

def update_score():
    score_text.text = 'Score: {}'.format(game.score)

def update_game_over_text():
    game_over_text.enabled = False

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

# --- Update Loop ---
def update(dt):
    if game.game_over:
        return

    # Animate food
    if food_entity:
        game.food_anim += dt * 3
        food_entity.y = 0.3 + 0.15 * abs(sin(game.food_anim * 2))
        food_entity.rotation_y += 90 * dt

    game.move_timer += dt
    if game.move_timer >= game.speed:
        game.move_timer = 0.0
        game.step()

app.run()
