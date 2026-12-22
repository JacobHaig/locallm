from ursina import *
import random

GRID_SIZE = 20
START_SPEED = 4.0   # steps per second
MAX_SPEED = 14.0
SPEED_GAIN = 0.25   # added per food eaten


def grid_to_world(gx, gz):
    """Convert grid coordinates to world coordinates (board centered at origin)."""
    return Vec3(gx - GRID_SIZE // 2 + 0.5, 0, gz - GRID_SIZE // 2 + 0.5)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.build_board()
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=1.4, color=color.white)
        self.msg = Text(text='', position=(0, 0), origin=(0, 0),
                        scale=2, color=color.yellow)
        self.new_game()

    def build_board(self):
        # floor
        Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
               color=color.dark_gray, y=-0.5, double_sided=True)
        # simple grid lines
        for i in range(GRID_SIZE + 1):
            p = i - GRID_SIZE / 2
            Entity(model='plane', scale=(0.05, 1, GRID_SIZE),
                   position=(p, -0.49, 0), color=color.gray, double_sided=True)
            Entity(model='plane', scale=(GRID_SIZE, 1, 0.05),
                   position=(0, -0.49, p), color=color.gray, double_sided=True)
        # walls
        wall_color = color.color(20, 0.6, 0.5)
        h = GRID_SIZE / 2
        Entity(model='cube', scale=(GRID_SIZE + 2, 1.5, 1),
               position=(0, 0.25, -h - 0.5), color=wall_color, collider='box')
        Entity(model='cube', scale=(GRID_SIZE + 2, 1.5, 1),
               position=(0, 0.25, h + 0.5), color=wall_color, collider='box')
        Entity(model='cube', scale=(1, 1.5, GRID_SIZE),
               position=(-h - 0.5, 0.25, 0), color=wall_color, collider='box')
        Entity(model='cube', scale=(1, 1.5, GRID_SIZE),
               position=(h + 0.5, 0.25, 0), color=wall_color, collider='box')

    def new_game(self):
        # clear old segments / food
        for e in self.segments + self.extra:
            destroy(e)
        self.segments = []
        self.extra = []
        self.score_text.enabled = True
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.speed = START_SPEED
        self.grow_pending = 0
        self.msg.text = ''

        # snake starts in the middle, moving right
        cx, cz = GRID_SIZE // 2, GRID_SIZE // 2
        self.snake = [(cx, cz), (cx - 1, cz), (cx - 2, cz)]
        self.direction = Vec2(1, 0)
        self.pending_dir = Vec2(1, 0)

        for gx, gz in self.snake:
            e = Entity(model='cube', position=grid_to_world(gx, gz),
                       scale=0.95, color=color.green)
            self.segments.append(e)
        self.segments[0].color = color.lime

        self.spawn_food()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                if (x, z) not in self.snake]
        if not free:
            self.end_game('YOU WIN!')
            return
        self.food_pos = random.choice(free)
        e = Entity(model='cube', position=grid_to_world(*self.food_pos),
                   scale=0.8, color=color.red, y=0.1)
        self.extra.append(e)

    def update(self):
        if self.game_over:
            if held_keys['r']:
                self.new_game()
            return

        # steering input
        new_dir = None
        if held_keys['up arrow'] or held_keys['w']:
            new_dir = Vec2(0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            new_dir = Vec2(0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            new_dir = Vec2(-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            new_dir = Vec2(1, 0)
        if new_dir is not None and (new_dir + self.pending_dir).length() > 0.001:
            self.pending_dir = new_dir

        self.timer += time.dt
        if self.timer >= 1.0 / self.speed:
            self.timer = 0.0
            self.step()

    def step(self):
        self.direction = self.pending_dir
        hx, hz = self.snake[0]
        nx = hx + int(self.direction.x)
        nz = hz + int(self.direction.y)

        # wall collision
        if not (0 <= nx < GRID_SIZE and 0 <= nz < GRID_SIZE):
            self.end_game('GAME OVER - hit the wall!')
            return

        # self collision (tail cell is fine if not growing)
        body = self.snake if self.grow_pending > 0 else self.snake[:-1]
        if (nx, nz) in body:
            self.end_game('GAME OVER - hit yourself!')
            return

        # move snake
        self.snake.insert(0, (nx, nz))
        new_head = Entity(model='cube', position=grid_to_world(nx, nz),
                          scale=0.95, color=color.lime)
        self.segments.insert(0, new_head)
        self.segments[-1].color = color.green

        # eat food?
        if (nx, nz) == self.food_pos:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.speed = min(MAX_SPEED, START_SPEED + self.score * SPEED_GAIN)
            self.grow_pending += 1
            for e in self.extra:
                destroy(e)
            self.extra = []
            self.spawn_food()

        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            tail = self.snake.pop()
            e = self.segments.pop()
            destroy(e)

    def end_game(self, message):
        self.game_over = True
        self.msg.text = message + '\nPress R to restart'


def main():
    app = Ursina()
    window.title = '3D Snake'

    camera.position = (0, 22, 18)
    camera.rotation = (50, 0, 0)

    game = Game()

    app.run()


if __name__ == '__main__':
    main()
