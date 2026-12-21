from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.green
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
SNAKE_HEAD_COLOR = color.rgb(0, 200, 0)
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

Direction = Vec3

UP = Vec3(0, 0, 1)
DOWN = Vec3(0, 0, -1)
LEFT = Vec3(-1, 0, 0)
RIGHT = Vec3(1, 0, 0)

OPPOSITE = {
    UP: DOWN,
    DOWN: UP,
    LEFT: RIGHT,
    RIGHT: LEFT
}

class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.score_text = None
        self.game_over_text = None
        self.restart_text = None
        self.init()

    def init(self):
        self.create_board()
        self.create_walls()
        self.reset()

    def create_board(self):
        board = Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            position=(0, -0.05, 0),
            color=color.rgb(34, 120, 34),
            texture='white_cube'
        )
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x + z) % 2 == 0:
                    Entity(
                        model='cube',
                        scale=(CELL_SIZE, 0.02, CELL_SIZE),
                        position=self.grid_to_world(x, z),
                        color=color.rgb(40, 130, 40)
                    )

    def create_walls(self):
        wall_height = 0.5
        half = GRID_SIZE * CELL_SIZE / 2
        for i in range(GRID_SIZE + 1):
            pos = -half + i * CELL_SIZE
            Entity(
                model='cube',
                scale=(GRID_SIZE * CELL_SIZE + CELL_SIZE, wall_height, 0.2),
                position=(0, wall_height / 2, -half - 0.1),
                color=WALL_COLOR
            )
            Entity(
                model='cube',
                scale=(GRID_SIZE * CELL_SIZE + CELL_SIZE, wall_height, 0.2),
                position=(0, wall_height / 2, half + 0.1),
                color=WALL_COLOR
            )
            Entity(
                model='cube',
                scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + CELL_SIZE),
                position=(-half - 0.1, wall_height / 2, 0),
                color=WALL_COLOR
            )
            Entity(
                model='cube',
                scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + CELL_SIZE),
                position=(half + 0.1, wall_height / 2, 0),
                color=WALL_COLOR
            )

    def grid_to_world(self, gx, gz):
        offset = (GRID_SIZE - 1) * CELL_SIZE / 2
        wx = gx * CELL_SIZE - offset
        wz = gz * CELL_SIZE - offset
        return (wx, 0.5, wz)

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

        if self.food_entity:
            destroy(self.food_entity)
        if self.score_text:
            destroy(self.score_text)
        if self.game_over_text:
            destroy(self.game_over_text)
        if self.restart_text:
            destroy(self.restart_text)

        self.game_over = False
        self.score = 0
        self.speed = BASE_SPEED
        self.direction = RIGHT
        self.next_direction = RIGHT
        self.move_timer = 0
        self.grow_pending = 0

        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        for i in range(3):
            gx = start_x - i
            gz = start_z
            seg = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=self.grid_to_world(gx, gz),
                color=SNAKE_HEAD_COLOR if i == 0 else SNAKE_COLOR
            )
            self.snake_entities.append(seg)

        self.snake_grid = [(start_x - i, start_z) for i in range(3)]

        self.spawn_food()
        self.update_score_text()

    def spawn_food(self):
        occupied = set(self.snake_grid)
        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free_cells.append((x, z))
        if not free_cells:
            self.end_game()
            return
        pos = random.choice(free_cells)
        self.food_pos = pos
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=self.grid_to_world(*pos),
            color=FOOD_COLOR
        )

    def update_score_text(self):
        if self.score_text:
            destroy(self.score_text)
        self.score_text = Text(
            text=f'Score: {self.score}',
            position=(-0.85, 0.45),
            scale=2,
            color=color.white
        )

    def end_game(self):
        self.game_over = True
        self.game_over_text = Text(
            text='GAME OVER',
            position=(0, 0.05),
            anchor='center',
            scale=4,
            color=color.red
        )
        self.restart_text = Text(
            text='Press R to restart',
            position=(0, -0.1),
            anchor='center',
            scale=2,
            color=color.white
        )

    def get_head_grid(self):
        return self.snake_grid[0]

    def move_snake(self):
        self.direction = self.next_direction
        head_x, head_z = self.snake_grid[0]
        dx, _, dz = int(self.direction.x), 0, int(self.direction.z)
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_z) in self.snake_grid:
            self.end_game()
            return

        self.snake_grid.insert(0, (new_x, new_z))

        ate = (new_x == self.food_pos[0] and new_z == self.food_pos[1])
        if ate:
            self.score += 10
            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            self.grow_pending = 1
            self.update_score_text()
            self.spawn_food()

        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            self.snake_grid.pop()

        for i, entity in enumerate(self.snake_entities):
            if i < len(self.snake_grid):
                entity.position = self.grid_to_world(*self.snake_grid[i])

        while len(self.snake_entities) < len(self.snake_grid):
            idx = len(self.snake_entities)
            seg = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=self.grid_to_world(*self.snake_grid[idx]),
                color=SNAKE_HEAD_COLOR if idx == 0 else SNAKE_COLOR
            )
            self.snake_entities.append(seg)

        if len(self.snake_entities) > len(self.snake_grid):
            for e in self.snake_entities[len(self.snake_grid):]:
                destroy(e)
            self.snake_entities = self.snake_entities[:len(self.snake_grid)]

        for i, entity in enumerate(self.snake_entities):
            if i == 0:
                entity.color = SNAKE_HEAD_COLOR
            else:
                entity.color = SNAKE_COLOR

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.reset()
            return

        if key in ('up', 'w'):
            if self.direction != DOWN:
                self.next_direction = UP
        elif key in ('down', 's'):
            if self.direction != UP:
                self.next_direction = DOWN
        elif key in ('left', 'a'):
            if self.direction != RIGHT:
                self.next_direction = LEFT
        elif key in ('right', 'd'):
            if self.direction != LEFT:
                self.next_direction = RIGHT

    def update(self):
        if self.game_over:
            return

        self.move_timer += time.dt
        if self.move_timer >= self.speed:
            self.move_timer = 0
            self.move_snake()

        if self.food_entity:
            self.food_entity.rotation_y += 90 * time.dt
            self.food_entity.y = 0.5 + 0.1 * sin(time.time() * 3)

game = SnakeGame()

def update():
    pass

app.run()
