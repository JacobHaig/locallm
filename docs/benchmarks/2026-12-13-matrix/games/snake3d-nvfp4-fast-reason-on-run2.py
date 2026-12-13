from ursina import *
import random

GRID = 20
HALF = GRID // 2
SPEED_START = 0.26
SPEED_MIN = 0.09
SPEED_STEP = 0.006

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(18, 18, 30)

camera.position = (0, 18, 15)
camera.rotation = (50, 0, 0)
camera.fov = 65


def cell_to_world(cell):
    return Vec3(cell[0] - HALF + 0.5, 0.5, cell[1] - HALF + 0.5)


# --- board and walls (built once) ---
Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(45, 100, 52),
       texture='white_cube', texture_scale=(GRID, GRID), collider=None)

wall_color = color.rgb(130, 130, 145)
for pos, sc in [
    ((0, 0.5, -HALF - 0.5), (GRID + 2, 1, 1)),
    ((0, 0.5,  HALF + 0.5), (GRID + 2, 1, 1)),
    ((-HALF - 0.5, 0.5, 0), (1, 1, GRID)),
    (( HALF + 0.5, 0.5, 0), (1, 1, GRID)),
]:
    Entity(model='cube', position=pos, scale=sc, color=wall_color, collider=None)


class Game(Entity):
    def __init__(self):
        super().__init__(update=self.update)
        self.score_text = Text(text='Score: 0', parent=camera,
                               position=(-0.85, 0.42), scale=1.6,
                               color=color.white, origin=(-0.5, 0.5))
        self.game_over_text = Text(text='GAME OVER\nPress R to restart',
                                   parent=camera, position=(0, 0),
                                   scale=1.8, color=color.red,
                                   origin=(-0.5, 0.5), enabled=False)
        self.food = Entity(model='cube', scale=0.7, color=color.red, collider=None)
        self.reset()

    def reset(self):
        for e in getattr(self, 'snake_entities', []):
            destroy(e)
        self.snake_entities = []
        self.snake = [(HALF - 3, HALF // 2), (HALF - 4, HALF // 2),
                      (HALF - 5, HALF // 2)]
        self.direction = (1, 0)
        self.score = 0
        self.interval = SPEED_START
        self.timer = 0.0
        self.game_over = False
        self.game_over_text.enabled = False
        for cell in self.snake:
            e = Entity(model='cube', scale=0.9, position=cell_to_world(cell),
                       color=color.lime, collider=None)
            self.snake_entities.append(e)
        self.spawn_food()
        self.score_text.text = 'Score: 0'

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:
            self.trigger_game_over()
            return
        self.food_cell = random.choice(free)
        self.food.position = cell_to_world(self.food_cell)

    def trigger_game_over(self):
        self.game_over = True
        self.game_over_text.enabled = True

    def get_direction(self):
        if held_keys['up arrow'] or held_keys['w']:
            return (0, -1)
        if held_keys['down arrow'] or held_keys['s']:
            return (0, 1)
        if held_keys['left arrow'] or held_keys['a']:
            return (-1, 0)
        if held_keys['right arrow'] or held_keys['d']:
            return (1, 0)
        return None

    def try_turn(self):
        d = self.get_direction()
        if d is None:
            return
        if d[0] == -self.direction[0] and d[1] == -self.direction[1]:
            return  # ignore 180-degree reversal
        self.direction = d

    def step(self):
        hx, hz = self.snake[0]
        dx, dz = self.direction
        nx, nz = hx + dx, hz + dz

        # wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.trigger_game_over()
            return

        eating = (nx, nz) == self.food_cell

        # self collision (tail cell frees up unless we grow)
        body = self.snake if eating else self.snake[:-1]
        if (nx, nz) in body:
            self.trigger_game_over()
            return

        # new head
        head_entity = Entity(model='cube', scale=0.9, position=cell_to_world((nx, nz)),
                             color=color.rgb(80, 255, 80), collider=None)
        self.snake_entities.insert(0, head_entity)
        self.snake.insert(0, (nx, nz))

        if eating:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.interval = max(SPEED_MIN, self.interval - SPEED_STEP)
            self.spawn_food()
        else:
            old = self.snake.pop()
            destroy(self.snake_entities.pop())

    def update(self):
        if held_keys['r']:
            self.reset()
            return
        if self.game_over:
            return

        self.try_turn()

        # decorative food spin
        self.food.rotation_y += time.dt * 90

        self.timer += time.dt
        while self.timer >= self.interval and not self.game_over:
            self.timer -= self.interval
            self.step()


game = Game()
app.run()
