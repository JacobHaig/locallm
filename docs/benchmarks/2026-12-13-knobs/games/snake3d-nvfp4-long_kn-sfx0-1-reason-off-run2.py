from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader,
    receive_cullback=True
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 150, 50),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.rgb(50, 150, 50),
        parent=grid_lines
    )

for x in range(GRID_SIZE):
    for z in range(GRID_SIZE):
        if x == 0 or x == GRID_SIZE - 1 or z == 0 or z == GRID_SIZE - 1:
            wx = (x - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            wz = (z - GRID_SIZE // 2 + 0.5) * CELL_SIZE
            if x == 0 or x == GRID_SIZE - 1:
                Entity(
                    model='cube',
                    scale=(CELL_SIZE, 0.8, CELL_SIZE),
                    position=(wx, 0.4, wz),
                    color=color.rgb(100, 60, 30),
                    shader=lit_with_shadows_shader
                )
            if z == 0 or z == GRID_SIZE - 1:
                Entity(
                    model='cube',
                    scale=(CELL_SIZE, 0.8, CELL_SIZE),
                    position=(wx, 0.4, wz),
                    color=color.rgb(100, 60, 30),
                    shader=lit_with_shadows_shader
                )

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=2,
    color=color.white
)

game_over_text = Text(
    text='',
    position=(0, 0.05),
    scale=3,
    color=color.red,
    origin=(0, 0),
    enabled=False
)

restart_text = Text(
    text='',
    position=(0, -0.05),
    scale=2,
    color=color.yellow,
    origin=(0, 0),
    enabled=False
)

class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.speed = INITIAL_SPEED
        self.game_over = False
        self.move_timer = 0.0

        game_over_text.enabled = False
        restart_text.enabled = False
        score_text.text = 'Score: 0'

        head_x, head_z = self.snake[0]
        head = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=self.grid_to_world(head_x, head_z),
            color=color.rgb(0, 200, 0),
            shader=lit_with_shadows_shader
        )
        self.snake_entities.append(head)

        self.spawn_food()

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        return (wx, CELL_SIZE * 0.45, wz)

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(1, GRID_SIZE - 1):
            for z in range(1, GRID_SIZE - 1):
                if (x, z) not in occupied:
                    free_cells.append((x, z))
        if free_cells:
            fx, fz = random.choice(free_cells)
            self.food_pos = (fx, fz)
            if self.food_entity:
                destroy(self.food_entity)
            self.food_entity = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                position=self.grid_to_world(fx, fz),
                color=color.rgb(255, 50, 50),
                shader=lit_with_shadows_shader
            )

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        interval = 1.0 / self.speed

        if self.move_timer >= interval:
            self.move_timer -= interval
            self.step()

    def step(self):
        self.direction = self.next_direction
        dx, dz = self.direction
        head_x, head_z = self.snake[0]
        new_x = head_x + dx
        new_z = head_z + dz

        # Wall collision (outer border)
        if new_x <= 0 or new_x >= GRID_SIZE - 1 or new_z <= 0 or new_z >= GRID_SIZE - 1:
            self.end_game()
            return

        # Self collision
        if (new_x, new_z) in self.snake:
            self.end_game()
            return

        # Move snake
        self.snake.insert(0, (new_x, new_z))

        # Check food
        ate = False
        if (new_x, new_z) == self.food_pos:
            ate = True
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = min(MAX_SPEED, INITIAL_SPEED + self.score * SPEED_INCREMENT)
            self.spawn_food()

        if not ate:
            self.snake.pop()

        # Update visuals
        self.update_visuals()

    def update_visuals(self):
        # Remove excess entities
        while len(self.snake_entities) < len(self.snake):
            idx = len(self.snake_entities)
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                position=(0, 0, 0),
                color=color.rgb(0, 160, 0),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        while len(self.snake_entities) > len(self.snake):
            destroy(self.snake_entities.pop())

        for i, (gx, gz) in enumerate(self.snake):
            entity = self.snake_entities[i]
            entity.position = self.grid_to_world(gx, gz)
            if i == 0:
                entity.color = color.rgb(0, 220, 0)
                entity.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
            else:
                shade = max(80, 180 - i * 3)
                entity.color = color.rgb(0, shade, 0)
                entity.scale = (CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.text = 'Press R to restart'
        restart_text.enabled = True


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


def update(dt):
    game.update(dt)


app.run()
