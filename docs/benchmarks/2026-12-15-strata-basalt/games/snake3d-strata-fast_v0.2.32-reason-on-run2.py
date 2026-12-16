from ursina import *
import random

GRID = 20
HALF = GRID / 2

def cell_to_world(gx, gz):
    return Vec3(gx - HALF + 0.5, 0.5, gz - HALF + 0.5)

app = Ursina()
window.title = '3D Snake'
window.size = (1100, 800)

camera.position = (0, 26, 18)
camera.rotation_x = 57

# ---------- board (checkerboard floor) ----------
light_mesh = Mesh()
dark_mesh = Mesh()
for gx in range(GRID):
    for gz in range(GRID):
        x, _, z = cell_to_world(gx, gz)
        m = light_mesh if (gx + gz) % 2 == 0 else dark_mesh
        m.add_quad(
            vertices=((x - .5, 0, z - .5), (x - .5, 0, z + .5),
                      (x + .5, 0, z + .5), (x + .5, 0, z - .5)),
            uvs=(0, 0, 1, 0, 1, 1, 0, 1),
            normals=((0, 1, 0),) * 4
        )
Entity(model=light_mesh, color=color.rgb(60, 90, 140))
Entity(model=dark_mesh, color=color.rgb(35, 55, 95))

# ---------- walls ----------
wall_color = color.rgb(180, 60, 60)
Entity(model='cube', scale=(GRID + 1, 1, 1), position=(0, 0, -HALF - .5), color=wall_color, collider='box')
Entity(model='cube', scale=(GRID + 1, 1, 1), position=(0, 0,  HALF + .5), color=wall_color, collider='box')
Entity(model='cube', scale=(1, 1, GRID - 1), position=(-HALF - .5, 0, 0), color=wall_color, collider='box')
Entity(model='cube', scale=(1, 1, GRID - 1), position=( HALF + .5, 0, 0), color=wall_color, collider='box')

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
hint_text = Text(text='Arrows / WASD to move', position=(-0.85, -0.45), scale=1.4, color=color.rgba(255, 255, 255, 160))
game_over_text = Text(text='GAME OVER\nPress R to restart', origin=(0, 0), position=(0, 0.1),
                      scale=4, color=color.red, enabled=False)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.reset()

    def reset(self):
        # clear previous entities
        for seg in getattr(self, 'segments', []):
            destroy(seg)
        if getattr(self, 'food', None):
            destroy(self.food)

        mid = GRID // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = Vec2(1, 0)
        self.pending_dir = Vec2(1, 0)
        self.segments = []
        self.score = 0
        self.timer = 0.0
        self.delay = 0.28
        self.game_over = False

        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        hint_text.enabled = True

        self.spawn_food()
        self.sync_segments()

    def sync_segments(self):
        while len(self.segments) < len(self.snake):
            i = len(self.segments)
            seg = Entity(model='cube', scale=0.92,
                         color=color.lime if i == 0 else color.rgb(40, 200, 80))
            self.segments.append(seg)
        for seg, (gx, gz) in zip(self.segments, self.snake):
            seg.world_position = cell_to_world(gx, gz)
        self.segments[0].color = color.lime

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(gx, gz) for gx in range(GRID) for gz in range(GRID)
                if (gx, gz) not in occupied]
        if not free:
            self.end_game()
            return
        gx, gz = random.choice(free)
        self.food = Entity(model='cube', scale=0.8, world_position=cell_to_world(gx, gz),
                           color=color.orange)

    def steer(self, d):
        if d.x == -self.direction.x and d.y == -self.direction.y:
            return  # no 180-degree turns
        self.pending_dir = d

    def end_game(self):
        self.game_over = True
        game_over_text.enabled = True
        hint_text.enabled = False

    def step(self):
        self.direction = self.pending_dir
        hx, hz = self.snake[0]
        nx, nz = hx + int(self.direction.x), hz + int(self.direction.y)

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.end_game()
            return

        new_head = (nx, nz)
        eating = (new_head == (round(self.food.x + HALF - 0.5),
                               round(self.food.z + HALF - 0.5)))
        body = self.snake if eating else self.snake[:-1]
        if new_head in body:
            self.end_game()
            return

        self.snake.insert(0, new_head)
        if eating:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self.spawn_food()
            self.delay = max(0.08, 0.28 - self.score * 0.008)  # speed up
        else:
            self.snake.pop()

        self.sync_segments()

    def update(self):
        if self.game_over:
            return
        # pulsing food animation
        if self.food:
            t = time.time()
            self.food.scale = 0.8 + 0.12 * sin(t * 6)
            self.food.y = 0.5 + 0.1 * sin(t * 6)
            self.food.rotation_y += time.dt * 120

        self.timer += time.dt
        if self.timer >= self.delay:
            self.timer = 0
            self.step()


game = Game()

DIRS = {
    'up arrow': Vec2(0, -1), 'w': Vec2(0, -1),
    'down arrow': Vec2(0, 1), 's': Vec2(0, 1),
    'left arrow': Vec2(-1, 0), 'a': Vec2(-1, 0),
    'right arrow': Vec2(1, 0), 'd': Vec2(1, 0),
}

def input(key):
    k = key.lower()
    if k in DIRS:
        if not game.game_over:
            game.steer(DIRS[k])
    elif k == 'r':
        game.reset()

app.run()
