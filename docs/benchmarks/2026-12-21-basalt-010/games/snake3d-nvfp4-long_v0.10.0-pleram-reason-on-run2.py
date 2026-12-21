from ursina import *
import random

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

GRID = 20

# ---------- board ----------
floor = Entity(model='plane', scale=(GRID, 1, GRID), position=(0, 0, 0),
               color=color.rgb(28, 92, 42), unlit=True)

for i in range(GRID + 1):
    p = -GRID / 2 + i
    Entity(model='plane', scale=(0.03, 1, GRID), position=(p, 0.01, 0),
           color=color.rgba(255, 255, 255, 60), unlit=True)
    Entity(model='plane', scale=(GRID, 1, 0.03), position=(0, 0.01, p),
           color=color.rgba(255, 255, 255, 60), unlit=True)

wall_color = color.rgb(90, 70, 45)
Entity(model='cube', scale=(GRID + 0.6, 1, 0.3), position=(0, 0.5, -GRID / 2 - 0.15), color=wall_color)
Entity(model='cube', scale=(GRID + 0.6, 1, 0.3), position=(0, 0.5,  GRID / 2 + 0.15), color=wall_color)
Entity(model='cube', scale=(0.3, 1, GRID + 0.6), position=(-GRID / 2 - 0.15, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.3, 1, GRID + 0.6), position=( GRID / 2 + 0.15, 0.5, 0), color=wall_color)

camera.position = (0, 22, -16)
camera.rotation = (54, 0, 0)


# ---------- game ----------
class Game(Entity):
    def __init__(self):
        super().__init__()
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=2, color=color.white)
        self.game_over_text = Text(text='GAME OVER\npress R to restart',
                                   origin=(0, 0), scale=2.5, color=color.red)
        self.game_over_text.enabled = False
        self.reset()

    def world_pos(self, x, z):
        return (x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)

    def reset(self):
        for e in self.segments:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.segments = []
        self.cells = []
        self.food = None
        self.food_pos = None
        self.game_over_text.enabled = False

        mid = GRID // 2
        for x, z in [(mid - 1, mid), (mid - 2, mid), (mid - 3, mid)]:
            self._add_segment(x, z)

        self.direction = (0, 1)      # (dx, dz)
        self.next_dir = self.direction
        self.timer = 0.0
        self.delay = 0.18
        self.score = 0
        self.dead = False
        self.score_text.text = 'Score: 0'
        self.spawn_food()

    def _add_segment(self, x, z, head=False):
        c = color.rgb(20, 180, 60) if head else color.lime
        seg = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                     position=self.world_pos(x, z), color=c)
        self.segments.append(seg)
        self.cells.append((x, z))

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.cells]
        if not free:
            return self.game_over()
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                           position=self.world_pos(*self.food_pos),
                           color=color.red)

    def game_over(self):
        self.dead = True
        self.game_over_text.enabled = True

    def update(self):
        if self.food:
            self.food.rotation_y += 90 * time.dt
            self.food.y = 0.5 + 0.15 * abs(sin(time.time * 4))

        if self.dead:
            if held_keys['r']:
                self.reset()
            return

        # steering
        cand = None
        if held_keys['up'] or held_keys['w']:
            cand = (0, 1)
        elif held_keys['down'] or held_keys['s']:
            cand = (0, -1)
        elif held_keys['left'] or held_keys['a']:
            cand = (-1, 0)
        elif held_keys['right'] or held_keys['d']:
            cand = (1, 0)

        if cand and (cand[0] + self.direction[0], cand[1] + self.direction[1]) != (0, 0):
            self.next_dir = cand

        self.timer += time.dt
        if self.timer >= self.delay:
            self.timer = 0.0
            self.step()

    def step(self):
        self.direction = self.next_dir
        hx, hz = self.cells[0]
        dx, dz = self.direction
        nx, nz = hx + dx, hz + dz

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            return self.game_over()

        eating = (nx, nz) == self.food_pos
        # self collision (tail cell vacates unless growing)
        check = self.cells if eating else self.cells[:-1]
        if (nx, nz) in check:
            return self.game_over()

        # grow head
        self.cells.insert(0, (nx, nz))
        head_seg = Entity(model='cube', scale=(0.95, 0.95, 0.95),
                          position=self.world_pos(nx, nz),
                          color=color.rgb(20, 180, 60))
        self.segments.insert(0, head_seg)

        if eating:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.delay = max(0.06, self.delay - 0.004)
            self.spawn_food()
        else:
            self.cells.pop()
            destroy(self.segments.pop())


game = Game()

app.run()
