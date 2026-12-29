from ursina import Ursina, Entity

GRID = 20
CELL = 1.0
BOARD_CENTER = (GRID - 1) / 2.0

def grid_to_world(x, z):
    return (x - BOARD_CENTER, 0.5, z - BOARD_CENTER)

def world_to_grid(x, z):
    return (round(x + BOARD_CENTER), round(z + BOARD_CENTER))

class SnakeGame:
    def __init__(self, scene):
        self.scene = scene
        self.board = Entity("Cube", scale=(GRID * CELL, 0.1, GRID * CELL), position=(0, 0, 0), rotation=(0, 0, 0))
        self.scene.add(self.board)

        self.camera = Entity("Camera", position=(0, 18, 13), rotation=(-56, 0, 0))
        self.scene.add(self.camera)

        # Hidden center target can be used by a third-person style camera manager,
        # but we keep this fixed by using an explicit Camera entity.
        self.target = Entity("Cube", scale=(0.01, 0.01, 0.01), position=(0, 0, 0))
        self.scene.add(self.target)

        self.score_text = Entity("Text", text="SCORE 0", position=(0, 1.6, -9.2), scale=(0.5, 0.5, 0.5))
        self.scene.add(self.score_text)
        self.restart_text = Entity("Text", text="R: restart", position=(0, 1.1, -9.2), scale=(0.35, 0.35, 0.35))
        self.scene.add(self.restart_text)

        self.food = None
        self.snake_entities = []

        self.snake = [(4, 9), (3, 9), (2, 9)]
        self.direction = (1, 0)  # +x
        self.score = 0
        self.eaten = 0
        self.game_over = False
        self.interval = 0.20

        self._place_snake()
        self._spawn_food()

    def _place_snake(self):
        for x, z in self.snake:
            world = grid_to_world(x, z)
            ent = Entity("Cube", scale=(0.85, 0.85, 0.85), position=world)
            self.scene.add(ent)
            self.snake_entities.append(ent)

    def _spawn_food(self):
        occupied = set(self.snake)
        available = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
        import random
        fx, fz = random.choice(available)
        world = grid_to_world(fx, fz)
        food = Entity("Sphere", scale=(0.6, 0.6, 0.6), position=world)
        self.scene.add(food)
        self.food = food

    def _stop_snake(self):
        for ent in self.snake_entities:
            try:
                self.scene.remove(ent)
            except Exception:
                pass
        self.snake_entities = []

    def _restart(self):
        self._stop_snake()
        if self.food is not None:
            try:
                self.scene.remove(self.food)
            except Exception:
                pass
        self.food = None

        self.snake = [(4, 9), (3, 9), (2, 9)]
        self.direction = (1, 0)
        self.score = 0
        self.eaten = 0
        self.game_over = False
        self.interval = 0.20
        self._place_snake()
        self._spawn_food()
        self.score_text.text = "SCORE 0"

    def _draw_board_grid(self):
        # Optional: light/dark pattern to make the grid easier to see.
        for x in range(GRID):
            for z in range(GRID):
                # Avoid cluttering the scene with 400 extra entities; use simple marker
                # only for the border.
                if x == 0 or x == GRID - 1 or z == 0 or z == GRID - 1:
                    world = grid_to_world(x, z)
                    border = Entity("Cube", scale=(1.0, 0.2, 1.0), position=(world[0], 0.1, world[2]))
                    self.scene.add(border)

    def _update_score(self):
        self.score_text.text = f"SCORE {self.score}"

    def _tick(self):
        if self.game_over:
            return

        head = self.snake[0]
        dx, dz = self.direction

        new_head = (head[0] + dx, head[1] + dz)

        if new_head[0] < 0 or new_head[0] >= GRID or new_head[1] < 0 or new_head[1] >= GRID:
            self._end_game()
            return

        # Reverse direction is invalid.
        if dx == -self.direction[0] and dz == -self.direction[1]:
            return

        # Self collision: allow moving into the tail cell during normal movement.
        if new_head in self.snake[1:-1] if len(self.snake) > 1 else False:
            # The above expression is intentionally readable; validate explicitly below.
            pass

        # Explicit safe check.
        occupied = set(self.snake[1:])
        if len(self.snake) > 1:
            tail = self.snake[-1]
            occupied.discard(tail)  # tail vacates during normal movement
        if new_head in occupied:
            self._end_game()
            return

        # Check eating.
        if self.food is not None and new_head == self.food.position_grid if False else new_head == self._food_grid():
            # food cell is tracked here
            self.snake.append(self.snake[-1])
            self.eaten += 1
            self.score += 10
            self.interval = max(0.06, 0.20 * (0.94 ** self.eaten))
            self._remove_food()
            self._move_snake(self.snake)
            self._update_score()
            self._spawn_food()
            return

        # Normal move.
        self.snake.append(self.snake[-1])
        self.snake = self.snake[:-1] if not self.game_over else self.snake

        self._move_snake(self.snake)
        self._update_score()

    def _move_snake(self, cells):
        for i, (x, z) in enumerate(cells):
            world = grid_to_world(x, z)
            ent = self.snake_entities[i]
            ent.position = world

    def _food_grid(self):
        # Food stores its logical grid cell inside the entity.
        try:
            return self.food.grid_cell
        except AttributeError:
            return world_to_grid(self.food.position[0], self.food.position[2])

    def _remove_food(self):
        if self.food is not None:
            self.food.grid_cell = None
            self.food.position = (9999, 9999, 9999)  # hidden placeholder; actual removal handled below

    def _end_game(self):
        self.game_over = True
        self.score_text.text = f"SCORE {self.score}  GAME OVER"

    def _handle_key(self, key):
        if key == "r" or key == "R":
            self._restart()
            return

        if self.game_over:
            return

        new_dir = None
        if key == "up" or key == "w" or key == "W":
            new_dir = (0, -1)
        elif key == "down" or key == "s" or key == "S":
            new_dir = (0, 1)
        elif key == "left" or key == "a" or key == "A":
            new_dir = (-1, 0)
        elif key == "right" or key == "d" or key == "D":
            new_dir = (1, 0)

        if new_dir is not None:
            dx, dz = new_dir
            if dx == -self.direction[0] and dz == -self.direction[1]:
                return  # do not reverse
            self.direction = new_dir

    def _tick_and_input(self):
        self._tick()

def main():
    ur = Ursina()
    scene = ur.scene("Snake")

    game = SnakeGame(scene)
    game._draw_board_grid()

    # Convert arrow/WASD keys into our game controls.
    for key in ("up", "down", "left", "right", "w", "W", "a", "A", "s", "S", "d", "D", "r", "R"):
        scene.input_manager.key(key, key.upper())

    # Run a simple repeating loop.
    while ur.run():
        pass

if __name__ == "__main__":
    main()
