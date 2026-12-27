import random
from ursina import Ursina, Entity, Camera, Text, Vec3, color

GRID = 20
CELL = 1.0

class SnakeGame(Ursina):
    def __init__(self):
        super().__init__()
        self.title = "3D Snake"
        self.window.title = "3D Snake"

        Camera.position = Vec3(0, 22, 22)
        Camera.look_at(Vec3(0, 0, 0))
        Camera.rotation = Vec3(0, 0, 0)

        # Board floor
        board = Entity(parent=self.camera, position=Vec3(0, -0.5, 0), scale=Vec3(GRID, 1, GRID), color=color.rgb(0.15, 0.2, 0.15))
        board.model = "cube"

        # Checker tiles (visual grid)
        for x in range(GRID):
            for z in range(GRID):
                tile = Entity(parent=self.camera, position=Vec3(x - GRID / 2 + 0.5, -0.45, z - GRID / 2 + 0.5), scale=Vec3(0.95, 0.1, 0.95), color=color.rgb(0.2, 0.25, 0.2) if (x + z) % 2 == 0 else color.rgb(0.12, 0.17, 0.12))
                tile.model = "cube"

        # Walls
        wall_color = color.rgb(0.3, 0.3, 0.35)
        for pos, scale in [
            (Vec3(0, 0, -GRID / 2 - 0.5), Vec3(GRID + 2, 1, 1)),
            (Vec3(0, 0, GRID / 2 + 0.5), Vec3(GRID + 2, 1, 1)),
            (Vec3(-GRID / 2 - 0.5, 0, 0), Vec3(1, 1, GRID + 2)),
            (Vec3(GRID / 2 + 0.5, 0, 0), Vec3(1, 1, GRID + 2)),
        ]:
            w = Entity(parent=self.camera, position=pos, scale=scale, color=wall_color)
            w.model = "cube"

        # Food
        self.food = Entity(parent=self.camera, position=Vec3(0, 0.5, 0), scale=Vec3(0.8, 0.8, 0.8), color=color.red)
        self.food.model = "cube"

        # HUD
        self.score_text = Text(text="Score: 0", position=(0.35, 0.45, -1), scale=1.2, origin=(0.5, 0.5), color=color.white)
        self.info_text = Text(text="Arrows / WASD to move  |  R to restart", position=(0.35, 0.35, -1), scale=0.7, origin=(0.5, 0.5), color=color.white)
        self.game_over_text = Text(text="GAME OVER\nPress R to restart", position=(0.35, 0.0, -1), scale=2.0, origin=(0.5, 0.5), color=color.red, enabled=False)

        self.segments = []
        self.reset()

    def reset(self):
        for seg in self.segments:
            seg.destroy()
        self.segments = []
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.interval = 0.25
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.body = [Vec3(10, 0, 10), Vec3(9, 0, 10), Vec3(8, 0, 10)]  # grid coords, head first
        for pos in self.body:
            seg = Entity(parent=self.camera, position=self.grid_to_world(pos), scale=Vec3(0.9, 0.9, 0.9), color=color.green)
            seg.model = "cube"
            self.segments.append(seg)
        self.spawn_food()
        self.update_hud()
        self.game_over_text.enabled = False

    def grid_to_world(self, pos):
        return Vec3(pos.x - GRID / 2 + 0.5, 0.5, pos.z - GRID / 2 + 0.5)

    def spawn_food(self):
        occupied = {Vec3(p.x, 0, p.z) for p in self.body}
        free = [(x, z) for x in range(GRID) for z in range(GRID) if Vec3(x, 0, z) not in occupied]
        if not free:
            self.game_over = True
            self.game_over_text.enabled = True
            return
        x, z = random.choice(free)
        self.food.position = self.grid_to_world(Vec3(x, 0, z))
        self.food_pos = Vec3(x, 0, z)

    def update_hud(self):
        self.score_text.text = f"Score: {self.score}"

    def set_direction(self, new_dir):
        if new_dir == -self.direction:
            return
        self.next_direction = new_dir

    def input(self, key):
        if key == 'r':
            self.reset()
            return
        if self.game_over:
            return
        if key in ('up', 'w'):
            self.set_direction(Vec3(0, 0, -1))
        elif key in ('down', 's'):
            self.set_direction(Vec3(0, 0, 1))
        elif key in ('left', 'a'):
            self.set_direction(Vec3(-1, 0, 0))
        elif key in ('right', 'd'):
            self.set_direction(Vec3(1, 0, 0))

    def update(self):
        if self.game_over:
            return
        self.timer += dt
        if self.timer < self.interval:
            return
        self.timer = 0.0
        self.direction = self.next_direction
        new_head = self.body[0] + self.direction

        # Wall collision
        if new_head.x < 0 or new_head.x >= GRID or new_head.z < 0 or new_head.z >= GRID:
            self.game_over = True
            self.game_over_text.enabled = True
            return

        # Self collision
        if new_head in self.body:
            self.game_over = True
            self.game_over_text.enabled = True
            return

        self.body.insert(0, new_head)

        ate = (new_head == self.food_pos)
        if ate:
            self.score += 1
            self.interval = max(0.08, 0.25 - self.score * 0.006)
            seg = Entity(parent=self.camera, position=self.grid_to_world(new_head), scale=Vec3(0.9, 0.9, 0.9), color=color.green)
            seg.model = "cube"
            self.segments.insert(0, seg)
            self.spawn_food()
            self.update_hud()
        else:
            self.body.pop()
            # Move segments to new positions
            for i, pos in enumerate(self.body):
                self.segments[i].position = self.grid_to_world(pos)

SnakeGame()
