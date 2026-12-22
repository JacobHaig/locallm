from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_BASE = 0.25
SPEED_MIN = 0.08

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)

Direction = Vec3
DIRS = {
    'up': Direction(0, 0, 1),
    'down': Direction(0, 0, -1),
    'left': Direction(-1, 0, 0),
    'right': Direction(1, 0, 0),
}

class SnakeGame:
    def __init__(self):
        self.snake = []
        self.direction = DIRS['up']
        self.next_direction = DIRS['up']
        self.food = None
        self.food_entity = None
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.speed = SPEED_BASE
        self.snake_entities = []
        self.board = None
        self.walls = []
        self.score_text = None
        self.game_over_text = None
        self.setup()

    def setup(self):
        self.create_board()
        self.create_walls()
        self.snake = [
            Vec3(10, 0, 10),
            Vec3(10, 0, 9),
            Vec3(10, 0, 8),
        ]
        self.direction = DIRS['up']
        self.next_direction = DIRS['up']
        self.score = 0
        self.game_over = False
        self.speed = SPEED_BASE
        self.move_timer = 0
        self.create_snake_visuals()
        self.spawn_food()
        self.update_score_text()

    def create_board(self):
        if self.board:
            destroy(self.board)
        self.board = Entity(
            model='square',
            texture='white_cube',
            color=color.dark_gray,
            scale=(GRID_SIZE * CELL_SIZE, GRID_SIZE * CELL_SIZE, 1),
            rotation=(90, 0, 0),
            position=(0, -0.01, 0),
            texture_scale=(GRID_SIZE, GRID_SIZE),
        )
        for x in range(GRID_SIZE + 1):
            Entity(
                model='cube',
                color=color.gray,
                position=(x * CELL_SIZE - GRID_SIZE * CELL_SIZE / 2, 0.01, 0),
                scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE),
                rotation=(0, 0, 0),
            )
        for z in range(GRID_SIZE + 1):
            Entity(
                model='cube',
                color=color.gray,
                position=(0, 0.01, z * CELL_SIZE - GRID_SIZE * CELL_SIZE / 2),
                scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02),
            )

    def create_walls(self):
        for w in self.walls:
            destroy(w)
        self.walls = []
        half = GRID_SIZE * CELL_SIZE / 2
        wall_color = color.maroon
        wall_h = 0.5
        wall_t = 0.15
        walls_data = [
            ((0, wall_h / 2, -half - wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
            ((0, wall_h / 2, half + wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
            ((-half - wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE)),
            ((half + wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE)),
        ]
        for pos, scale in walls_data:
            w = Entity(model='cube', color=wall_color, position=pos, scale=scale)
            self.walls.append(w)

    def grid_to_world(self, pos):
        x = pos.x * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2
        z = pos.z * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2
        return Vec3(x, 0.5, z)

    def create_snake_visuals(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        for i, seg in enumerate(self.snake):
            if i == 0:
                c = color.lime
            else:
                c = color.green
            e = Entity(
                model='cube',
                color=c,
                position=self.grid_to_world(seg),
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            )
            self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set((s.x, s.z) for s in self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free_cells.append(Vec3(x, 0, z))
        if free_cells:
            self.food = random.choice(free_cells)
            if self.food_entity:
                destroy(self.food_entity)
            self.food_entity = Entity(
                model='cube',
                color=color.red,
                position=self.grid_to_world(self.food),
                scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            )

    def update_score_text(self):
        if self.score_text:
            destroy(self.score_text)
        self.score_text = Text(
            text=f'Score: {self.score}',
            position=(-0.85, 0.45),
            scale=2,
            color=color.white,
        )

    def show_game_over(self):
        if self.game_over_text:
            destroy(self.game_over_text)
        self.game_over_text = Text(
            text='GAME OVER\nPress R to restart',
            position=(0, 0),
            scale=3,
            color=color.red,
            anchor_center=True,
        )

    def set_direction(self, new_dir):
        opposite = self.direction * -1
        if new_dir != opposite:
            self.next_direction = new_dir

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head = self.snake[0] + self.direction

        if head.x < 0 or head.x >= GRID_SIZE or head.z < 0 or head.z >= GRID_SIZE:
            self.game_over = True
            self.show_game_over()
            return

        if head in self.snake:
            self.game_over = True
            self.show_game_over()
            return

        self.snake.insert(0, head)

        if head == self.food:
            self.score += 1
            self.speed = max(SPEED_MIN, SPEED_BASE - self.score * 0.008)
            self.update_score_text()
            self.spawn_food()
        else:
            removed = self.snake.pop()
            if len(self.snake_entities) > len(self.snake):
                destroy(self.snake_entities[-1])
                self.snake_entities.pop()

        self.update_visuals()

    def update_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            e = Entity(
                model='cube',
                color=color.green,
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            )
            self.snake_entities.append(e)

        for i, seg in enumerate(self.snake):
            self.snake_entities[i].position = self.grid_to_world(seg)
            if i == 0:
                self.snake_entities[i].color = color.lime
            else:
                self.snake_entities[i].color = color.green

    def update(self, time):
        if self.game_over:
            return
        self.move_timer += time
        if self.move_timer >= self.speed:
            self.move_timer = 0
            self.step()

    def restart(self):
        if self.game_over_text:
            destroy(self.game_over_text)
            self.game_over_text = None
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None
        self.snake = []
        self.setup()


game = SnakeGame()


def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction(DIRS['up'])
    elif key in ('down arrow', 's'):
        game.set_direction(DIRS['down'])
    elif key in ('left arrow', 'a'):
        game.set_direction(DIRS['left'])
    elif key in ('right arrow', 'd'):
        game.set_direction(DIRS['right'])
    elif key == 'r':
        game.restart()


app.run()
