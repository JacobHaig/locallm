from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# --- Scene Setup ---
window.title = '3D Snake'
window.borderless = False
window.exit_button.visible = False
window.fps_counter.enabled = False

# Camera
camera.position = (0, 28, 18)
camera.rotation = (55, 0, 0)
camera.fov = 50

# Lighting
DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

# --- Board ---
floor = Entity(
    model='cube',
    scale=(GRID_SIZE, 0.1, GRID_SIZE),
    y=-0.05,
    color=color.from_hex('#2d5a27'),
    texture='white_cube',
    texture_scale=(GRID_SIZE, GRID_SIZE)
)

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = i - HALF
    Entity(model='cube', scale=(GRID_SIZE, 0.02, 0.02), y=0.01, x=pos, color=color.from_hex('#3a7a33'))
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE), y=0.01, z=pos, color=color.from_hex('#3a7a33'))

# Walls
wall_color = color.from_hex('#8B4513')
wall_h = 0.6
wall_t = 0.3
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), y=wall_h / 2, z=-HALF - wall_t / 2, color=wall_color)
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), y=wall_h / 2, z=HALF + wall_t / 2, color=wall_color)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE), y=wall_h / 2, x=-HALF - wall_t / 2, color=wall_color)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE), y=wall_h / 2, x=HALF + wall_t / 2, color=wall_color)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.light_gray, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.05), scale=3, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow, origin=(0, 0), enabled=False)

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

        # Snake starts in center, length 3, moving right
        cx, cz = 0, 0
        self.snake = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        self.direction = (1, 0)  # (dx, dz)
        self.next_direction = (1, 0)
        self.grow_pending = 0
        self.score = 0
        self.game_over = False
        self.base_speed = 0.2
        self.speed = self.base_speed
        self.move_timer = 0

        game_over_text.enabled = False
        restart_text.enabled = False

        # Create snake visuals
        for i, (x, z) in enumerate(self.snake):
            col = color.from_hex('#00cc44') if i == 0 else color.from_hex('#009933')
            e = Entity(
                model='cube',
                scale=(0.9, 0.9, 0.9),
                position=(x * CELL_SIZE, 0.45, z * CELL_SIZE),
                color=col
            )
            self.snake_entities.append(e)

        self.spawn_food()
        self.update_ui()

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
            color=color.red,
            y=0.35
        )
        self.food_pos = pos

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        game_over_text.color = color.gold
        game_over_text.enabled = True
        restart_text.enabled = True

    def update_ui(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {len(self.snake)}'

    def set_direction(self, new_dir):
        # Prevent reversing
        dx, dz = self.direction
        ndx, ndz = new_dir
        if (ndx, ndz) != (-dx, -dz):
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        dx, dz = self.direction
        hx, hz = self.snake[0]
        nx, nz = hx + dx, hz + dz

        # Wall collision
        if nx < -HALF or nx >= HALF or nz < -HALF or nz >= HALF:
            self.die()
            return

        # Self collision (check against all except tail if not growing)
        check_snake = self.snake[:]
        if self.grow_pending <= 0:
            check_snake = check_snake[:-1]
        if (nx, nz) in check_snake:
            self.die()
            return

        # Move snake
        self.snake.insert(0, (nx, nz))

        # Check food
        ate = False
        if (nx, nz) == self.food_pos:
            self.score += 10
            self.grow_pending += 1
            ate = True
            # Speed increases
            self.speed = max(0.06, self.base_speed - self.score * 0.003)

        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            self.snake.pop()

        # Update visuals
        self.rebuild_snake_visuals()

        if ate:
            self.spawn_food()
            self.update_ui()

    def rebuild_snake_visuals(self):
        # Remove old
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()

        for i, (x, z) in enumerate(self.snake):
            if i == 0:
                col = color.from_hex('#00ff55')
                sc = 0.92
            else:
                # Gradient from bright to darker green
                ratio = i / max(len(self.snake) - 1, 1)
                g = int(200 - ratio * 100)
                col = color.rgb(0, g, int(50 - ratio * 30))
                sc = 0.85 - ratio * 0.1

            e = Entity(
                model='cube',
                scale=(sc, sc, sc),
                position=self.grid_to_world(x, z),
                color=col
            )
            self.snake_entities.append(e)

    def die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.color = color.red
        game_over_text.enabled = True
        restart_text.enabled = True
        # Flash snake red
        for e in self.snake_entities:
            e.color = color.red


game = SnakeGame()

# --- Input ---
def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        game.set_direction((0, -1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, 1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))


# --- Game Loop ---
def update():
    if game.game_over:
        return

    game.move_timer += time.dt
    if game.move_timer >= game.speed:
        game.move_timer = 0
        game.step()

    # Rotate food for visual flair
    if game.food_entity:
        game.food_entity.rotation_y += time.dt * 90
        game.food_entity.y = 0.35 + 0.1 * sin(time.time() * 3)


app.run()
