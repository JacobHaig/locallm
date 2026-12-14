from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

# Colors
COLOR_BG = color.rgb(34, 40, 49)
COLOR_FLOOR = color.rgb(46, 64, 83)
COLOR_GRID_LINE = color.rgb(55, 75, 95)
COLOR_SNAKE_HEAD = color.rgb(0, 200, 83)
COLOR_SNAKE_BODY = color.rgb(0, 160, 70)
COLOR_FOOD = color.rgb(255, 71, 87)
COLOR_WALL = color.rgb(255, 165, 2)

# Lighting
DirectionalLight(y=10, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.4)

# Camera
camera.position = (0, 22, 18)
camera.rotation = (55, 0, 0)
camera.fov = 50

# Floor
floor = Entity(
    model='cube',
    scale=(GRID_SIZE, 0.1, GRID_SIZE),
    y=-0.05,
    color=COLOR_FLOOR,
    texture_scale=(GRID_SIZE, GRID_SIZE),
    texture='white_cube'
)

# Grid lines
for i in range(GRID_SIZE + 1):
    pos = i - HALF
    Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE), position=(pos, 0.01, 0), color=COLOR_GRID_LINE)
    Entity(model='cube', scale=(GRID_SIZE, 0.01, 0.02), position=(0, 0.01, pos), color=COLOR_GRID_LINE)

# Walls
wall_h = 0.6
wall_t = 0.2
walls = [
    Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), position=(0, wall_h / 2, -HALF - wall_t / 2), color=COLOR_WALL),
    Entity(model='cube', scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t), position=(0, wall_h / 2, HALF + wall_t / 2), color=COLOR_WALL),
    Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE), position=(-HALF - wall_t / 2, wall_h / 2, 0), color=COLOR_WALL),
    Entity(model='cube', scale=(wall_t, wall_h, GRID_SIZE), position=(HALF + wall_t / 2, wall_h / 2, 0), color=COLOR_WALL),
]

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.gray)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, anchor='center', visible=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.white, anchor='center', visible=False)
start_text = Text(text='Arrow Keys / WASD to move', position=(0, -0.45), scale=1.5, color=color.gray, anchor='center')

# Game state
class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = [(HALF - 2, 0), (HALF - 3, 0), (HALF - 4, 0)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.base_speed = 0.2
        self.speed = self.base_speed
        self.move_timer = 0
        self.game_over = False
        self.started = False
        self.snake_entities = []
        self.food_entity = None
        self.food_pos = None
        self.spawn_food()
        self.update_visuals()
        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1'
        game_over_text.visible = False
        restart_text.visible = False
        start_text.visible = True

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(-HALF, HALF):
            for z in range(-HALF, HALF):
                if (x, z) not in occupied:
                    free.append((x, z))
        if free:
            self.food_pos = random.choice(free)
            if self.food_entity:
                destroy(self.food_entity)
            self.food_entity = Entity(
                model='cube',
                scale=(0.7, 0.7, 0.7),
                position=(self.food_pos[0], 0.4, self.food_pos[1]),
                color=COLOR_FOOD,
                shader=lit_with_shadows_shader
            )

    def grid_to_world(self, gx, gz):
        return (gx, 0.35, gz)

    def update_visuals(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        for i, (x, z) in enumerate(self.snake):
            if i == 0:
                c = COLOR_SNAKE_HEAD
                s = 0.85
            else:
                c = COLOR_SNAKE_BODY
                s = 0.75
            e = Entity(
                model='cube',
                scale=(s, s, s),
                position=self.grid_to_world(x, z),
                color=c,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

    def set_direction(self, new_dir):
        if not self.started:
            self.started = True
            start_text.visible = False
        # Prevent reversing
        if new_dir[0] == -self.direction[0] and new_dir[1] == -self.direction[1]:
            return
        # Prevent 180 degree turn (only if snake length > 1)
        if len(self.snake) > 1:
            if new_dir[0] == -self.direction[0] and new_dir[1] == 0 and self.direction[1] == 0:
                return
            if new_dir[1] == -self.direction[1] and new_dir[0] == 0 and self.direction[0] == 0:
                return
        self.next_direction = new_dir

    def step(self):
        if self.game_over or not self.started:
            return

        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_head = (head_x + dx, head_z + dz)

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
        if new_head == self.food_pos:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            # Increase speed
            self.speed = max(0.06, self.base_speed - self.score * 0.008)
            speed_text.text = f'Speed: {int((self.base_speed / self.speed) * 10) / 10:.1f}x'
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_visuals()

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.visible = True
        restart_text.visible = True
        # Flash the head red
        if self.snake_entities:
            self.snake_entities[0].color = color.red

game = Game()

def update():
    if game.game_over:
        return
    if not game.started:
        return
    game.move_timer += time.dt
    if game.move_timer >= game.speed:
        game.move_timer = 0
        game.step()

def input(key):
    # Movement
    if key in ('up arrow', 'w'):
        game.set_direction((0, -1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, 1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))
    # Restart
    if key == 'r':
        game.reset()

app.run()
