from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.003

Direction = {
    'up': Vec3(0, 0, 1),
    'down': Vec3(0, 0, -1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0)
}

OPPOSITE = {
    'up': 'down',
    'down': 'up',
    'left': 'right',
    'right': 'left'
}

KEY_MAP = {
    'w': 'up', 'up arrow': 'up',
    's': 'down', 'down arrow': 'down',
    'a': 'left', 'left arrow': 'left',
    'd': 'right', 'right arrow': 'right'
}


class SnakeGame:
    def __init__(self):
        self.snake = []
        self.direction = 'right'
        self.next_direction = 'right'
        self.food = None
        self.food_entity = None
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.move_interval = SPEED_START
        self.snake_entities = []
        self.grid_lines = []
        self.score_text = None
        self.game_over_text = None
        self.restart_text = None
        self.speed_text = None
        self.board = None
        self.walls = []
        self.setup_scene()
        self.reset_game()

    def setup_scene(self):
        Sky(color=color.rgb(40, 40, 60))

        camera.position = (0, 22, -18)
        camera.rotation = (50, 0, 0)
        camera.fov = 60

        DirectionalLight(position=(5, 20, -5), shadows=True, rotation=(50, -30, 0),
                         color=color.rgb(255, 255, 240), intensity=1.5)
        AmbientLight(color=color.rgb(80, 80, 120), intensity=0.5)

        self.board = Entity(
            model='cube',
            position=(0, -0.05, 0),
            scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            color=color.rgb(34, 85, 34),
            texture='white_cube',
            collider='box'
        )

        self.create_grid_lines()
        self.create_walls()

        self.score_text = Text(
            text='Score: 0',
            position=(-0.85, 0.45, -1),
            scale=2,
            color=color.white,
            anchor='left'
        )

        self.speed_text = Text(
            text='',
            position=(-0.85, 0.38, -1),
            scale=1.5,
            color=color.rgb(200, 200, 200),
            anchor='left'
        )

        self.game_over_text = Text(
            text='',
            position=(0, 0.05, -1),
            scale=4,
            color=color.red,
            anchor='center'
        )

        self.restart_text = Text(
            text='',
            position=(0, -0.1, -1),
            scale=2,
            color=color.yellow,
            anchor='center'
        )

    def create_grid_lines(self):
        half = GRID_SIZE * CELL_SIZE / 2
        for i in range(GRID_SIZE + 1):
            pos = -half + i * CELL_SIZE
            Entity(
                model='cube',
                position=(pos, 0.01, 0),
                scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
                color=color.rgb(50, 120, 50)
            )
            Entity(
                model='cube',
                position=(0, 0.01, pos),
                scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
                color=color.rgb(50, 120, 50)
            )

    def create_walls(self):
        half = GRID_SIZE * CELL_SIZE / 2
        wall_height = 0.5
        wall_thickness = 0.2
        wall_color = color.rgb(100, 100, 100)

        positions = [
            ((0, wall_height / 2, half + wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
            ((0, wall_height / 2, -half - wall_thickness / 2), (GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness)),
            ((half + wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
            ((-half - wall_thickness / 2, wall_height / 2, 0), (wall_thickness, wall_height, GRID_SIZE * CELL_SIZE)),
        ]

        for pos, scale in positions:
            Entity(
                model='cube',
                position=pos,
                scale=scale,
                color=wall_color,
                collider='box'
            )

    def grid_to_world(self, gx, gz):
        half = GRID_SIZE * CELL_SIZE / 2
        wx = -half + gx * CELL_SIZE + CELL_SIZE / 2
        wz = -half + gz * CELL_SIZE + CELL_SIZE / 2
        return (wx, CELL_SIZE / 2, wz)

    def reset_game(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()

        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = []
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        for i in range(3):
            self.snake.append((start_x - i, start_z))

        self.direction = 'right'
        self.next_direction = 'right'
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.move_interval = SPEED_START

        self.game_over_text.text = ''
        self.restart_text.text = ''

        self.update_score_display()
        self.create_snake_visuals()
        self.spawn_food()

    def create_snake_visuals(self):
        for i, (gx, gz) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gz)
            if i == 0:
                head_color = color.rgb(0, 200, 0)
                scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
            else:
                t = i / max(len(self.snake), 1)
                g = int(180 - t * 80)
                body_color = color.rgb(0, g, 0)
                scale = (CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8)

            entity = Entity(
                model='cube',
                position=pos,
                scale=scale,
                color=head_color if i == 0 else body_color
            )
            self.snake_entities.append(entity)

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free_cells.append((x, z))

        if not free_cells:
            self.end_game()
            return

        self.food = random.choice(free_cells)
        pos = self.grid_to_world(*self.food)

        if self.food_entity:
            self.food_entity.position = pos
        else:
            self.food_entity = Entity(
                model='cube',
                position=pos,
                scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                color=color.red
            )

    def update_score_display(self):
        self.score_text.text = f'Score: {self.score}'
        speed_pct = int((SPEED_START - self.move_interval) / (SPEED_START - SPEED_MIN) * 100)
        self.speed_text.text = f'Speed: {max(0, min(100, speed_pct))}%'

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER'
        self.restart_text.text = 'Press R to restart'

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.reset_game()
            return

        if key in KEY_MAP:
            new_dir = KEY_MAP[key]
            if new_dir != OPPOSITE[self.direction]:
                self.next_direction = new_dir

    def update(self):
        if self.game_over:
            return

        self.move_timer += time.dt

        if self.food_entity:
            self.food_entity.rotation_y += time.dt * 90
            self.food_entity.y = CELL_SIZE / 2 + 0.1 * abs(sin(time.time * 3))

        if self.move_timer >= self.move_interval:
            self.move_timer = 0
            self.step()

    def step(self):
        self.direction = self.next_direction

        head_x, head_z = self.snake[0]
        dx, dz = Direction[self.direction].x, Direction[self.direction].z
        new_x = head_x + int(dx)
        new_z = head_z + int(dz)

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        new_head = (new_x, new_z)

        if new_head in self.snake[1:]:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        ate = False
        if new_head == self.food:
            self.score += 10
            ate = True
            self.move_interval = max(SPEED_MIN, self.move_interval - SPEED_INCREMENT)
            self.update_score_display()

        if not ate:
            self.snake.pop()

        self.update_snake_visuals()

        if ate:
            self.spawn_food()

    def update_snake_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            i = len(self.snake_entities)
            t = i / max(len(self.snake), 1)
            g = int(180 - t * 80)
            body_color = color.rgb(0, g, 0)
            entity = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                color=body_color
            )
            self.snake_entities.append(entity)

        for i, entity in enumerate(self.snake_entities):
            if i < len(self.snake):
                gx, gz = self.snake[i]
                pos = self.grid_to_world(gx, gz)
                entity.position = pos
                entity.enabled = True
                if i == 0:
                    entity.color = color.rgb(0, 200, 0)
                    entity.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
                else:
                    t = i / max(len(self.snake), 1)
                    g = int(180 - t * 80)
                    entity.color = color.rgb(0, g, 0)
                    entity.scale = (CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8)
            else:
                entity.enabled = False


def sin(x):
    import math
    return math.sin(x)


game = SnakeGame()
app.run()
