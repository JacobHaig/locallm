from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
HALF = GRID_SIZE // 2

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)

Direction3 = Vec3
Direction2 = Vec2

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
    'color': color.rgb(255, 50, 50),
    'shader': lit_with_shadows_shader
}
wall_mat = {
    'color': color.rgb(100, 70, 40),
    'shader': lit_with_shadows_shader
}

# --- Build floor with checkerboard ---
floor_entities = []
for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        c = color.rgb(50, 120, 50) if (x + z) % 2 == 0 else color.rgb(34, 100, 34)
        tile = Entity(
            model='cube',
            scale=(CELL_SIZE, 0.05, CELL_SIZE),
            position=(x - HALF + 0.5, -0.025, z - HALF + 0.5),
            color=c,
            shader=lit_with_shadows_shader
        )
        floor_entities.append(tile)

# --- Walls ---
wall_height = 0.6
wall_thickness = 0.3
for i in range(GRID_SIZE):
    # North and South walls
    Entity(model='cube', scale=(CELL_SIZE, wall_height, wall_thickness),
           position=(i - HALF + 0.5, wall_height / 2, -HALF - wall_thickness / 2),
           color=color.rgb(100, 70, 40), shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(CELL_SIZE, wall_height, wall_thickness),
           position=(i - HALF + 0.5, wall_height / 2, HALF + wall_thickness / 2),
           color=color.rgb(100, 70, 40), shader=lit_with_shadows_shader)
    # East and West walls
    Entity(model='cube', scale=(wall_thickness, wall_height, CELL_SIZE),
           position=(-HALF - wall_thickness / 2, wall_height / 2, i - HALF + 0.5),
           color=color.rgb(100, 70, 40), shader=lit_with_shadows_shader)
    Entity(model='cube', scale=(wall_thickness, wall_height, CELL_SIZE),
           position=(HALF + wall_thickness / 2, wall_height / 2, i - HALF + 0.5),
           color=color.rgb(100, 70, 40), shader=lit_with_shadows_shader)

# --- UI ---
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='VeraMono.ttf')
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.gray)
game_over_text = Text(text='', position=(0, 0.05), scale=3, color=color.red,
                      origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow,
                    origin=(0, 0), enabled=False)

# --- Lighting ---
DirectionalLight(y=30, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.3)

# --- Game State ---
class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        # Clear old entities
        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                destroy(e)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        self.snake_entities = []
        self.snake = [(HALF, HALF), (HALF - 1, HALF), (HALF - 2, HALF)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.base_speed = 0.2
        self.move_timer = 0
        self.speed_level = 1

        game_over_text.enabled = False
        restart_text.enabled = False

        self._create_snake_visuals()
        self.spawn_food()
        self.update_ui()

    def _create_snake_visuals(self):
        for i, (x, z) in enumerate(self.snake):
            if i == 0:
                e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                           position=(x - HALF + 0.5, CELL_SIZE * 0.45, z - HALF + 0.5),
                           color=color.rgb(255, 215, 0), shader=lit_with_shadows_shader)
            else:
                e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                           position=(x - HALF + 0.5, CELL_SIZE * 0.425, z - HALF + 0.5),
                           color=color.lerp(color.rgb(0, 200, 0), color.rgb(0, 120, 0),
                                           i / max(len(self.snake) - 1, 1)),
                           shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                if (x, z) not in occupied]
        if not free:
            self.win()
            return
        self.food_pos = random.choice(free)
        fx, fz = self.food_pos
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(fx - HALF + 0.5, CELL_SIZE * 0.35, fz - HALF + 0.5),
            color=color.rgb(255, 50, 50),
            shader=lit_with_shadows_shader
        )
        self.food_entity.rotation_y = 45

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        game_over_text.color = color.gold
        game_over_text.enabled = True
        restart_text.enabled = True

    def update_ui(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.speed_level}'

    def get_speed(self):
        return max(0.06, self.base_speed - (self.speed_level - 1) * 0.012)

    def change_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_head = (head_x + dx, head_z + dz)
        nx, nz = new_head

        # Wall collision
        if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
            self.end_game()
            return

        # Self collision (exclude tail which will move, unless growing)
        new_snake = [new_head] + list(self.snake)
        if new_head in self.snake[1:]:
            # Check if tail is moving away (not eating)
            if new_head != self.snake[-1]:
                self.end_game()
                return

        ate = (new_head == self.food_pos)

        if not ate:
            new_snake = new_snake[:-1]  # Remove tail

        self.snake = new_snake

        if ate:
            self.score += 10
            self.speed_level = 1 + self.score // 50
            self.spawn_food()

        self.update_ui()
        self._update_visuals()

    def _update_visuals(self):
        # Destroy old and recreate (simple approach)
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        self._create_snake_visuals()

        # Animate food
        if hasattr(self, 'food_entity') and self.food_entity:
            self.food_entity.rotation_y += 2

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.color = color.red
        game_over_text.enabled = True
        restart_text.enabled = True

game = SnakeGame()

# --- Input ---
def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        game.change_direction((0, -1))
    elif key in ('down arrow', 's'):
        game.change_direction((0, 1))
    elif key in ('left arrow', 'a'):
        game.change_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.change_direction((1, 0))

# --- Update loop ---
def update():
    if game.game_over:
        return

    game.move_timer += time.dt
    speed = game.get_speed()
    if game.move_timer >= speed:
        game.move_timer = 0
        game.step()

    # Gentle food rotation
    if hasattr(game, 'food_entity') and game.food_entity:
        game.food_entity.rotation_y += time.dt * 90

app.run()
