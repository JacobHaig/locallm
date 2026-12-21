from ursina import *
import random

# ---------------------------------------------------------------- settings
GRID_SIZE = 20                 # 20 x 20 board
CELL_SIZE = 1.0
HALF = (GRID_SIZE - 1) / 2.0

START_LENGTH = 3
BASE_STEP_TIME = 0.22          # seconds per move at speed level 1
MIN_STEP_TIME = 0.07           # fastest allowed step time
LEVEL_EVERY = 3                # food eaten per speed level
STEP_DECREASE = 0.012

DIR_UP = (0, 1)
DIR_DOWN = (0, -1)
DIR_LEFT = (-1, 0)
DIR_RIGHT = (1, 0)

OPPOSITE = {DIR_UP: DIR_DOWN, DIR_DOWN: DIR_UP, DIR_LEFT: DIR_RIGHT, DIR_RIGHT: DIR_LEFT}

# every spelling that may show up in held_keys / on_key_press is mapped here
KEY_DIRECTIONS = {
    'w': DIR_UP, 'up': DIR_UP, 'up arrow': DIR_UP, 'arrow up': DIR_UP,
    's': DIR_DOWN, 'down': DIR_DOWN, 'down arrow': DIR_DOWN, 'arrow down': DIR_DOWN,
    'a': DIR_LEFT, 'left': DIR_LEFT, 'left arrow': DIR_LEFT, 'arrow left': DIR_LEFT,
    'd': DIR_RIGHT, 'right': DIR_RIGHT, 'right arrow': DIR_RIGHT, 'arrow right': DIR_RIGHT,
}

RESTART_KEYS = ('r',)


def cell_position(cx, cy, y=0.5):
    """grid cell -> world position (board is centered on the origin)"""
    return Vec3((cx - HALF) * CELL_SIZE, y, (cy - HALF) * CELL_SIZE)


