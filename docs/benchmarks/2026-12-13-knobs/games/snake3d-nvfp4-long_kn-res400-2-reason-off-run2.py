from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.22
SPEED_INCREMENT = 0.004
MIN_SPEED = 0.07

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
window.title = '3D Snake'
window.color = color.rgb(20, 20, 40)
window.exit_button.visible = False
window.fps_counter.enabled = False

Direction = Enum('UP', 'DOWN', 'LEFT', 'RIGHT')

DIR_VECTORS = {
    Direction.UP: Vec3(0, 0, 1),
    Direction.DOWN: Vec3(0, 0, -1),
    Direction.LEFT: Vec3(-1, 0, 0),
    Direction.RIGHT: Vec3(1, 0, 0),
}

OPPOSITE = {
    Direction.UP: Direction.DOWN,
    Direction.DOWN: Direction.UP,
    Direction.LEFT: Direction.RIGHT,
    Direction.RIGHT: Direction.LEFT,
}

KEY_MAP = {
    'up arrow': Direction.UP,
    'w': Direction.UP,
    'down arrow': Direction.DOWN,
    's': Direction.DOWN,
    'left arrow': Direction.LEFT,
    'a': Direction.LEFT,
    'right arrow': Direction.RIGHT,
    'd': Direction.RIGHT,
}

# --- Materials ---
mat_head = StandardShader(
    color=color.rgb(0, 220, 80),
    specular_color=color.rgb(100, 255, 140),
    specular=20,
)
mat_body = StandardShader(
    color=color.rgb(0, 170, 60),
    specular_color=color.rgb(60, 200, 100),
    specular=10,
)
mat_food = StandardShader(
    color=color.rgb(255, 50, 50),
    specular_color=color.rgb(255, 150, 150),
    specular=30,
)
mat_wall = StandardShader(
    color=color.rgb(80, 80, 120),
    specular_color=color.rgb(120, 120, 160),
    specular=5,
)
mat_floor = StandardShader(
    color=color.rgb(30, 30, 50),
    specular_color=color.rgb(40, 40, 60),
    specular=2,
)
mat_grid = StandardShader(
    color=color.rgb(50, 50, 75),
)

# --- Build Board ---
floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    shader=lit_with_shadows_shader,
    texture='white_cube',
    color=color.rgb(30, 30, 50),
)

half = GRID_SIZE * CELL_SIZE / 2
for i in range(GRID_SIZE + 1):
    pos = -half + i * CELL_SIZE
    Entity(
        model='cube',
        position=(pos, 0.01, 0),
        scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
        color=color.rgb(50, 50, 75),
    )
    Entity(
        model='cube',
        position=(0, 0.01, pos),
        scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
        color=color.rgb(50, 50, 75),
    )

wall_h = 0.6
wall_t = 0.3
for w in [
    ((0, wall_h / 2, half + wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
    ((0, wall_h / 2, -half - wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
    ((half + wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE)),
    ((-half - wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE)),
]:
    Entity(model='cube', position=w[0], scale=w[1], shader=lit_with_shadows_shader, color=color.rgb(80, 80, 120))

# --- UI ---
score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=1.5,
    color=color.white,
    font='Consolas',
)
game_over_text = Text(
    text='',
    position=(0, 0.05),
    origin=(0, 0),
    scale=2.5,
    color=color.rgb(255, 60, 60),
    font='Consolas',
)
restart_text = Text(
    text='',
    position=(0, -0.1),
    origin=(0, 0),
    scale=1.5,
    color=color.rgb(200, 200, 200),
    font='Consolas',
)
title_text = Text(
    text='3D SNAKE',
    position=(0, 0.45),
    origin=(0, 0),
    scale=2,
    color=color.rgb(0, 220, 80),
    font='Consolas',
)

# --- Game State ---
class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        self.game_over = False
        self.score = 0
        self.speed = BASE_SPEED
        self.move_timer = 0
        self.direction = Direction.UP
        self.next_direction = Direction.UP
        self.pending_direction = Direction.UP

        cx = GRID_SIZE // 2
        cy = GRID_SIZE // 2
        self.snake = [(cx, cy)]
        self.snake_set = {(cx, cy)}

        self.snake_entities = []
        head = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            shader=lit_with_shadows_shader,
            color=color.rgb(0, 220, 80),
        )
        self.snake_entities.append(head)

        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            shader=lit_with_shadows_shader,
            color=color.rgb(255, 50, 50),
        )
        self.spawn_food()

        score_text.text = 'Score: 0'
        game_over_text.text = ''
        restart_text.text = ''
        title_text.enabled = True

        self.update_visuals()

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

    def spawn_food(self):
        occupied = self.snake_set
        free = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free.append((x, y))
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        wx, wz = self.grid_to_world(*self.food_pos)
        self.food_entity.position = (wx, CELL_SIZE * 0.35, wz)

    def update_visuals(self):
        for i, (gx, gy) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gy)
            if i < len(self.snake_entities):
                ent = self.snake_entities[i]
                ent.enabled = True
                ent.position = (wx, CELL_SIZE * 0.35, wz)
                if i == 0:
                    ent.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9)
                    ent.color = color.rgb(0, 220, 80)
                else:
                    t = i / max(len(self.snake), 1)
                    g = int(170 - 60 * t)
                    b = int(60 - 20 * t)
                    ent.scale = (CELL_SIZE * (0.85 - 0.15 * t), CELL_SIZE * (0.65 - 0.1 * t), CELL_SIZE * (0.85 - 0.15 * t))
                    ent.color = color.rgb(0, max(g, 80), max(b, 30))
            else:
                ent = Entity(
                    model='cube',
                    position=(wx, CELL_SIZE * 0.35, wz),
                    scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.65, CELL_SIZE * 0.85),
                    shader=lit_with_shadows_shader,
                    color=color.rgb(0, 170, 60),
                )
                self.snake_entities.append(ent)

        for ent in self.snake_entities[len(self.snake):]:
            ent.enabled = False

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        for ent in self.snake_entities:
            if ent.enabled:
                ent.color = color.rgb(180, 40, 40)

    def step(self):
        if self.game_over:
            return

        self.direction = self.pending_direction

        hx, hy = self.snake[0]
        dx, dz = DIR_VECTORS[self.direction].x, DIR_VECTORS[self.direction].z
        nx, ny = hx + int(dx), hy + int(dz)

        if nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE:
            self.end_game()
            return

        if (nx, ny) in self.snake_set:
            self.end_game()
            return

        self.snake.insert(0, (nx, ny))
        self.snake_set.add((nx, ny))

        ate = False
        if (nx, ny) == self.food_pos:
            self.score += 10
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            score_text.text = f'Score: {self.score}'
            ate = True
            self.spawn_food()

        if not ate:
            removed = self.snake.pop()
            self.snake_set.discard(removed)

        self.update_visuals()

game = SnakeGame()

food_anim_timer = 0

def update(input_key):
    global food_anim_timer

    if game.game_over:
        if input_key == 'r':
            game.restart()
        return

    if input_key in KEY_MAP:
        new_dir = KEY_MAP[input_key]
        if new_dir != OPPOSITE[game.direction]:
            game.pending_direction = new_dir

    game.move_timer += time.dt
    if game.move_timer >= game.speed:
        game.move_timer = 0
        game.step()

    if not game.game_over:
        food_anim_timer += time.dt * 3
        s = 0.7 + 0.1 * math.sin(food_anim_timer)
        game.food_entity.scale = (CELL_SIZE * s, CELL_SIZE * s, CELL_SIZE * s)
        game.food_entity.rotation_y += 90 * time.dt

def input(key):
    update(key)

app.run()
