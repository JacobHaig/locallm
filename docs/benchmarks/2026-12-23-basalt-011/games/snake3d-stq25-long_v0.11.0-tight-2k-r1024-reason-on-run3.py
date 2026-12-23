from ursina import *
import random

GRID = 20
HALF = GRID / 2

app = Ursina()
window.grid((-7, 10, -16), 90, fov=60)

# --- board visuals ---
board = Entity(model='plane', scale=GRID, texture='white_cube',
               texture_scale=(GRID, GRID), color=color.dark_gray,
               double_sided=True)
for i in range(GRID + 1):
    p = i - HALF
    Entity(model='cube', scale=(GRID + 0.05, 0.02, 0.04),
           position=(0, 0.02, p), color=color.gray, collider=None)
    Entity(model='cube', scale=(0.04, 0.02, GRID + 0.05),
           position=(p, 0.02, 0), color=color.gray, collider=None)

score_text = Text(text='Score: 0', position=(-0.45, 0.45),
                  scale=1.6, color=color.white)
game_over_text = Text(text='GAME OVER\nPress R to restart',
                      position=(0, 0), origin=(0, 0), scale=2.5,
                      color=color.red, enabled=False)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.food = Entity(model='cube', scale=0.9, texture='white_cube',
                           color=color.red, position=(0, 0.5, 0))
        self.entities = []
        self.cells = []
        self.reset()

    def cell_position(self, cell):
        return Vec3(cell.x - HALF + 0.5, 0.5, cell.y - HALF + 0.5)

    def reset(self):
        for e in self.entities:
            destroy(e)
        self.entities = []
        mid = GRID // 2
        self.cells = [Vec2(mid, mid), Vec2(mid - 1, mid), Vec2(mid - 2, mid)]
        for i, c in enumerate(self.cells):
            self.entities.append(Entity(
                model='cube', scale=1.0, texture='white_cube',
                color=color.green if i == 0 else color.green.lighten(0.5),
                position=self.cell_position(c)))
        self.direction = Vec2(1, 0)
        self.timer = 0.0
        self.interval = 0.22
        self.score = 0
        self.game_over = False
        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        self.spawn_food()

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if Vec2(x, y) not in self.cells]
        if not free:
            game_over_text.text = 'YOU WIN!\nPress R to restart'
            game_over_text.enabled = True
            self.game_over = True
            return
        cell = random.choice(free)
        self.food_cell = Vec2(cell[0], cell[1])
        self.food.position = self.cell_position(self.food_cell)

    def try_dir(self, d):
        if d != -self.direction:
            self.direction = d

    def update(self):
        if self.game_over:
            if held_keys['r']:
                game_over_text.text = 'GAME OVER\nPress R to restart'
                self.reset()
            return

        if held_keys['up arrow'] or held_keys['w']:
            self.try_dir(Vec2(0, 1))
        if held_keys['down arrow'] or held_keys['s']:
            self.try_dir(Vec2(0, -1))
        if held_keys['left arrow'] or held_keys['a']:
            self.try_dir(Vec2(-1, 0))
        if held_keys['right arrow'] or held_keys['d']:
            self.try_dir(Vec2(1, 0))

        self.timer += time.dt
        if self.timer < self.interval:
            return
        self.timer = 0.0

        head = self.cells[0] + self.direction
        hit_wall = not (0 <= head.x < GRID and 0 <= head.y < GRID)
        hit_self = not hit_wall and head in self.cells
        if hit_wall or hit_self:
            game_over_text.enabled = True
            self.game_over = True
            return

        self.cells.insert(0, head)
        self.entities.insert(0, Entity(
            model='cube', scale=1.0, texture='white_cube',
            color=color.green, position=self.cell_position(head)))
        if len(self.entities) > 1:
            self.entities[1].color = color.green.lighten(0.5)

        if head == self.food_cell:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.interval = max(0.07, self.interval * 0.96)  # speed up
            self.spawn_food()
        else:
            self.cells.pop()
            destroy(self.entities.pop())


game = Game()
app.run()
