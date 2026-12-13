from ursina import *
import random
import math

GRID = 20
OFFSET = (GRID - 1) / 2
START_SPEED = 0.18
MIN_SPEED = 0.07
SPEED_STEP = 0.005


def cell_to_world(gx, gz):
    return Vec3(gx - OFFSET, 0.5, gz - OFFSET)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = Vec3(0, 22, 22)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 60

# Lighting
DirectionalLight(y=30, rotation=(55, -35, 0), shadows=True)
AmbientLight(color=color.rgb(90, 90, 90))

# Board floor with grid texture
floor = Entity(
    model='cube',
    scale=(GRID, 0.5, GRID),
    y=-0.25,
    color=color.hex('#3f9b3f'),
    texture='white_cube',
    texture_scale=(GRID, GRID),
)

# Walls
wall_color = color.hex('#7a5230')
wall_specs = [
    ((GRID + 2, 1.2, 1), (0, 0.6, -HALF - 0.5)),
    ((GRID + 2, 1.2, 1), (0, 0.6, HALF + 0.5)),
    ((1, 1.2, GRID), (-HALF - 0.5, 0.6, 0)),
    ((1, 1.2, GRID), (HALF + 0.5, 0.6, 0)),
]
for wall_scale, wall_pos in wall_specs:
    Entity(model='cube', scale=wall_scale, position=wall_pos, color=wall_color, collider=None)

# HUD (parented to camera so it stays on screen)
HUD_DIST = 4
score_text = Text(text='Score: 0', parent=camera, position=(0, 0, HUD_DIST),
                  color=color.white, scale=1)
over_text = Text(text='', parent=camera, position=(0, 0.4, HUD_DIST),
                 color=color.yellow, scale=1, enabled=False)


def position_hud():
    half_h = math.tan(math.radians(camera.fov / 2)) * HUD_DIST
    half_w = half_h * window.aspect_ratio
    score_text.x = -half_w + 0.35
    score_text.y = half_h - 0.35


class SnakeGame:
    def __init__(self):
        self.food = Entity(model='cube', scale=0.8, color=color.red, collider=None)
        self.segment_entities = []
        self.food_pos = None
        self.grid = []
        self.reset()

    def reset(self):
        for ent in self.segment_entities:
            destroy(ent)
        self.segment_entities = []
        self.grid = [(10, 10), (9, 10), (8, 10)]  # head first, moving +x
        self.direction = Vec2(1, 0)
        self.next_direction = Vec2(1, 0)
        self.score = 0
        self.speed = START_SPEED
        self.timer = 0.0
        self.game_over = False

        for i, cell in enumerate(self.grid):
            ent = Entity(model='cube', scale=0.9, position=cell_to_world(*cell),
                         color=color.lime if i == 0 else color.green, collider=None)
            self.segment_entities.append(ent)

        self.spawn_food()
        self.refresh_score_text()
        over_text.enabled = False

    def spawn_food(self):
        occupied = set(self.grid)
        free_cells = [(x, z) for x in range(GRID) for z in range(GRID)
                      if (x, z) not in occupied]
        if not free_cells:
            return self.end_game()  # board full, win by crashing into "no food"
        self.food_pos = random.choice(free_cells)
        self.food.position = cell_to_world(*self.food_pos)

    def refresh_score_text(self):
        score_text.text = 'Score: {}'.format(self.score)

    def end_game(self):
        self.game_over = True
        over_text.text = 'GAME OVER\nScore: {}\nPress R to restart'.format(self.score)
        over_text.enabled = True

    def step(self):
        self.direction = self.next_direction
        hx, hz = self.grid[0]
        nx, nz = hx + int(self.direction.x), hz + int(self.direction.y)

        # Wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            return self.end_game()

        eating = (nx, nz) == self.food_pos
        body_to_check = self.grid if eating else self.grid[:-1]
        if (nx, nz) in body_to_check:
            return self.end_game()

        self.grid.insert(0, (nx, nz))
        if eating:
            self.segment_entities.insert(
                0, Entity(model='cube', scale=0.9,
                          position=cell_to_world(nx, nz),
                          color=color.lime, collider=None))
            self.score += 1
            self.speed = max(MIN_SPEED, self.speed - SPEED_STEP)
            self.refresh_score_text()
            self.spawn_food()
        else:
            self.grid.pop()
            destroy(self.segment_entities.pop())

        # Update visuals (head color / body gradient)
        for i, (ent, cell) in enumerate(zip(self.segment_entities, self.grid)):
            ent.position = cell_to_world(*cell)
            if i == 0:
                ent.color = color.lime
            else:
                t = i / max(1, len(self.segment_entities) - 1)
                ent.color = color.rgb(int(40 + 80 * (1 - t)), 190, int(40 + 40 * (1 - t)))

    def update(self):
        position_hud()

        if self.game_over:
            if held_keys['r']:
                self.reset()
            return

        # Steering (no 180-degree turns)
        candidate = None
        if held_keys['up arrow'] or held_keys['w']:
            candidate = Vec2(0, -1)
        elif held_keys['down arrow'] or held_keys['s']:
            candidate = Vec2(0, 1)
        elif held_keys['right arrow'] or held_keys['d']:
            candidate = Vec2(1, 0)
        elif held_keys['left arrow'] or held_keys['a']:
            candidate = Vec2(-1, 0)

        if candidate is not None and candidate != -self.direction:
            self.next_direction = candidate

        # Food bobbing / spinning
        if self.food.enabled:
            self.food.rotation.y += time.dt * 120
            self.food.y = 0.5 + abs(math.sin(time.real_time * 4)) * 0.25

        # Stepped movement with gradually increasing speed
        self.timer += time.dt
        if self.timer >= self.speed:
            self.timer = 0.0
            self.step()


game = SnakeGame()


def update():
    game.update()


app.run()
