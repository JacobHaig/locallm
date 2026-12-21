from ursina import *
import random

GRID_SIZE = 20
HALF = GRID_SIZE // 2


def grid_to_world(cell):
    return Vec3(cell[0] - HALF + 0.5, 0.5, cell[1] - HALF + 0.5)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False

# ---- Board ----
floor = Entity(model='cube', scale=(GRID_SIZE, 0.5, GRID_SIZE),
               y=-0.25, color=color.hex('2e5d2e'))

wall_color = color.hex('999999')
Entity(model='cube', scale=(GRID_SIZE + 1, 1, 0.5), z=HALF + 0.25, y=0.25, color=wall_color)
Entity(model='cube', scale=(GRID_SIZE + 1, 1, 0.5), z=-HALF - 0.25, y=0.25, color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID_SIZE + 1), x=HALF + 0.25, y=0.25, color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID_SIZE + 1), x=-HALF - 0.25, y=0.25, color=wall_color)

# thin grid lines for readability
for i in range(GRID_SIZE + 1):
    Entity(model='cube', scale=(0.03, 0.01, GRID_SIZE),
           x=i - HALF, y=0.01, color=color.hex('3f7a3f'))
    Entity(model='cube', scale=(GRID_SIZE, 0.01, 0.03),
           z=i - HALF, y=0.01, color=color.hex('3f7a3f'))

# ---- Camera ----
camera.position = (0, 24, -20)
camera.look_at(Vec3(0, 0, 0))

# ---- UI ----
score_text = Text(text='Score: 0', position=(0, 0.45, 1),
                  scale=2, origin=(0, 0), color=color.white)
gameover_text = Text(text='GAME OVER - press R to restart', position=(0, 0.35, 1),
                     scale=1.8, origin=(0, 0), color=color.red, enabled=False)


class Game(Entity):
    def __init__(self, **kwargs):
        super().__init__(update=self.update, **kwargs)
        self.food = None
        self.reset()

    def reset(self):
        for seg in getattr(self, 'segments', []):
            destroy(seg)
        if self.food is not None:
            destroy(self.food)
        self.segments = []
        self.snake = [(HALF, HALF), (HALF - 1, HALF), (HALF - 2, HALF)]
        self.direction = Vec3(1, 0, 0)
        self.next_direction = self.direction
        self.score = 0
        self.game_over = False
        self.timer = 0.0

        mid_y = 0.5
        for i, cell in enumerate(self.snake):
            col = color.lime if i == 0 else color.green
            Entity(model='cube', scale=(0.9, 0.9, 0.9),
                   position=grid_to_world(cell), color=col)
        self.segments = list(self.scene.entities)  # placeholder, replaced below
        # rebuild visual list properly
        self.segments = [e for e in self.children] if False else []
        # simpler: track visuals in a dedicated list
        self.visuals = []
        for seg in self.snake:
            vis = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                         position=grid_to_world(seg),
                         color=color.lime if len(self.visuals) == 0 else color.green)
            self.visuals.append(vis)

        self.spawn_food()
        score_text.text = 'Score: 0'
        gameover_text.enabled = False

    def spawn_food(self):
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                if (x, z) not in self.snake]
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                           position=grid_to_world(self.food_pos) + Vec3(0, 0.1, 0),
                           color=color.red, rotation=(0, 45, 0))
        self.food.animate_rotation('y', self.food.rotation_y + 360,
                                   duration=2, loop=True)

    def step_interval(self):
        return max(0.07, 0.25 - self.score * 0.006)

    def update(self):
        if self.game_over:
            return
        self.timer += time.dt
        if self.timer >= self.step_interval():
            self.timer = 0.0
            self.step()

    def step(self):
        self.direction = self.next_direction
        head = self.snake[0]
        new_head = (head[0] + int(self.direction.x), head[1] + int(self.direction.z))

        hit_wall = not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE)
        hit_self = new_head in self.snake
        if hit_wall or hit_self:
            self.end_game()
            return

        growing = (new_head == self.food_pos)
        self.snake.insert(0, new_head)

        if growing:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            vis = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                         position=grid_to_world(new_head), color=color.green)
            self.visuals.append(vis)
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            self.snake.pop()

        for i, vis in enumerate(self.visuals):
            vis.position = grid_to_world(self.snake[i])
            vis.color = color.lime if i == 0 else color.green

    def end_game(self):
        self.game_over = True
        gameover_text.enabled = True


game = Game()


def set_direction(dx, dz):
    if game.game_over:
        return
    if dx == -game.next_direction.x and dz == -game.next_direction.z:
        return  # no 180-degree turns
    game.next_direction = Vec3(dx, 0, dz)


def input(key):
    if key in ('up arrow', 'w'):
        set_direction(0, 1)
    elif key in ('down arrow', 's'):
        set_direction(0, -1)
    elif key in ('left arrow', 'a'):
        set_direction(-1, 0)
    elif key in ('right arrow', 'd'):
        set_direction(1, 0)
    elif key == 'r' and game.game_over:
        game.reset()


app.run()
