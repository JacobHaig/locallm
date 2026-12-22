from ursina import *
import random

GRID = 20
HALF = GRID / 2  # 10


def cell_to_world(i, j):
    return Vec3(i - HALF + 0.5, 0.5, j - HALF + 0.5)


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.prev_keys = {}
        self.build_board()
        self.build_ui()
        self.reset()

    # ---------- board ----------
    def build_board(self):
        Entity(parent=self, model='cube', scale=(GRID, 0.2, GRID), y=-0.1,
               color=color.rgb(55, 110, 55))
        wall_color = color.rgb(45, 45, 65)
        walls = [((0, 0.5,  HALF + 0.5), (GRID + 2, 1, 1)),
                 ((0, 0.5, -HALF - 0.5), (GRID + 2, 1, 1)),
                 (( HALF + 0.5, 0.5, 0), (1, 1, GRID + 2)),
                 ((-HALF - 0.5, 0.5, 0), (1, 1, GRID + 2))]
        for pos, scale in walls:
            Entity(parent=self, model='cube', position=pos, scale=scale,
                   color=wall_color)

    # ---------- ui ----------
    def build_ui(self):
        self.score_text = Text(parent=camera.ui, text='', position=(-0.87, 0.45),
                               scale=1.4, color=color.white)
        self.message_text = Text(parent=camera.ui, text='', origin=(0, 0),
                                 scale=1.5, color=color.yellow)

    def update_score_text(self):
        self.score_text.text = f'Score: {self.score}'

    # ---------- game state ----------
    def reset(self):
        for e in list(self.segments):
            destroy(e)
        self.segments = []
        if self.food:
            destroy(self.food)
            self.food = None

        start = GRID // 2
        for k in range(3):
            self.add_segment((start, start - k))

        self.direction = (0, 1)
        self.turn_queue = []
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0
        self.spawn_food()
        self.update_score_text()
        self.message_text.text = ''
        camera.mouse_sensitivity = Vec2(0, 0)

    def add_segment(self, cell):
        i, j = cell
        ent = Entity(parent=self, model='cube', position=cell_to_world(i, j),
                     scale=(0.9, 0.9, 0.9), color=color.lime)
        ent.grid = cell
        self.segments.append(ent)

    def spawn_food(self):
        occupied = set(s.grid for s in self.segments)
        while True:
            i = random.randrange(GRID)
            j = random.randrange(GRID)
            if (i, j) not in occupied:
                break
        self.food = Entity(parent=self, model='cube',
                           position=cell_to_world(i, j),
                           scale=(0.9, 0.9, 0.9), color=color.red)
        self.food.grid = (i, j)

    def end_game(self):
        self.game_over = True
        self.message_text.text = f'GAME OVER\nScore: {self.score}\n\nPress R to restart'

    # ---------- input ----------
    def handle_input(self):
        dirs = {'up': (0, 1), 'w': (0, 1),
                'down': (0, -1), 's': (0, -1),
                'left': (-1, 0), 'a': (-1, 0),
                'right': (1, 0), 'd': (1, 0)}

        if held_keys['r'] and not self.prev_keys.get('r', False):
            self.reset()
        self.prev_keys['r'] = held_keys['r']

        if self.game_over:
            return

        for key, d in dirs.items():
            down = held_keys[key]
            if down and not self.prev_keys.get(key, False):
                self.queue_turn(d)
            self.prev_keys[key] = down

    def queue_turn(self, d):
        last = self.turn_queue[-1] if self.turn_queue else self.direction
        if d == last:
            return
        if d == (-last[0], -last[1]):  # no 180-degree turns
            return
        if len(self.turn_queue) < 2:
            self.turn_queue.append(d)

    # ---------- movement ----------
    def step(self):
        if self.turn_queue:
            self.direction = self.turn_queue.pop(0)

        hx, hy = self.segments[-1].grid
        dx, dy = self.direction
        nx, ny = hx + dx, hy + dy

        if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
            self.end_game()
            return

        body_cells = [s.grid for s in self.segments]
        growing = (nx, ny) == self.food.grid

        # moving into the cell the tail is about to leave is allowed
        check_cells = body_cells if growing else body_cells[:-1]
        if (nx, ny) in check_cells:
            self.end_game()
            return

        self.add_segment((nx, ny))

        if growing:
            self.score += 1
            destroy(self.food)
            self.spawn_food()
            self.update_score_text()
        else:
            tail = self.segments.pop(0)
            destroy(tail)

    # ---------- main loop ----------
    def update(self):
        camera.position = Vec3(0, 30, -24)
        camera.look_at(Vec3(0, 0, 0))
        camera.fov = 60

        self.handle_input()

        if self.game_over:
            return

        if self.food:
            self.food.rotation_y += time.dt * 120

        self.move_timer += time.dt
        delay = max(0.07, 0.22 - self.score * 0.006)
        if self.move_timer >= delay:
            self.move_timer = 0.0
            self.step()


def main():
    app = Ursina()
    window.title = '3D Snake'
    window.size = (1100, 750)
    SnakeGame()
    app.run()


if __name__ == '__main__':
    main()
