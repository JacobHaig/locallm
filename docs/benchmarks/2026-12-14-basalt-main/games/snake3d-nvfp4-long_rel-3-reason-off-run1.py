from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# --- Scene Setup ---
window.color = color.rgb(20, 20, 30)
editor_camera = False

camera.position = (0, 22, -16)
camera.rotation = (55, 0, 0)
camera.fov = 50

# --- Lighting ---
DirectionalLight(y=20, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)

# --- Board ---
board = Entity(
    model='cube',
    scale=(GRID_SIZE, 0.1, GRID_SIZE),
    y=-0.05,
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = -HALF + i * CELL_SIZE
    Entity(model='cube', scale=(GRID_SIZE, 0.02, 0.02), y=0.01, x=pos, color=color.rgb(50, 120, 50))
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE), y=0.01, z=pos, color=color.rgb(50, 120, 50))

# Walls
wall_color = color.rgb(80, 80, 80)
wall_h = 0.5
wall_t = 0.2
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), y=wall_h / 2, z=HALF + wall_t / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), y=wall_h / 2, z=-HALF - wall_t / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE), y=wall_h / 2, x=HALF + wall_t / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE), y=wall_h / 2, x=-HALF - wall_t / 2, color=wall_color, shader=lit_with_shadows_shader)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white)
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.2, color=color.gray)
game_over_text = Text(text='', position=(0, 0.1), scale=2.5, color=color.red, anchor='center', visible=False)
restart_text = Text(text='Press R to restart', position=(0, -0.05), scale=1.5, color=color.yellow, anchor='center', visible=False)

# --- Game State ---
class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.reset()

    def reset(self):
        # Clear existing
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = [(HALF, 0), (HALF - 1, 0), (HALF - 2, 0)]
        self.direction = (1, 0)  # moving right
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.base_speed = 0.2
        self.move_timer = 0
        self.food_eaten_count = 0

        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1'
        game_over_text.visible = False
        restart_text.visible = False

        # Create initial snake body
        for i, (x, z) in enumerate(self.snake):
            c = color.lerp(color.rgb(0, 200, 0), color.rgb(0, 120, 0), i / max(len(self.snake) - 1, 1))
            e = Entity(
                model='cube',
                scale=(0.9, 0.9, 0.9),
                position=(x - HALF + 0.5, 0.45, z - HALF + 0.5),
                color=c if i == 0 else color.rgb(0, 150 + i * 5, 0),
                shader=lit_with_shadows_shader,
                cast_shadows=True
            )
            self.snake_entities.append(e)

        # Head slightly different
        if self.snake_entities:
            self.snake_entities[0].color = color.rgb(0, 255, 50)
            self.snake_entities[0].scale = (0.95, 0.95, 0.95)

        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
        if not free:
            self.win()
            return
        pos = random.choice(free)
        self.food_pos = pos
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(0.7, 0.7, 0.7),
            position=(pos[0] - HALF + 0.5, 0.45, pos[1] - HALF + 0.5),
            color=color.rgb(255, 50, 50),
            shader=lit_with_shadows_shader,
            cast_shadows=True
        )

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        game_over_text.color = color.gold
        game_over_text.visible = True
        restart_text.visible = True

    def get_speed(self):
        return max(0.06, self.base_speed - self.food_eaten_count * 0.008)

    def get_speed_level(self):
        return 1 + self.food_eaten_count // 3

    def set_direction(self, d):
        # Prevent reversing
        if (d[0] + self.direction[0] == 0 and d[1] + self.direction[1] == 0):
            return
        self.next_direction = d

    def update(self, dt):
        if self.game_over:
            return

        # Animate food
        if self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = 0.45 + 0.1 * sin(time.real_time * 3)

        self.move_timer += dt
        speed = self.get_speed()

        if self.move_timer >= speed:
            self.move_timer = 0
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

        # Self collision (exclude tail since it moves away, unless growing)
        tail = self.snake[-1]
        will_eat = (new_head == self.food_pos)
        check_body = self.snake if will_eat else self.snake[:-1]
        if new_head in check_body:
            self.die()
            return

        # Move snake
        self.snake.insert(0, new_head)

        if will_eat:
            self.score += 10
            self.food_eaten_count += 1
            score_text.text = f'Score: {self.score}'
            speed_text.text = f'Speed: {self.get_speed_level()}'
            self.spawn_food()
        else:
            self.snake.pop()

        # Update visuals
        self.update_visuals()

    def update_visuals(self):
        # Remove excess entities
        while len(self.snake_entities) < len(self.snake):
            idx = len(self.snake_entities)
            e = Entity(
                model='cube',
                scale=(0.9, 0.9, 0.9),
                color=color.rgb(0, 150, 0),
                shader=lit_with_shadows_shader,
                cast_shadows=True
            )
            self.snake_entities.append(e)

        for i, (x, z) in enumerate(self.snake):
            e = self.snake_entities[i]
            e.position = (x - HALF + 0.5, 0.45, z - HALF + 0.5)
            if i == 0:
                e.color = color.rgb(0, 255, 50)
                e.scale = (0.95, 0.95, 0.95)
            else:
                t = i / max(len(self.snake) - 1, 1)
                g = int(180 - t * 80)
                e.color = color.rgb(0, g, 0)
                e.scale = (0.9, 0.9, 0.9)

    def die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.color = color.red
        game_over_text.visible = True
        restart_text.visible = True
        # Flash snake red
        for e in self.snake_entities:
            e.color = color.rgb(200, 0, 0)


game = SnakeGame()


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


def update():
    game.update(time.dt)


app.run()
