from ursina import *
import random

GRID_SIZE = 20
CELL = 1.0
START_INTERVAL = 0.35
MIN_INTERVAL = 0.08

class SnakeGame(Window):
    def __init__(self):
        super().__init__("3D Snake", resolution=(1280, 720), vsync=True)
        self.window.borderless = False

        # Camera looking down at an angle
        camera.position = (0, 26, 16)
        camera.look_at((0, 0, 0))
        camera.fov = 60

        # Board base
        self.board = Entity(
            model="plane",
            scale=(GRID_SIZE * CELL, GRID_SIZE * CELL),
            color=color.dark_gray,
            position=(0, -0.5, 0),
            origin=(0, 0, 0),
        )
        # Board border
        for i in range(GRID_SIZE + 1):
            for j in range(GRID_SIZE + 1):
                if i == 0 or i == GRID_SIZE or j == 0 or j == GRID_SIZE:
                    Entity(
                        model="cube",
                        scale=(CELL, 0.5, CELL),
                        color=color.red,
                        position=(-GRID_SIZE / 2 + i * CELL, 0, -GRID_SIZE / 2 + j * CELL),
                    )

        # Grid dots / tiles for visual reference
        self.tiles = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                tile = Entity(
                    model="cube",
                    scale=(0.9, 0.1, 0.9),
                    color=color.gray if (x + z) % 2 == 0 else color.dark_gray,
                    position=(-GRID_SIZE / 2 + x * CELL + 0.5, -0.45, -GRID_SIZE / 2 + z * CELL + 0.5),
                )
                self.tiles.append(tile)

        self.snake_entities = {}
        self.food_entity = None
        self.reset_game()

        # HUD
        self.score_text = Text("Score: 0", position=(-0.85, 0.85), origin=(-1, 1), scale=1.2, color=color.white)
        self.speed_text = Text("", position=(-0.85, 0.72), origin=(-1, 1), scale=0.8, color=color.yellow)
        self.game_over_text = Text("GAME OVER\nPress R to restart", position=(0, 0), origin=(0, 0), scale=2, color=color.red, enabled=False)
        self.help_text = Text("Arrows / WASD to move  |  R to restart", position=(0, -0.85), origin=(0, 0), scale=0.7, color=color.white)

    def world_pos(self, cell):
        x, z = cell
        return (-GRID_SIZE / 2 + x * CELL + 0.5, 0, -GRID_SIZE / 2 + z * CELL + 0.5)

    def reset_game(self):
        # Destroy old snake entities
        for ent in self.snake_entities.values():
            destroy(ent)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2), (GRID_SIZE // 2 - 1, GRID_SIZE // 2), (GRID_SIZE // 2 - 2, GRID_SIZE // 2)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.interval = START_INTERVAL

        self.game_over_text.enabled = False
        self.update_snake_visual()
        self.spawn_food()
        self.update_hud()

    def update_hud(self):
        self.score_text.text = f"Score: {self.score}"
        self.speed_text.text = f"Speed: {1.0 / self.interval:.1f} steps/sec"

    def update_snake_visual(self):
        # Remove entities no longer in snake
        current = set(self.snake)
        for cell in list(self.snake_entities.keys()):
            if cell not in current:
                destroy(self.snake_entities.pop(cell))
        # Add / update entities
        for idx, cell in enumerate(self.snake):
            if cell not in self.snake_entities:
                is_head = idx == 0
                ent = Entity(
                    model="cube",
                    scale=(0.9, 0.9, 0.9),
                    color=color.green if is_head else color.lime,
                    position=self.world_pos(cell),
                )
                self.snake_entities[cell] = ent
            else:
                self.snake_entities[cell].position = self.world_pos(cell)

    def spawn_food(self):
        free_cells = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in self.snake]
        if not free_cells:
            self.end_game()
            return
        cell = random.choice(free_cells)
        self.food_cell = cell
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model="cube",
            scale=(0.7, 0.7, 0.7),
            color=color.red,
            position=self.world_pos(cell),
        )

    def end_game(self):
        self.game_over = True
        self.game_over_text.enabled = True

    def step(self):
        if self.game_over:
            return
        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        new_head = (head_x + self.direction[0], head_z + self.direction[1])

        # Wall collision
        if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
            self.end_game()
            return
        # Self collision
        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if new_head == self.food_cell:
            self.score += 1
            self.interval = max(MIN_INTERVAL, START_INTERVAL - self.score * 0.012)
            self.spawn_food()
            self.update_hud()
        else:
            self.snake.pop()

        self.update_snake_visual()

    def update(self):
        if self.game_over:
            return
        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()

    def input(self, key):
        if key == 'r':
            self.reset_game()
            return
        if self.game_over:
            return

        # Prevent reversing into itself
        def try_set(new_dir):
            if new_dir != (-self.direction[0], -self.direction[1]) and new_dir != (-self.next_direction[0], -self.next_direction[1]):
                self.next_direction = new_dir

        if key in ('up', 'w'):
            try_set((0, 1))
        elif key in ('down', 's'):
            try_set((0, -1))
        elif key in ('left', 'a'):
            try_set((-1, 0))
        elif key in ('right', 'd'):
            try_set((1, 0))

if __name__ == "__main__":
    SnakeGame().run()
