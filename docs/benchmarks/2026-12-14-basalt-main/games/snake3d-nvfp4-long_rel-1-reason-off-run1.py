from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# --- Scene Setup ---
sky.color = color.rgb(20, 20, 40)
window.borderless = False
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

DirectionalLight(y=30, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)

# --- Camera ---
cam = EditorCamera(
    position=(0, 28, -18),
    rotation=(55, 0, 0),
    active=True
)
cam.disable()

# --- Board ---
board = Entity(
    model='cube',
    scale=(GRID_SIZE, 0.2, GRID_SIZE),
    y=-0.1,
    color=color.rgb(30, 80, 30),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = -HALF + i * CELL_SIZE
    Entity(model='cube', scale=(GRID_SIZE, 0.01, 0.05), y=0.01,
           position=(0, 0.01, pos), color=color.rgb(50, 110, 50))
    Entity(model='cube', scale=(0.05, 0.01, GRID_SIZE), y=0.01,
           position=(pos, 0.01, 0), color=color.rgb(50, 110, 50))

# Walls
wall_color = color.rgb(80, 80, 80)
wall_h = 0.6
wall_t = 0.3
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t),
       y=wall_h / 2, z=-HALF - wall_t / 2, color=wall_color)
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t),
       y=wall_h / 2, z=HALF + wall_t / 2, color=wall_color)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE),
       y=wall_h / 2, x=-HALF - wall_t / 2, color=wall_color)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE),
       y=wall_h / 2, x=HALF + wall_t / 2, color=wall_color)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                  scale=1.5, color=color.white, origin=(-0.5, 0.5))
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

        self.snake = [(0, 0), (-1, 0), (-2, 0)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.base_speed = 0.2
        self.move_timer = 0
        self.current_speed = self.base_speed

        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1'
        game_over_text.enabled = False
        restart_text.enabled = False

        self._create_snake_visuals()
        self.spawn_food()

    def _grid_to_world(self, gx, gy):
        wx = gx * CELL_SIZE
        wz = gy * CELL_SIZE
        return wx, wz

    def _create_snake_visuals(self):
        for i, (gx, gy) in enumerate(self.snake):
            wx, wz = self._grid_to_world(gx, gy)
            if i == 0:
                e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                           position=(wx, 0.45, wz),
                           color=color.rgb(0, 200, 50))
            else:
                shade = max(80, 200 - i * 5)
                e = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                           position=(wx, 0.42, wz),
                           color=color.rgb(0, shade, 30))
            self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(-HALF, HALF):
            for y in range(-HALF, HALF):
                if (x, y) not in occupied:
                    free.append((x, y))
        if not free:
            self.end_game()
            return
        pos = random.choice(free)
        wx, wz = self._grid_to_world(*pos)
        self.food_pos = pos
        self.food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                                  position=(wx, 0.5, wz),
                                  color=color.rgb(255, 50, 50))
        self.food_entity.rotation_y = 45

    def set_direction(self, d):
        if not self.game_over:
            # Prevent reversing
            if (d[0] + self.direction[0] == 0 and d[1] + self.direction[1] == 0):
                return
            self.next_direction = d

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return

        # Animate food
        if self.food_entity:
            self.food_entity.rotation_y += time.dt * 90
            self.food_entity.y = 0.5 + sin(time.time() * 3) * 0.15

        self.move_timer += dt
        if self.move_timer < self.current_speed:
            return
        self.move_timer = 0

        self.direction = self.next_direction

        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_x = head_x + dx
        new_y = head_y + dy

        # Wall collision
        if new_x < -HALF or new_x >= HALF or new_y < -HALF or new_y >= HALF:
            self.end_game()
            return

        # Self collision
        if (new_x, new_y) in self.snake:
            self.end_game()
            return

        # Move snake
        self.snake.insert(0, (new_x, new_y))

        # Check food
        ate = False
        if (new_x, new_y) == self.food_pos:
            self.score += 10
            score_text.text = f'Score: {self.score}'
            ate = True
            # Increase speed
            self.current_speed = max(0.06, self.base_speed - self.score * 0.003)
            speed_level = int((self.base_speed - self.current_speed) / 0.014) + 1
            speed_text.text = f'Speed: {speed_level}'

        if not ate:
            self.snake.pop()

        # Rebuild visuals
        self._rebuild_visuals()

        if ate:
            self.spawn_food()

    def _rebuild_visuals(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()

        for i, (gx, gy) in enumerate(self.snake):
            wx, wz = self._grid_to_world(gx, gy)
            if i == 0:
                e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                           position=(wx, 0.45, wz),
                           color=color.rgb(0, 220, 50))
            else:
                shade = max(60, 200 - i * 4)
                e = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                           position=(wx, 0.42, wz),
                           color=color.rgb(0, shade, 30))
            self.snake_entities.append(e)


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
