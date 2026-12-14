from ursina import *
import random
import math

GRID = 20
CELL = 1.0
START_DELAY = 0.18   # seconds per step at score 0
MIN_DELAY = 0.07     # fastest step delay
SPEEDUP = 0.004      # delay reduction per point


def world_pos(cell):
    """Convert grid cell (x, y) to world position (x, z plane)."""
    x, y = cell
    return Vec3((x - (GRID - 1) / 2) * CELL, CELL / 2, (y - (GRID - 1) / 2) * CELL)


class Snake(Entity):
    def __init__(self):
        super().__init__()
        self.body = []            # list of grid cells, head first
        self.segments = []        # cube entities matching body
        self.direction = Vec2(0, 1)
        self.pending_dir = Vec2(0, 1)
        self.timer = 0.0
        self.delay = START_DELAY
        self.score = 0
        self.game_over = False
        self.food = None

        self.food_entity = Entity(model='cube', scale=CELL * 0.9,
                                  color=color.yellow, position=(0, -100, 0))

        self.score_text = Text(text='', position=(-0.75, 0.45),
                               origin=(0.5, 0.5), scale=2, color=color.white)
        self.message_text = Text(text='', position=(0, 0.05),
                                 origin=(0.5, 0.5), scale=2.2, color=color.orange)

        self.reset()

    # ---------------- setup ----------------
    def reset(self):
        for e in self.segments:
            destroy(e)
        self.segments.clear()
        cx, cy = GRID // 2, GRID // 2
        self.body = [(cx, cy), (cx, cy - 1), (cx, cy - 2)]
        self.direction = Vec2(0, 1)
        self.pending_dir = Vec2(0, 1)
        self.timer = 0.0
        self.delay = START_DELAY
        self.score = 0
        self.game_over = False
        self.message_text.text = ''
        self.spawn_food()
        self.sync_entities()
        self.update_score_text()

    def spawn_food(self):
        occupied = set(self.body)
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in occupied]
        if not free:
            self.end_game('You filled the whole board!')
            return
        self.food = random.choice(free)
        self.food_entity.position = world_pos(self.food)

    def update_score_text(self):
        self.score_text.text = f'Score: {self.score}'

    def end_game(self, reason):
        self.game_over = True
        self.message_text.text = (f'Game Over!\n{reason}\n'
                                  f'Final score: {self.score}\n'
                                  f'Press R to restart')

    # ---------------- logic ----------------
    def try_turn(self, d):
        if d == -self.direction:
            return  # no 180-degree turns
        self.pending_dir = d

    def step(self):
        self.direction = self.pending_dir
        hx, hy = self.body[0]
        nx = hx + self.direction.x
        ny = hy + self.direction.y

        # wall collision
        if not (0 <= nx < GRID and 0 <= ny < GRID):
            self.end_game('You crashed into a wall!')
            return

        new_head = (nx, ny)
        eating = (new_head == self.food)
        body_to_check = self.body if eating else self.body[:-1]

        # self collision
        if new_head in body_to_check:
            self.end_game('You bit yourself!')
            return

        self.body.insert(0, new_head)
        if not eating:
            self.body.pop()
        else:
            self.score += 1
            self.delay = max(MIN_DELAY, START_DELAY - self.score * SPEEDUP)
            self.update_score_text()
            self.spawn_food()

        self.sync_entities()

    def sync_entities(self):
        while len(self.segments) < len(self.body):
            self.segments.append(Entity(model='cube', scale=CELL * 0.92))
        while len(self.segments) > len(self.body):
            destroy(self.segments.pop())
        for i, (seg, cell) in enumerate(zip(self.segments, self.body)):
            seg.position = world_pos(cell)
            if i == 0:
                seg.color = color.green
            else:
                t = min(1.0, i / max(1, len(self.body) - 1))
                seg.color = color.lerp(color.lime, color.green, t)

    # ---------------- input / loop ----------------
    def update(self):
        # animate food
        self.food_entity.rotation_y += 120 * time.dt
        self.food_entity.position.y = CELL / 2 + 0.12 * abs(math.sin(time.time * 4))

        if self.game_over:
            if held_keys['r']:
                self.reset()
            return

        # steering: camera sits on -Z looking toward +Z,
        # so screen-up = +Z and screen-right = -X
        if held_keys['up arrow'] or held_keys['w']:
            self.try_turn(Vec2(0, 1))
        if held_keys['down arrow'] or held_keys['s']:
            self.try_turn(Vec2(0, -1))
        if held_keys['left arrow'] or held_keys['a']:
            self.try_turn(Vec2(1, 0))
        if held_keys['right arrow'] or held_keys['d']:
            self.try_turn(Vec2(-1, 0))

        self.timer += time.dt
        if self.timer >= self.delay:
            self.timer = 0.0
            self.step()


def main():
    app = Ursina()
    window.title = '3D Snake'

    try:
        sky.color = color.rgb(110, 110, 160)
    except Exception:
        pass

    # camera looking down at an angle at the board
    camera.position = (0, 18, -16)
    camera.look_at(Vec3(0, 0, 0))
    camera.fov = 50

    # ground
    Entity(model='plane', scale=(GRID * CELL + 4, 1, GRID * CELL + 4),
           color=color.rgb(28, 66, 36), position=(0, -0.01, 0),
           double_sided=True)

    # grid lines
    size = GRID * CELL
    for i in range(GRID + 1):
        p = (i - GRID / 2) * CELL
        Entity(model='cube', scale=(0.04, 0.02, size), position=(p, 0.01, 0),
               color=color.rgb(60, 115, 70), unlit=True)
        Entity(model='cube', scale=(size, 0.02, 0.04), position=(0, 0.01, p),
               color=color.rgb(60, 115, 70), unlit=True)

    # walls
    t, h = 0.6, 1.2
    wall_color = color.rgb(75, 85, 120)
    Entity(model='cube', scale=(size + 2 * t, h, t),
           position=(0, h / 2 - 0.5, size / 2 + t / 2), color=wall_color)
    Entity(model='cube', scale=(size + 2 * t, h, t),
           position=(0, h / 2 - 0.5, -(size / 2 + t / 2)), color=wall_color)
    Entity(model='cube', scale=(t, h, size),
           position=(size / 2 + t / 2, h / 2 - 0.5, 0), color=wall_color)
    Entity(model='cube', scale=(t, h, size),
           position=(-(size / 2 + t / 2), h / 2 - 0.5, 0), color=wall_color)

    Snake()
    app.run()


if __name__ == '__main__':
    main()
