from ursina import *
import random

GRID_SIZE = 20

def cell_to_world(cx, cz):
    return Vec3(cx - (GRID_SIZE - 1) / 2, 0.5, cz - (GRID_SIZE - 1) / 2)

def world_to_cell(x, z):
    return (round(x + (GRID_SIZE - 1) / 2), round(z + (GRID_SIZE - 1) / 2))


class SnakeGame:
    def __init__(self):
        self.app = Ursina()
        window.title = '3D Snake'
        window.borderless = False
        window.exit_button.visible = False
        window.fps_counter.enabled = False

        Camera.position = (0, 22, -22)
        Camera.rotation = (45, 0, 0)

        # floor
        self.floor = Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
                            color=color.rgb(30, 90, 40), position=(0, 0, 0))
        # checker overlay via a second slightly smaller dark plane pattern (simple border instead)
        # walls
        wall_color = color.rgb(70, 70, 80)
        half = GRID_SIZE / 2 + 0.5
        for pos, scl in [((0, 0.5, -half), (GRID_SIZE + 2, 1, 1)),
                         ((0, 0.5, half), (GRID_SIZE + 2, 1, 1)),
                         ((-half, 0.5, 0), (1, 1, GRID_SIZE + 2)),
                         ((half, 0.5, 0), (1, 1, GRID_SIZE + 2))]:
            Entity(model='cube', scale=scl, position=pos, color=wall_color, collider=None)

        self.score_text = Text(text='Score: 0', position=(0, 0.9, -0.85),
                               scale=1.2, origin=(0, 0), color=color.white,
                               look_at=Camera.position, billboard=True)
        self.msg_text = Text(text='', position=(0, 0.6, -0.6), scale=1.5,
                             origin=(0, 0), color=color.yellow,
                             look_at=Camera.position, billboard=True)

        self.segments = []   # list of Entity
        self.cells = []     # list of (cx, cz)
        self.food = None
        self.food_cell = None
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.game_over = False
        self.tick_interval = 0.18
        self.min_interval = 0.06
        self.timer = 0.0

        self.reset_game()

    def reset_game(self):
        # clear old snake / food
        for e in self.segments:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.segments = []
        self.cells = []
        self.game_over = False
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.tick_interval = 0.18
        self.timer = 0.0
        self.msg_text.text = ''

        start = GRID_SIZE // 2
        for i in range(3):
            cx, cz = start - i, start
            self.cells.append((cx, cz))
            e = Entity(model='cube', scale=0.9, position=cell_to_world(cx, cz),
                       color=color.rgb(80, 220, 80) if i == 0 else color.rgb(40, 170, 60),
                       collider=None)
            self.segments.append(e)

        self.spawn_food()
        self.update_score()

    def free_cells(self):
        occupied = set(self.cells)
        return [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                if (x, z) not in occupied]

    def spawn_food(self):
        free = self.free_cells()
        if not free:
            self.win()
            return
        self.food_cell = random.choice(free)
        if self.food:
            destroy(self.food)
        self.food = Entity(model='cube', scale=0.7,
                           position=cell_to_world(*self.food_cell),
                           color=color.red, collider=None)

    def update_score(self):
        self.score_text.text = f'Score: {len(self.cells) - 3}'

    def set_direction(self, d):
        # disallow 180-degree turns
        if d == -self.direction:
            return
        self.next_direction = d

    def input(self, key):
        if key in ('up arrow', 'w'):
            self.set_direction(Vec3(0, 0, 1))
        elif key in ('down arrow', 's'):
            self.set_direction(Vec3(0, 0, -1))
        elif key in ('left arrow', 'a'):
            self.set_direction(Vec3(-1, 0, 0))
        elif key in ('right arrow', 'd'):
            self.set_direction(Vec3(1, 0, 0))
        if key == 'r':
            self.reset_game()

    def game_over_func(self):
        self.game_over = True
        self.msg_text.text = 'GAME OVER\nPress R to restart'

    def win(self):
        self.game_over = True
        self.msg_text.text = 'YOU WIN!\nPress R to restart'

    def step(self):
        self.direction = self.next_direction
        hx, hz = self.cells[0]
        nx = hx + int(self.direction.x)
        nz = hz + int(self.direction.z)

        # wall collision
        if not (0 <= nx < GRID_SIZE and 0 <= nz < GRID_SIZE):
            self.game_over_func()
            return

        new_head = (nx, nz)
        # self collision (tail cell will move away, so exclude last cell)
        body_to_check = self.cells[:-1] if new_head != self.cells[-1] else self.cells
        if new_head in body_to_check:
            self.game_over_func()
            return

        ate = (new_head == self.food_cell)

        # move: insert new head
        self.cells.insert(0, new_head)
        head_entity = Entity(model='cube', scale=0.95,
                             position=cell_to_world(nx, nz),
                             color=color.rgb(80, 220, 80), collider=None)
        # recolor old head
        if len(self.segments) > 1:
            self.segments[0].color = color.rgb(40, 170, 60)
        self.segments.insert(0, head_entity)

        if ate:
            self.update_score()
            # speed increases gradually
            self.tick_interval = max(self.min_interval,
                                     self.tick_interval - 0.005)
            self.spawn_food()
        else:
            self.cells.pop()
            tail = self.segments.pop()
            destroy(tail)
            self.segments[-1].color = color.rgb(80, 220, 80)

    def update(self):
        if self.game_over:
            return
        self.timer += time.dt
        if self.timer >= self.tick_interval:
            self.timer = 0.0
            self.step()
        # spin the food for flair
        if self.food:
            self.food.rotation_y += time.dt * 90
            self.food.y = 0.5 + abs(sin(time.time() * 4)) * 0.2


if __name__ == '__main__':
    game = SnakeGame()
    game.app.run()
