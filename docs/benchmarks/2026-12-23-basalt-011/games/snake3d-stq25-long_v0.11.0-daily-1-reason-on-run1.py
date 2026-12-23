from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

GRID = 20
HALF = GRID / 2

UP = Vec3(0, 1, 0)
DIRS = {
    'up':    Vec3(0, 0, 1),   'down arrow': Vec3(0, 0, 1),
    'w':     Vec3(0, 0, 1),   'z': Vec3(0, 0, 1),
    'down':  Vec3(0, 0, -1),  'down arrow ': Vec3(0, 0, -1),
    's':     Vec3(0, 0, -1),
    'left':  Vec3(-1, 0, 0),  'a': Vec3(-1, 0, 0),
    'q':     Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0),   'd': Vec3(1, 0, 0),
}
DIRS['down arrow'] = Vec3(0, 0, -1)


class Snake3D(Window):
    def __init__(self):
        super().__init__(title='3D Snake', fullscreen=False, vsync=True, resolution=(1280, 720))
        scene.shader = lit_with_shadows_shader
        DirectionalLight(position=(10, 30, -10), shadows=True)

        # ---- camera: looking down at the board from an angle ----
        cam_pos = Vec3(0, 24, -26)
        camera.position = cam_pos
        camera.rotation_x = 40
        target = Vec3(0, 0, 0)
        d = (target - cam_pos).normalized()
        pitch = -degrees(asin(d.y))
        yaw = degrees(atan2(d.x, d.z))
        camera.rotation_y = yaw
        camera.rotation_x = pitch

        # ---- board ----
        Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
               texture_scale=(GRID, GRID), color=color.dark_gray, collider='box',
               origin_y=0.5, double_sided=True)
        for i in range(GRID + 1):
            o = -HALF + i
            Entity(model='cube', scale=(0.04, 0.02, GRID), position=(o, 0.02, 0), color=color.gray)
            Entity(model='cube', scale=(GRID, 0.02, 0.04), position=(0, 0.02, o), color=color.gray)
        Entity(model='cube', scale=(GRID + 0.6, 1.2, 0.6), position=(0, 0.6, -HALF - 0.3), color=color.maroon)
        Entity(model='cube', scale=(GRID + 0.6, 1.2, 0.6), position=(0, 0.6, HALF + 0.3), color=color.maroon)
        Entity(model='cube', scale=(0.6, 1.2, GRID + 0.6), position=(-HALF - 0.3, 0.6, 0), color=color.maroon)
        Entity(model='cube', scale=(0.6, 1.2, GRID + 0.6), position=(HALF + 0.3, 0.6, 0), color=color.maroon)

        # ---- UI ----
        self.score_text = Text('', position=(-0.85, 0.44), scale=2, color=color.white)
        self.hint_text = Text('Arrows / WASD to steer   -   R to restart',
                              position=(-0.48, -0.46), scale=1, color=color.gray, anchor_x='center')
        self.game_over_text = Text('', position=(0, 0), scale=4, color=color.orange,
                                   anchor_x='center', enabled=False)

        # ---- snake / food meshes (fixed pool) ----
        self.snake_meshes = []
        for i in range(GRID * GRID):
            e = Entity(model='cube', scale=(0.9, 0.9, 0.9), color=color.green, visible=False)
            e.rotation_y = random.uniform(0, 360)
            self.snake_meshes.append(e)
        self.food = Entity(model='cube', scale=0.9, color=color.red)

        self.new_game()

    # ---------- helpers ----------
    def cell_position(self, cell):
        return Vec3(cell.x - HALF + 0.5, 0.45, cell.z - HALF + 0.5)

    def new_game(self):
        self.snake = [Vec3(10, 0, 10), Vec3(9, 0, 10), Vec3(8, 0, 10)]
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.score = 0
        self.step_delay = 0.20
        self.timer = 0.0
        self.alive = True
        self.spawn_food()
        self.game_over_text.enabled = False
        self.update_snake()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [Vec3(x, 0, z) for x in range(GRID) for z in range(GRID)
                if Vec3(x, 0, z) not in occupied]
        if not free:
            self.game_over()
            return
        self.food_cell = random.choice(free)
        self.food.position = self.cell_position(self.food_cell)

    def update_snake(self):
        for i, e in enumerate(self.snake_meshes):
            if i < len(self.snake):
                e.visible = True
                e.position = self.cell_position(self.snake[i])
                e.color = color.lime if i == 0 else color.green
                if i == 0:
                    e.scale = (1, 1, 1)
            else:
                e.visible = False
        self.score_text.text = 'Score: {}'.format(self.score)

    def game_over(self):
        self.alive = False
        self.game_over_text.text = 'GAME OVER\npress  R  to restart'
        self.game_over_text.enabled = True

    # ---------- input ----------
    def input(self, key):
        if key == 'r':
            self.new_game()
            return
        d = DIRS.get(key)
        if d is None:
            return
        if d == -self.direction:      # no 180 degree turns
            return
        self.next_direction = d

    def update(self):
        if not self.alive:
            return
        self.timer += time.dt
        if self.timer < self.step_delay:
            return
        self.timer = 0
        self.step()

    def step(self):
        self.direction = self.next_direction
        head = self.snake[0] + self.direction

        hits_wall = not (0 <= head.x < GRID and 0 <= head.z < GRID)
        grows = (head == self.food_cell)
        body = self.snake if grows else self.snake[:-1]
        hits_self = head in body

        if hits_wall or hits_self:
            self.game_over()
            return

        self.snake.insert(0, head)
        if grows:
            self.score += 1
            self.step_delay = max(0.06, self.step_delay - 0.006)
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_snake()


app = run()
