from ursina import *
import random

GRID = 20  # board is GRID x GRID cells

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---- Scene setup ----
DirectionalLight()
camera.position = (GRID / 2 - 0.5, 22, -13)
camera.rotation = (50, 0, 0)  # looking down at an angle

ground = Entity(model='quad', rotation_x=90, scale=(GRID, GRID, 1),
                position=(GRID / 2 - 0.5, 0, GRID / 2 - 0.5),
                color=color.hex('#2e7d32'))

# walls around the border
wall_color = color.hex('#5d4037')
Entity(model='cube', position=(GRID / 2 - 0.5, 0.5, -1), scale=(GRID + 1, 1, 1), color=wall_color)
Entity(model='cube', position=(GRID / 2 - 0.5, 0.5, GRID), scale=(GRID + 1, 1, 1), color=wall_color)
Entity(model='cube', position=(-1, 0.5, GRID / 2 - 0.5), scale=(1, 1, GRID + 1), color=wall_color)
Entity(model='cube', position=(GRID, 0.5, GRID / 2 - 0.5), scale=(1, 1, GRID + 1), color=wall_color)

# ---- UI ----
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8, color=color.white)
hint_text = Text(text='Steer: WASD / Arrow keys   |   R: restart',
                 position=(-0.85, -0.45), scale=1.1, color=color.gray)
over_text = Text(text='', origin=(0, 0), position=(0, 0.3), scale=3, color=color.red)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.snake_entities = []
        self.food = None
        self.food_pos = None
        self.game_over = False
        self.acc = 0.0
        self._reset()

    def _reset(self):
        for e in self.snake_entities:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.snake_entities = []
        self.food = None
        self.game_over = False
        self.acc = 0.0
        self.score = 0
        score_text.text = 'Score: 0'
        over_text.text = ''
        # head first, moving towards +z
        self.positions = [(10, 10), (9, 10), (8, 10)]
        self.dir = (0, 1)
        self.pending_dir = (0, 1)
        for i, p in enumerate(self.positions):
            self.snake_entities.append(self._make_segment(p, i == 0))
        self._spawn_food()

    def _make_segment(self, pos, is_head):
        return Entity(model='cube', scale=0.9,
                      position=(pos[0], 0.5, pos[1]),
                      color=color.orange if is_head else color.lime)

    def _spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.positions]
        if not free:
            over_text.text = 'YOU WIN!'
            self.game_over = True
            return
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube', scale=0.8,
                           position=(self.food_pos[0], 0.5, self.food_pos[1]),
                           color=color.red)

    def interval(self):
        # speed increases gradually with score
        return max(0.06, 0.25 - self.score * 0.006)

    def update(self):
        if self.food:
            self.food.rotation_y += 120 * time.dt
            self.food.rotation_x += 60 * time.dt

        if self.game_over:
            if held_keys['r']:
                self._reset()
            return

        # ---- steering input ----
        d = None
        if held_keys['up arrow'] or held_keys['w']:
            d = (0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            d = (0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            d = (-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            d = (1, 0)

        if d is not None and d != (-self.dir[0], -self.dir[1]):
            self.pending_dir = d

        # ---- fixed-step movement ----
        self.acc += time.dt
        if self.acc >= self.interval():
            self.acc = 0
            self._step()

    def _step(self):
        self.dir = self.pending_dir
        hx, hz = self.positions[0]
        nx, nz = hx + self.dir[0], hz + self.dir[1]

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            return self._game_over()

        eating = (nx, nz) == self.food_pos
        body = self.positions if eating else self.positions[:-1]

        # self collision
        if (nx, nz) in body:
            return self._game_over()

        # move snake forward
        self.positions.insert(0, (nx, nz))
        head = self._make_segment((nx, nz), True)
        self.snake_entities[0].color = color.lime  # demote old head
        self.snake_entities.insert(0, head)

        if eating:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self._spawn_food()
        else:
            self.positions.pop()          # drop tail
            destroy(self.snake_entities.pop())

    def _game_over(self):
        self.game_over = True
        over_text.text = 'GAME OVER\nPress R to restart'


game = Game()
app.run()
