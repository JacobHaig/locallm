from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# --- Scene Setup ---
window.color = color.rgb(20, 20, 40)
camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 50

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0), direction=vec3(0.3, -1, 0.5))
AmbientLight(intensity=0.4)

# --- Ground ---
ground = Entity(
    model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
    color=color.rgb(30, 80, 30), texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE),
    shader=lit_with_shadows_shader, receive_shadows_on=True
)

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = i - HALF
    Entity(model='plane', scale=(GRID_SIZE, 1, 0.02), position=(pos, 0.01, 0), color=color.rgb(50, 110, 50))
    Entity(model='plane', scale=(0.02, 1, GRID_SIZE), position=(0, 0.01, pos), color=color.rgb(50, 110, 50))

# Walls
wall_h = 0.6
wall_mat = color.rgb(100, 60, 30)
Entity(model='cube', scale=(GRID_SIZE + 1, wall_h, 0.3), position=(0, wall_h / 2, HALF + 0.15), color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE + 1, wall_h, 0.3), position=(0, wall_h / 2, -HALF - 0.15), color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE + 1), position=(HALF + 0.15, wall_h / 2, 0), color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE + 1), position=(-HALF - 0.15, wall_h / 2, 0), color=wall_mat, shader=lit_with_shadows_shader)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, font='Consolas')
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.gray, font='Consolas')
game_over_text = Text(text='', position=(0, 0.05), scale=3, color=color.red, origin=(0, 0), font='Consolas')
restart_text = Text(text='', position=(0, -0.1), scale=2, color=color.yellow, origin=(0, 0), font='Consolas')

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
        self.score = 0
        self.game_over = False
        self.base_speed = 0.18
        self.move_timer = 0
        self.speed_level = 1

        self.snake_entities = []
        self.food_entity = None

        self.spawn_food()
        self.update_visuals()
        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1'
        game_over_text.text = ''
        restart_text.text = ''

    def current_speed(self):
        return max(0.06, self.base_speed - (self.speed_level - 1) * 0.012)

    def grid_to_world(self, gx, gz):
        return (gx * CELL_SIZE, 0.35, gz * CELL_SIZE)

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
            model='cube', scale=(0.7, 0.7, 0.7),
            position=self.grid_to_world(*pos),
            color=color.rgb(255, 50, 50),
            shader=lit_with_shadows_shader
        )
        self.food_entity.y = 0.45
        self.food_pos = pos

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        restart_text.text = 'Press R to restart'

    def set_direction(self, new_dir):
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

        self.snake.insert(0, new_head)

        # Food check
        if new_head == self.food_pos:
            self.score += 10
            score_text.text = f'Score: {self.score}'
            self.speed_level = 1 + self.score // 50
            speed_text.text = f'Speed: {self.speed_level}'
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_visuals()

    def die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'

    def update_visuals(self):
        # Remove old entities
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        for i, (gx, gz) in enumerate(self.snake):
            if i == 0:
                c = color.rgb(0, 220, 0)
                s = 0.85
            else:
                t = i / max(len(self.snake), 1)
                c = color.lerp(color.rgb(0, 180, 0), color.rgb(0, 100, 50), t)
                s = 0.75
            e = Entity(
                model='cube', scale=(s, s, s),
                position=self.grid_to_world(gx, gz),
                color=c, shader=lit_with_shadows_shader
            )
            e.y = 0.45
            self.snake_entities.append(e)

    def update(self, dt):
        if self.game_over:
            return
        self.move_timer += dt
        if self.move_timer >= self.current_speed():
            self.move_timer = 0
            self.step()

        # Animate food
        if self.food_entity and not self.game_over:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = 0.45 + 0.1 * abs(sin(time.real_time * 3))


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


def update(dt):
    game.update(dt)


app.run()
