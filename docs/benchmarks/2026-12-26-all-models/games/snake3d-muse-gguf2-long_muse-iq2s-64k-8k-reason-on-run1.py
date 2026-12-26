from ursina import *
import time
import random


GRID_SIZE = 20
INITIAL_INTERVAL = 0.30
MIN_INTERVAL = 0.08


class SnakeGame(Ursina):
    def __init__(self):
        super().__init__(title="3D Snake")

        camera.position = Vector3(0, 22, 22)
        camera.look_at(Vector3(0, 0, 0))
        camera.fov = 70

        DirectionalLight(rotation=Vector3(45, -45, 0))

        self.create_board()

        self.score_text = Text(
            text="Score: 0",
            parent=camera.ui,
            origin=(-1, -1),
            position=(-0.45, 0.42),
            scale=0.5,
            color=rgb(1, 1, 1),
        )
        self.help_text = Text(
            text="Arrow keys / WASD to move - R to restart",
            parent=camera.ui,
            origin=(0, 0),
            position=(0, -0.42),
            scale=0.35,
            color=rgb(1, 1, 1),
        )
        self.game_over_text = Text(
            text="Game Over!",
            parent=camera.ui,
            origin=(0, 0),
            position=(0, 0),
            scale=0.8,
            color=rgb(1, 0.3, 0.3),
            enabled=False,
        )

        self.segments = []
        self.positions = []
        self.food = None
        self.food_pos = None
        self.last_frame_time = time.time()

        self.reset_game()

    def create_board(self):
        for gx in range(GRID_SIZE):
            for gy in range(GRID_SIZE):
                if (gx + gy) % 2 == 0:
                    tile_color = rgb(0.18, 0.22, 0.18)
                else:
                    tile_color = rgb(0.12, 0.16, 0.12)
                Cube(
                    position=Vector3(gx - 9.5, 0, gy - 9.5),
                    scale=(0.96, 0.1, 0.96),
                    color=tile_color,
                )

        wall_color = rgb(0.8, 0.2, 0.2)
        Cube(position=Vector3(0, 0.5, -10.6), scale=(22.2, 1.0, 1.0), color=wall_color)
        Cube(position=Vector3(0, 0.5, 10.6), scale=(22.2, 1.0, 1.0), color=wall_color)
        Cube(position=Vector3(-10.6, 0.5, 0), scale=(1.0, 1.0, 22.2), color=wall_color)
        Cube(position=Vector3(10.6, 0.5, 0), scale=(1.0, 1.0, 22.2), color=wall_color)

    def world_pos(self, grid_pos):
        return Vector3(grid_pos[0] - 9.5, 0.5, grid_pos[1] - 9.5)

    def create_segment(self, grid_pos, is_head):
        if is_head:
            color = rgb(0.9, 0.9, 0.2)
        else:
            color = rgb(0.2, 0.8, 0.35)
        return Cube(
            position=self.world_pos(grid_pos),
            scale=(0.95, 0.95, 0.95),
            color=color,
        )

    def reset_game(self):
        for segment in self.segments:
            segment.destroy()
        if self.food is not None:
            self.food.destroy()

        self.segments = []
        self.positions = [(10, 10), (9, 10), (8, 10)]
        for i, pos in enumerate(self.positions):
            self.segments.append(self.create_segment(pos, i == 0))

        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.move_interval = INITIAL_INTERVAL
        self.timer = 0.0
        self.game_over = False
        self.last_frame_time = time.time()

        self.score_text.text = "Score: 0"
        self.game_over_text.enabled = False
        self.spawn_food()

    def spawn_food(self):
        if self.food is not None:
            self.food.destroy()

        while True:
            pos = (random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1))
            if pos not in self.positions:
                break

        self.food_pos = pos
        self.food = Cube(
            position=self.world_pos(pos),
            scale=(0.8, 0.8, 0.8),
            color=rgb(0.95, 0.25, 0.25),
        )

    def try_set_direction(self, new_direction):
        if new_direction == self.direction:
            return
        if new_direction == (-self.direction[0], -self.direction[1]):
            return
        self.next_direction = new_direction

    def set_game_over(self):
        self.game_over = True
        self.game_over_text.text = f"Game Over! Score: {self.score}\nPress R to restart"
        self.game_over_text.enabled = True

    def step(self):
        self.direction = self.next_direction
        head = self.positions[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])
        eating = self.food_pos is not None and new_head == self.food_pos

        if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
            self.set_game_over()
            return

        if eating:
            if new_head in self.positions:
                self.set_game_over()
                return
        else:
            if new_head in self.positions[:-1]:
                self.set_game_over()
                return

        if eating:
            self.score += 1
            self.score_text.text = f"Score: {self.score}"
            self.move_interval = max(MIN_INTERVAL, INITIAL_INTERVAL - self.score * 0.01)

            self.positions.insert(0, new_head)
            self.segments.insert(0, self.create_segment(new_head, True))
            if len(self.segments) > 1:
                self.segments[1].color = rgb(0.2, 0.8, 0.35)
            self.spawn_food()
        else:
            for i in range(len(self.segments) - 1, 0, -1):
                self.segments[i].position = self.segments[i - 1].position
            self.segments[0].position = self.world_pos(new_head)
            self.positions = [new_head] + self.positions[:-1]

    def update(self):
        if input.key_down("r"):
            self.reset_game()
            return

        if self.game_over:
            return

        if input.key_down("up") or input.key_down("w"):
            self.try_set_direction((0, -1))
        if input.key_down("down") or input.key_down("s"):
            self.try_set_direction((0, 1))
        if input.key_down("left") or input.key_down("a"):
            self.try_set_direction((-1, 0))
        if input.key_down("right") or input.key_down("d"):
            self.try_set_direction((1, 0))

        now = time.time()
        elapsed = now - self.last_frame_time
        self.last_frame_time = now
        self.timer += elapsed

        if self.timer >= self.move_interval:
            self.timer = 0.0
            self.step()


if __name__ == "__main__":
    SnakeGame().run()
