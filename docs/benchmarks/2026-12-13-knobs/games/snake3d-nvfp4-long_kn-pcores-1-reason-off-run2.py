from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# --- Scene Setup ---
window.color = color.rgb(20, 20, 40)
editor_camera = None

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 50

# --- Lighting ---
DirectionalLight(y=30, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)

# --- Board ---
floor = Entity(
    model='cube',
    scale=(GRID_SIZE, 0.1, GRID_SIZE),
    y=-0.05,
    color=color.rgb(30, 80, 50),
    shader=lit_with_shadows_shader,
    receive_collider=True
)

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = -HALF + i * CELL_SIZE
    Entity(model='cube', scale=(GRID_SIZE, 0.02, 0.03), y=0.01, x=pos, color=color.rgb(50, 120, 70))
    Entity(model='cube', scale=(0.03, 0.02, GRID_SIZE), y=0.01, z=pos, color=color.rgb(50, 120, 70))

# Walls
wall_h = 0.6
wall_mat = color.rgb(100, 60, 40)
Entity(model='cube', scale=(GRID_SIZE + 0.4, wall_h, 0.2), y=wall_h / 2, z=HALF + 0.1, color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE + 0.4, wall_h, 0.2), y=wall_h / 2, z=-HALF - 0.1, color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE + 0.4), y=wall_h / 2, x=HALF + 0.1, color=wall_mat, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_h, GRID_SIZE + 0.4), y=wall_h / 2, x=-HALF - 0.1, color=wall_mat, shader=lit_with_shadows_shader)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.gray)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, anchor='center', visible=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow, anchor='center', visible=False)

# --- Game State ---
class SnakeGame:
    def __init__(self):
        self.snake = []
        self.snake_entities = []
        self.direction = (1, 0)  # (dx, dz)
        self.next_direction = (1, 0)
        self.food = None
        self.food_entity = None
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.base_interval = 0.25
        self.min_interval = 0.07
        self.speed_level = 1
        self.init()

    def init(self):
        # Clear previous snake entities
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()

        # Start snake in center
        cx, cz = 0, 0
        self.snake = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.base_interval = 0.25
        self.speed_level = 1

        # Create snake body entities
        for i, (x, z) in enumerate(self.snake):
            c = color.lerp(color.rgb(0, 200, 0), color.rgb(0, 120, 0), i / max(len(self.snake) - 1, 1))
            e = Entity(
                model='cube',
                scale=(0.9, 0.9, 0.9),
                position=self.grid_to_world(x, z),
                color=c,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        # Spawn food
        self.spawn_food()

        # Reset UI
        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1'
        game_over_text.visible = False
        restart_text.visible = False

    def grid_to_world(self, gx, gz):
        wx = (gx - HALF + 0.5) * CELL_SIZE
        wz = (gz - HALF + 0.5) * CELL_SIZE
        return (wx, 0.45, wz)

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
        self.food = random.choice(free)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(0.7, 0.7, 0.7),
            position=self.grid_to_world(*self.food),
            color=color.rgb(255, 50, 50),
            shader=lit_with_shadows_shader
        )
        self.food_entity.y = 0.35

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        game_over_text.color = color.gold
        game_over_text.visible = True
        restart_text.visible = True

    def get_interval(self):
        return max(self.min_interval, self.base_interval - (self.speed_level - 1) * 0.015)

    def update_game(self, dt):
        if self.game_over:
            return

        # Animate food bobbing
        if self.food_entity:
            self.food_entity.y = 0.35 + 0.1 * abs(sin(time.real_time * 3))
            self.food_entity.rotation_y += 90 * dt

        self.move_timer += dt
        interval = self.get_interval()

        if self.move_timer >= interval:
            self.move_timer = 0
            self.step()

    def step(self):
        self.direction = self.next_direction
        dx, dz = self.direction
        hx, hz = self.snake[0]
        nx, nz = hx + dx, hz + dz

        # Check wall collision
        if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
            self.die()
            return

        # Check self collision (exclude tail that will move, unless growing)
        new_snake = [(nx, nz)] + list(self.snake)
        if (nx, nz) in self.snake[1:] if (nx, nz) != self.food else False:
            self.die()
            return

        # Actually check against all body parts except tail if not eating
        will_grow = ((nx, nz) == self.food)
        check_body = self.snake if will_grow else self.snake[:-1]
        if (nx, nz) in check_body:
            self.die()
            return

        # Move snake
        self.snake.insert(0, (nx, nz))

        if will_grow:
            self.score += 10
            self.speed_level = 1 + self.score // 50
            score_text.text = f'Score: {self.score}'
            speed_text.text = f'Speed: {self.speed_level}'
            self.spawn_food()
        else:
            self.snake.pop()

        # Update visuals
        self.update_visuals()

    def update_visuals(self):
        # Add entity for new head if needed
        while len(self.snake_entities) < len(self.snake):
            e = Entity(
                model='cube',
                scale=(0.9, 0.9, 0.9),
                color=color.rgb(0, 200, 0),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        # Remove excess
        while len(self.snake_entities) > len(self.snake):
            destroy(self.snake_entities.pop())

        # Update positions and colors
        n = len(self.snake)
        for i, e in enumerate(self.snake_entities):
            e.position = self.grid_to_world(*self.snake[i])
            t = i / max(n - 1, 1)
            if i == 0:
                e.color = color.rgb(50, 255, 50)
                e.scale = (0.95, 0.95, 0.95)
            else:
                r = int(lerp(0, 0, t))
                g = int(lerp(200, 80, t))
                b = int(lerp(0, 0, t))
                e.color = color.rgb(r, g, b)
                e.scale = (0.85 - 0.2 * t, 0.85 - 0.2 * t, 0.85 - 0.2 * t)

    def die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.color = color.red
        game_over_text.visible = True
        restart_text.visible = True

    def set_direction(self, new_dir):
        dx, dz = new_dir
        # Prevent reversing
        if (dx, dz) == (-self.direction[0], -self.direction[1]):
            return
        self.next_direction = new_dir


def lerp(a, b, t):
    return a + (b - a) * t


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.init()
        return

    if key in ('up', 'w'):
        game.set_direction((0, 1))
    elif key in ('down', 's'):
        game.set_direction((0, -1))
    elif key in ('left', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right', 'd'):
        game.set_direction((1, 0))


def update(input):
    game.update_game(time.dt)


app.run()