# ---------------------------------------------------------------- the game
class Snake3D(App):
    def __init__(self):
        super().__init__(title='3D Snake')

        window.exit_button.visible = False
        window.fps_counter.enabled = False
        mouse.visible = False

        self.direction = DIR_RIGHT
        self.pending = []
        self.snake = []
        self.segments = []
        self.food = None
        self.food_pos = None
        self.score = 0
        self.level = 1
        self.step_time = BASE_STEP_TIME
        self.move_timer = 0.0
        self.anim_time = 0.0
        self.running = False
        self._key_state = {}

        DirectionalLight(rotation=(45, -25, 0))
        DirectionalLight(rotation=(-40, 150, 0), color=color.rgb(70, 80, 120))

        self.build_board()
        self.build_ui()
        self.reset()

    # ---------------------------------------------------------- world
    def build_board(self):
        Entity(model='cube', position=(0, -0.5, 0),
               scale=(GRID_SIZE, 1, GRID_SIZE), color=color.rgb(40, 50, 66))

        # subtle grid lines
        line = color.rgb(78, 92, 112)
        for i in range(GRID_SIZE + 1):
            off = -GRID_SIZE / 2 + i * CELL_SIZE
            Entity(model='cube', position=(off, 0.01, 0),
                   scale=(0.04, 0.02, GRID_SIZE), color=line)
            Entity(model='cube', position=(0, 0.01, off),
                   scale=(GRID_SIZE, 0.02, 0.04), color=line)

        # walls
        wall = color.rgb(190, 95, 65)
        off = GRID_SIZE / 2 + 0.35
        Entity(model='cube', position=(0, 0.4, -off), scale=(GRID_SIZE + 1.3, 0.8, 0.7), color=wall)
        Entity(model='cube', position=(0, 0.4, off), scale=(GRID_SIZE + 1.3, 0.8, 0.7), color=wall)
        Entity(model='cube', position=(-off, 0.4, 0), scale=(0.7, 0.8, GRID_SIZE + 1.3), color=wall)
        Entity(model='cube', position=(off, 0.4, 0), scale=(0.7, 0.8, GRID_SIZE + 1.3), color=wall)

        # camera looking down at the board
        camera.position = (0, 19, -19)
        camera.rotation = (42, 0, 0)

    def build_ui(self):
        self.score_text = Text(text='Score: 0', position=(-0.87, 0.45), scale=1.7, color=color.white)
        self.speed_text = Text(text='Speed: 1', position=(-0.87, 0.38), scale=1.2, color=color.light_gray)
        Text(text='Steer with Arrow Keys / WASD   -   Eat the yellow cube   -   Press R to restart',
             position=(0, -0.45), scale=1.0, color=color.gray)
        self.game_over_text = Text(text='GAME OVER', position=(0, 0.06), scale=3.5,
                                   color=color.red, enabled=False)
        self.game_over_subtext = Text(text='', position=(0, -0.06), scale=1.5,
                                      color=color.white, enabled=False)

    # ---------------------------------------------------------- game state
    def reset(self):
        for seg in self.segments:
            destroy(seg)
        self.segments = []

        if self.food:
            destroy(self.food)
        self.food = None
        self.food_pos = None

        row = GRID_SIZE // 2
        head_x = GRID_SIZE // 2
        self.snake = [(head_x - i, row) for i in range(START_LENGTH)]   # index 0 = head
        self.direction = DIR_RIGHT
        self.pending = []
        self.score = 0
        self.level = 1
        self.step_time = BASE_STEP_TIME
        self.move_timer = 0.0
        self.running = True

        for cell in self.snake:
            self.segments.append(Entity(model='cube', scale=0.9, position=cell_position(*cell)))
        self.refresh_segments()
        self.update_score_text()
        self.spawn_food()

        self.game_over_text.enabled = False
        self.game_over_subtext.enabled = False

    def spawn_food(self):
        taken = set(self.snake)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                if (x, y) not in taken]
        if not free:
            self.food_pos = None
            self.end_game(win=True)
            return
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube', scale=0.8, color=color.yellow,
                           position=cell_position(self.food_pos[0], self.food_pos[1], y=0.6))

    def update_score_text(self):
        self.score_text.text = f'Score: {self.score}'
        self.speed_text.text = f'Speed: {self.level}'

    def refresh_segments(self):
        n = len(self.segments)
        for i, (seg, cell) in enumerate(zip(self.segments, self.snake)):
            seg.position = cell_position(cell[0], cell[1])
            if i == 0:
                seg.color = color.rgb(140, 255, 130)
                seg.scale = 0.98
            else:
                t = i / max(1, n - 1)
                seg.color = color.lerp(color.green, color.rgb(12, 70, 35), t)
                seg.scale = 0.9

    def end_game(self, win=False):
        if not self.running:
            return
        self.running = False
        for seg in self.segments:
            seg.color = color.red
        self.game_over_text.text = 'YOU WIN!' if win else 'GAME OVER'
        self.game_over_text.color = color.green if win else color.red
        self.game_over_subtext.text = f'Score: {self.score}     Press R to restart'
        self.game_over_text.enabled = True
        self.game_over_subtext.enabled = True

    # ---------------------------------------------------------- movement
    def queue_direction(self, direction):
        if not self.running:
            return
        last = self.pending[-1] if self.pending else self.direction
        if direction == last or direction == OPPOSITE[last]:
            return
        if len(self.pending) < 2:
            self.pending.append(direction)

    def step(self):
        if self.pending:
            self.direction = self.pending.pop(0)

        hx, hy = self.snake[0]
        dx, dy = self.direction
        nx, ny = hx + dx, hy + dy

        # wall collision
        if not (0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE):
            self.end_game()
            return

        eats = (nx, ny) == self.food_pos
        body = self.snake if eats else self.snake[:-1]

        # self collision
        if (nx, ny) in body:
            self.end_game()
            return

        self.snake.insert(0, (nx, ny))
        self.segments.insert(0, Entity(model='cube', scale=0.98,
                                       position=cell_position(nx, ny)))

        if eats:
            self.score += 1
            self.level = 1 + self.score // LEVEL_EVERY
            self.step_time = max(MIN_STEP_TIME, BASE_STEP_TIME - (self.level - 1) * STEP_DECREASE)
            self.update_score_text()
            if self.food:
                destroy(self.food)
                self.food = None
            self.spawn_food()
        else:
            self.snake.pop()
            destroy(self.segments.pop())

        self.refresh_segments()

    # ---------------------------------------------------------- input
    @staticmethod
    def _held(name):
        try:
            if held_keys.get(name, 0):
                return True
        except (AttributeError, TypeError):
            pass
        try:
            return bool(input(name))
        except Exception:
            return False

    def poll_input(self):
        for name, direction in KEY_DIRECTIONS.items():
            now = self._held(name)
            was = self._key_state.get(name, False)
            self._key_state[name] = now
            if now and not was:
                self.queue_direction(direction)
        for name in RESTART_KEYS:
            now = self._held(name)
            was = self._key_state.get(name, False)
            self._key_state[name] = now
            if now and not was:
                self.reset()

    def on_key_press(self, key, modifiers=0):        # backup, in case the handler fires
        try:
            name = ' '.join(str(key).lower().replace('_', ' ').split())
        except Exception:
            return
        if name in RESTART_KEYS:
            self.reset()
            return
        direction = KEY_DIRECTIONS.get(name) or KEY_DIRECTIONS.get(name.replace('arrow ', ''))
        if direction:
            self.queue_direction(direction)

    # ---------------------------------------------------------- loop
    def update(self):
        self.poll_input()
        self.anim_time += time.dt

        if self.food:
            self.food.rotation_y += time.dt * 120
            self.food.y = 0.6 + sin(self.anim_time * 5) * 0.09

        if self.running:
            self.move_timer += time.dt
            if self.move_timer >= self.step_time:
                self.move_timer = 0.0
                self.step()


if __name__ == '__main__':
    Snake3D().run()
