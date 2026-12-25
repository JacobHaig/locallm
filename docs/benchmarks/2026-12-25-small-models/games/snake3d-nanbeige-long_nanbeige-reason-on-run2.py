from ursina import *
import random
import time

GRID_SIZE = 20
CELL_SIZE = 1.0
BOARD_CENTER = (GRID_SIZE - 1) / 2.0

def cell_pos(col, row):
    return Vec3((col - BOARD_CENTER) * CELL_SIZE,
                (row - BOARD_CENTER) * CELL_SIZE, 0)

class SnakeGame:
    def __init__(self):
        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.snake_entities = []
        self.dir_x, self.dir_y = 1, 0
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.move_interval = 0.18
        self.food = None
        self.food_entity = None

        self.score_label = HTMLLabel("Score: 0", position=(0, 3.0, 12), scale=0.6)
        self.game_over_label = HTMLLabel("Game Over", position=(0, 3.8, 12), scale=0.6)

        self.setup_scene()
        self.spawn_food()
        self.update_snake_entities()

    def setup_scene(self):
        # Board base
        board = Entity(
            Position=(0, -BOARD_CENTER - 0.5 * CELL_SIZE, 0),
            Scale=(GRID_SIZE * CELL_SIZE, 0.2, GRID_SIZE * CELL_SIZE),
            Color=color.dark_blue
        )
        scene.add(board)

        # Grid lines
        for i in range(GRID_SIZE + 1):
            y = (i - BOARD_CENTER) * CELL_SIZE
            scene.add(Line(start=Vec3(-10, y, 0), end=Vec3(10, y, 0),
                           color=color.light_blue, width=0.03))
            x = (i - BOARD_CENTER) * CELL_SIZE
            scene.add(Line(start=Vec3(x, -10, 0), end=Vec3(x, 10, 0),
                           color=color.light_blue, width=0.03))

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = [
            (c, r) for c in range(GRID_SIZE)
            for r in range(GRID_SIZE)
            if (c, r) not in occupied
        ]
        if not free_cells:
            return

        self.food = random.choice(free_cells)
        pos = cell_pos(*self.food)

        if self.food_entity is not None:
            self.food_entity.remove()

        self.food_entity = Entity(
            Position=pos,
            Scale=CELL_SIZE * 1.2,
            Color=color.orange,
            render_trigger=True
        )

    def update_snake_entities(self):
        for ent in self.snake_entities:
            ent.remove()
        self.snake_entities = []

        for col, row in self.snake:
            ent = Entity(
                Position=cell_pos(col, row),
                Scale=CELL_SIZE,
                Color=color.lime,
                render_trigger=True
            )
            self.snake_entities.append(ent)
            scene.add(ent)

    def update(self, dt):
        if self.game_over:
            self.score_label.text = f"Score: {self.score}"
            return

        # Steering with arrow keys and WASD
        new_dir = None
        if keys.left or keys.a:
            new_dir = (-1, 0)
        if keys.right or keys.d:
            new_dir = (1, 0)
        if keys.up or keys.w:
            new_dir = (0, -1)
        if keys.down or keys.s:
            new_dir = (0, 1)

        if new_dir is not None:
            # Prevent reversing directly into the current direction
            if not (new_dir == (-self.dir_x, -self.dir_y)):
                self.dir_x, self.dir_y = new_dir

        # Gradually increase speed with score
        interval = max(0.025, 0.18 - (self.score / 200.0) * 0.16)
        self.move_interval = interval

        self.timer += dt

        while self.timer >= self.move_interval:
            self.move_step()
            self.timer -= self.move_interval

        self.score_label.text = f"Score: {self.score}"

    def move_step(self):
        if self.game_over:
            return

        head = self.snake[0]
        new_head = (head[0] + self.dir_x, head[1] + self.dir_y)

        # Wall collision
        if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
            self.game_over()
            return

        eating = (new_head == self.food)

        # Self collision; tail moves away on normal steps
        ignore_tail = not eating
        for i, cell in enumerate(self.snake):
            if cell == new_head:
                if ignore_tail and i == len(self.snake) - 1:
                    continue
                self.game_over()
                return

        # Advance snake
        self.snake.insert(0, new_head)
        if not eating:
            self.snake.pop()

        if eating:
            self.score += 1
            self.spawn_food()

        self.update_snake_entities()

    def game_over(self):
        self.game_over = True
        self.score_label.text = f"Score: {self.score}"
        self.game_over_label.text = f"Game Over! Score: {self.score}"
        if self.food_entity is not None:
            self.food_entity.remove()
            self.food_entity = None

    def reset(self):
        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.snake_entities = []
        self.dir_x, self.dir_y = 1, 0
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.move_interval = 0.18
        self.food = None
        self.food_entity = None

        self.score_label.text = "Score: 0"
        self.game_over_label.text = ""

        self.spawn_food()
        self.update_snake_entities()

if __name__ == "__main__":
    app = Ursina(title="3D Snake Game", window_width=1280, window_height=720, fog=True)
    game = SnakeGame()

    # Camera looking down at an angle onto the 20x20 board
    Camera(position=(0, 35, 25), target=(0, 0, 0), fov=70)

    window.on_key_press("r", game.reset)

    last_time = time.time()
    while True:
        dt = time.time() - last_time
        last_time = time.time()
        game.update(dt)
