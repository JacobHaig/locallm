from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.2
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.06

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 50

Direction3D = Vec3
Direction2D = Vec2

# --- Materials ---
floor_mat = {
    'color': color.rgb(34, 85, 34),
    'shader': lit_with_shadows_shader
}
snake_head_mat = {
    'color': color.rgb(255, 215, 0),
    'shader': lit_with_shadows_shader
}
snake_body_mat = {
    'color': color.rgb(0, 180, 0),
    'shader': lit_with_shadows_shader
}
food_mat = {
    'color': color.rgb(220, 20, 20),
    'shader': lit_with_shadows_shader
}
wall_mat = {
    'color': color.rgb(100, 100, 100),
    'shader': lit_with_shadows_shader
}

# --- Build floor ---
floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    **floor_mat
)

# Checkerboard pattern
for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        if (x + z) % 2 == 0:
            Entity(
                model='cube',
                position=(x * CELL_SIZE - (GRID_SIZE - 1) * CELL_SIZE / 2, 0.01,
                          z * CELL_SIZE - (GRID_SIZE - 1) * CELL_SIZE / 2),
                scale=(CELL_SIZE, 0.02, CELL_SIZE),
                color=color.rgb(40, 100, 40),
                shader=lit_with_shadows_shader
            )

# --- Build walls ---
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

# Top and bottom walls
Entity(model='cube', position=(0, wall_height / 2, half + 0.25),
       scale=(GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5), **wall_mat)
Entity(model='cube', position=(0, wall_height / 2, -half - 0.25),
       scale=(GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5), **wall_mat)
# Left and right walls
Entity(model='cube', position=(half + 0.25, wall_height / 2, 0),
       scale=(0.5, wall_height, GRID_SIZE * CELL_SIZE + 1), **wall_mat)
Entity(model='cube', position=(-half - 0.25, wall_height / 2, 0),
       scale=(0.5, wall_height, GRID_SIZE * CELL_SIZE + 1), **wall_mat)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0.1), scale=3,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='', position=(0, -0.1), scale=2,
                    color=color.white, origin=(0, 0), enabled=False)

# --- Game state ---
class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.reset()

    def reset(self):
        # Clear existing entities
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        # Snake starts in the center
        cx = GRID_SIZE // 2
        cz = GRID_SIZE // 2
        self.snake = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        self.direction = (1, 0)  # moving right
        self.next_direction = (1, 0)
        self.score = 0
        self.speed = BASE_SPEED
        self.game_over = False
        self.timer = 0
        self.move_interval = self.speed

        # Create snake visuals
        for i, (x, z) in enumerate(self.snake):
            mat = snake_head_mat if i == 0 else snake_body_mat
            e = Entity(
                model='cube',
                position=self.grid_to_world(x, z),
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                **mat
            )
            self.snake_entities.append(e)

        # Spawn food
        self.spawn_food()

        # Update UI
        score_text.text = f'Score: {self.score}'
        game_over_text.enabled = False
        restart_text.enabled = False

    def grid_to_world(self, gx, gz):
        wx = gx * CELL_SIZE - (GRID_SIZE - 1) * CELL_SIZE / 2
        wz = gz * CELL_SIZE - (GRID_SIZE - 1) * CELL_SIZE / 2
        return (wx, CELL_SIZE * 0.45, wz)

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free_cells.append((x, z))
        if free_cells:
            pos = random.choice(free_cells)
            if self.food_entity:
                destroy(self.food_entity)
            self.food_entity = Entity(
                model='cube',
                position=self.grid_to_world(*pos),
                scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                **food_mat
            )
            self.food_pos = pos
        else:
            # Win condition - board is full
            self.trigger_game_over()

    def set_direction(self, new_dir):
        # Prevent reversing into yourself
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def trigger_game_over(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.text = 'Press R to restart'
        restart_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return

        self.timer += dt
        if self.timer < self.move_interval:
            return

        self.timer = 0
        self.direction = self.next_direction

        # Calculate new head position
        hx, hz = self.snake[0]
        dx, dz = self.direction
        new_head = (hx + dx, hz + dz)

        # Check wall collision
        nx, nz = new_head
        if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
            self.trigger_game_over()
            return

        # Check self collision
        if new_head in self.snake:
            self.trigger_game_over()
            return

        # Move snake
        self.snake.insert(0, new_head)

        # Check food
        ate = False
        if new_head == self.food_pos:
            self.score += 1
            ate = True
            score_text.text = f'Score: {self.score}'
            # Increase speed
            self.move_interval = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            self.spawn_food()

        if not ate:
            self.snake.pop()

        # Update visuals
        # Remove excess entities if needed
        while len(self.snake_entities) < len(self.snake):
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                **snake_body_mat
            )
            self.snake_entities.append(e)

        for i, (gx, gz) in enumerate(self.snake):
            e = self.snake_entities[i]
            e.position = self.grid_to_world(gx, gz)
            if i == 0:
                e.color = color.rgb(255, 215, 0)
            else:
                e.color = color.rgb(0, 180, 0)

# --- Input handling ---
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

# --- Initialize game ---
game = SnakeGame()

def update():
    game.update(time.dt)

app.run()
