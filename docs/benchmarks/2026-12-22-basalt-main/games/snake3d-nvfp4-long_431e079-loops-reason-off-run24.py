from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# --- Scene Setup ---
window.title = '3D Snake'
window.borderless = False
window.color = color.rgb(20, 20, 40)
scene.background_color = color.rgb(20, 20, 40)

# Camera
camera.position = (0, 28, 22)
camera.rotation = (55, 0, 0)
camera.fov = 50

# Lighting
DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

# --- Board ---
board = Entity(
    model='cube',
    scale=(GRID_SIZE, 0.2, GRID_SIZE),
    y=-0.1,
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader,
    receive_cull=True
)

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = -HALF + i * CELL_SIZE
    Entity(model='cube', scale=(GRID_SIZE, 0.05, 0.03), y=0.01, position=(0, 0.01, pos), color=color.rgb(50, 110, 50))
    Entity(model='cube', scale=(0.03, 0.05, GRID_SIZE), y=0.01, position=(pos, 0.01, 0), color=color.rgb(50, 110, 50))

# Walls
wall_color = color.rgb(80, 80, 80)
wall_h = 0.6
wall_t = 0.3
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), y=wall_h / 2, z=-HALF - wall_t / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), y=wall_h / 2, z=HALF + wall_t / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE), y=wall_h / 2, x=-HALF - wall_t / 2, color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE), y=wall_h / 2, x=HALF + wall_t / 2, color=wall_color, shader=lit_with_shadows_shader)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.gray)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow, origin=(0, 0), enabled=False)

# --- Game State ---
class SnakeGame:
    def __init__(self):
        self.init()

    def init(self):
        self.snake_entities = []
        self.snake = []
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.food = None
        self.food_entity = None
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.base_speed = 0.25
        self.speed = self.base_speed
        self.level = 1

        # Create initial snake (3 segments)
        start_x = 0
        start_z = 0
        for i in range(3):
            seg = (start_x - i, start_z)
            self.snake.append(seg)
            self.create_snake_segment(seg, i == 0)

        # Spawn food
        self.spawn_food()

        # Update UI
        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1'
        game_over_text.enabled = False
        restart_text.enabled = False

    def create_snake_segment(self, pos, is_head=False):
        c = color.rgb(0, 200, 0) if not is_head else color.rgb(0, 255, 80)
        e = Entity(
            model='cube',
            scale=(0.9, 0.9, 0.9),
            position=(pos[0] * CELL_SIZE, 0.45, pos[1] * CELL_SIZE),
            color=c,
            shader=lit_with_shadows_shader
        )
        self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(-HALF, HALF):
            for z in range(-HALF, HALF):
                if (x, z) not in occupied:
                    free.append((x, z))
        if free:
            self.food = random.choice(free)
            if self.food_entity:
                destroy(self.food_entity)
            self.food_entity = Entity(
                model='cube',
                scale=(0.8, 0.8, 0.8),
                position=(self.food[0] * CELL_SIZE, 0.5, self.food[1] * CELL_SIZE),
                color=color.rgb(255, 50, 50),
                shader=lit_with_shadows_shader
            )

    def set_direction(self, new_dir):
        # Prevent reversing
        if (new_dir[0] == -self.direction[0] and new_dir[1] == -self.direction[1]):
            return
        self.next_direction = new_dir

    def move(self):
        if self.game_over:
            return

        self.direction = self.next_direction

        # Calculate new head position
        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        # Check wall collision
        if new_head[0] < -HALF or new_head[0] >= HALF or new_head[1] < -HALF or new_head[1] >= HALF:
            self.end_game()
            return

        # Check self collision
        if new_head in self.snake:
            self.end_game()
            return

        # Move snake
        self.snake.insert(0, new_head)

        # Check food
        if new_head == self.food:
            self.score += 10
            score_text.text = f'Score: {self.score}'
            # Increase speed every 50 points
            new_level = 1 + self.score // 50
            if new_level > self.level:
                self.level = new_level
                self.speed = max(0.08, self.base_speed - (self.level - 1) * 0.025)
                speed_text.text = f'Speed: {self.level}'
            self.spawn_food()
        else:
            # Remove tail
            removed = self.snake.pop()
            if self.snake_entities:
                destroy(self.snake_entities.pop())

        # Add new head segment
        self.create_snake_segment(new_head, is_head=True)

        # Update head color (previous head becomes body)
        if len(self.snake_entities) >= 2:
            self.snake_entities[-2].color = color.rgb(0, 200, 0)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.enabled = True

    def restart(self):
        # Clean up
        for e in self.snake_entities:
            destroy(e)
        if self.food_entity:
            destroy(self.food_entity)
        self.init()

game = SnakeGame()

# --- Input ---
def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        game.set_direction((0, -1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, 1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))

# --- Update Loop ---
def update():
    if game.game_over:
        return

    game.move_timer += time.dt
    if game.move_timer >= game.speed:
        game.move_timer = 0
        game.move()

    # Rotate food for visual flair
    if game.food_entity:
        game.food_entity.rotation_y += 90 * time.dt

app.run()
