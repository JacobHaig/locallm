import random
from ursina import Ursina, Entity, Camera, Text, Vec3, color

GRID = 20
START_INTERVAL = 0.25
MIN_INTERVAL = 0.08
SPEED_DECREASE = 0.004

class SnakeGame(Ursina):
    def __init__(self):
        super().__init__(title="3D Snake")
        self.camera.position = Vec3(0, 22, 18)
        self.camera.look_at(Vec3(0, 0, 0))
        self.camera.rotation = Vec3(0, 0, 0)

        # Board floor
        self.board = Entity(
            model="cube",
            scale=Vec3(GRID, 1, GRID),
            position=Vec3(0, -0.5, 0),
            color=color.rgb(0.15, 0.35, 0.15),
        )

        # Grid lines / border walls visual
        self.walls = []
        for i in range(-GRID // 2 - 1, GRID // 2 + 2):
            for j in range(-GRID // 2 - 1, GRID // 2 + 2):
                if abs(i) == GRID // 2 + 1 or abs(j) == GRID // 2 + 1:
                    w = Entity(
                        model="cube",
                        scale=Vec3(1, 1, 1),
                        position=Vec3(i, 0.5, j),
                        color=color.rgb(0.8, 0.8, 0.8),
                    )
                    self.walls.append(w)

        self.score_text = Text(
            text="Score: 0",
            position=Vec3(0.45, 0.45, 0),
            scale=1.2,
            origin=Vec3(0, 0),
            parent=self.camera.ui,
            color=color.white,
        )
        self.game_over_text = Text(
            text="GAME OVER\nPress R to Restart",
            position=Vec3(0, 0, 0),
            scale=2.0,
            origin=Vec3(0, 0),
            parent=self.camera.ui,
            color=color.red,
        )
        self.game_over_text.enabled = False

        self.reset_game()

    def reset_game(self):
        # Remove old snake entities
        for seg in getattr(self, "snake_entities", []):
            seg.destroy()
        self.snake_entities = []
        self.food_entity = None

        self.snake = [(0, 0), (-1, 0), (-2, 0)]
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.score = 0
        self.interval = START_INTERVAL
        self.timer = 0.0
        self.game_over = False
        self.game_over_text.enabled = False
        self.score_text.text = "Score: 0"

        for x, z in self.snake:
            self.add_segment(x, z)

        self.spawn_food()

    def add_segment(self, x, z):
        seg = Entity(
            model="cube",
            scale=Vec3(0.9, 0.9, 0.9),
            position=Vec3(x, 0.5, z),
            color=color.rgb(0.2, 0.9, 0.3),
        )
        self.snake_entities.append(seg)
        return seg

    def spawn_food(self):
        if self.food_entity:
            self.food_entity.destroy()
        occupied = set(self.snake)
        free = [
            (x, z)
            for x in range(-GRID // 2, GRID // 2)
            for z in range(-GRID // 2, GRID // 2)
            if (x, z) not in occupied
        ]
        if not free:
            self.game_over = True
            self.game_over_text.enabled = True
            return
        x, z = random.choice(free)
        self.food_pos = (x, z)
        self.food_entity = Entity(
            model="cube",
            scale=Vec3(0.9, 0.9, 0.9),
            position=Vec3(x, 0.5, z),
            color=color.red,
        )

    def step(self):
        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        new_x = head_x + int(self.direction.x)
        new_z = head_z + int(self.direction.z)
        new_pos = (new_x, new_z)

        # Wall collision
        if not (-GRID // 2 <= new_x < GRID // 2 and -GRID // 2 <= new_z < GRID // 2):
            self.do_game_over()
            return

        # Self collision
        if new_pos in self.snake:
            self.do_game_over()
            return

        self.snake.insert(0, new_pos)
        self.add_segment(new_x, new_z)

        if new_pos == self.food_pos:
            self.score += 1
            self.score_text.text = f"Score: {self.score}"
            self.interval = max(MIN_INTERVAL, self.interval - SPEED_DECREASE)
            self.spawn_food()
        else:
            # Remove tail
            tail = self.snake.pop()
            tail_entity = self.snake_entities.pop()
            tail_entity.destroy()

    def do_game_over(self):
        self.game_over = True
        self.game_over_text.enabled = True

    def update(self):
        if self.game_over:
            return
        self.timer += self.time.dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()

    def input(self, key):
        if key == "r" and self.game_over:
            self.reset_game()
            return
        if self.game_over:
            return

        # Prevent reversing into itself
        def set_dir(dx, dz):
            if not (dx == -self.direction.x and dz == -self.direction.z):
                self.next_direction = Vec3(dx, 0, dz)

        if key in ("up", "w"):
            set_dir(0, -1)
        elif key in ("down", "s"):
            set_dir(0, 1)
        elif key in ("left", "a"):
            set_dir(-1, 0)
        elif key in ("right", "d"):
            set_dir(1, 0)

SnakeGame()
