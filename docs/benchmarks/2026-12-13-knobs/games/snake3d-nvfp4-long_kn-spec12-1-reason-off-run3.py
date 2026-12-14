from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 0.22
SPEED_INCREMENT = 0.004
MIN_SPEED = 0.07

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

Entity.default_shader = lit_with_shadows_shader

Direction = Vec3

class SnakeSegment(Entity):
    def __init__(self, position, **kwargs):
        super().__init__(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=position,
            color=color.green,
            shader=lit_with_shadows_shader,
            **kwargs
        )

class Food(Entity):
    def __init__(self, position, **kwargs):
        super().__init__(
            model='cube',
            scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
            position=position,
            color=color.red,
            shader=lit_with_shadows_shader,
            **kwargs
        )
        self.base_y = position[1]
        self.time = 0.0

    def update(self):
        self.time += time.dt
        self.y = self.base_y + 0.15 * abs(sin(self.time * 3.0))
        self.rotation_y += time.dt * 90

class Wall(Entity):
    def __init__(self, position, scale, **kwargs):
        super().__init__(
            model='cube',
            position=position,
            scale=scale,
            color=color.rgb(80, 80, 100),
            shader=lit_with_shadows_shader,
            **kwargs
        )

class Game:
    def __init__(self):
        self.entities = []
        self.start()

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return Vec3(wx, CELL_SIZE * 0.45, wz)

    def start(self):
        self.clear()
        self.snake = []
        self.direction = Direction(1, 0, 0)
        self.next_direction = Direction(1, 0, 0)
        self.grow_pending = 0
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0
        self.move_interval = INITIAL_SPEED
        self.build_board()
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        for i in range(3):
            gx = start_x - i
            pos = self.grid_to_world(gx, start_y)
            seg = SnakeSegment(pos)
            if i == 0:
                seg.color = color.lime
            self.snake.append((gx, start_y))
            self.entities.append(seg)
        self.spawn_food()
        update_score_text()

    def clear(self):
        for e in self.entities:
            destroy(e)
        self.entities.clear()
        self.snake.clear()

    def build_board(self):
        floor = Entity(
            model='cube',
            scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
            position=(0, -0.05, 0),
            color=color.rgb(34, 85, 34),
            shader=lit_with_shadows_shader
        )
        self.entities.append(floor)

        for gx in range(GRID_SIZE):
            for gy in range(GRID_SIZE):
                if (gx + gy) % 2 == 0:
                    pos = self.grid_to_world(gx, gy)
                    tile = Entity(
                        model='cube',
                        scale=(CELL_SIZE * 0.98, 0.02, CELL_SIZE * 0.98),
                        position=(pos.x, 0.01, pos.z),
                        color=color.rgb(40, 100, 40),
                        shader=lit_with_shadows_shader
                    )
                    self.entities.append(tile)

        wall_h = CELL_SIZE * 1.2
        wall_t = CELL_SIZE * 0.3
        half = GRID_SIZE * CELL_SIZE / 2

        walls = [
            ((0, wall_h / 2, half + wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
            ((0, wall_h / 2, -half - wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
            ((half + wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE)),
            ((-half - wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE)),
        ]
        for pos, sc in walls:
            w = Wall(pos, sc)
            self.entities.append(w)

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for gx in range(GRID_SIZE):
            for gy in range(GRID_SIZE):
                if (gx, gy) not in occupied:
                    free.append((gx, gy))
        if not free:
            self.end_game()
            return
        gx, gy = random.choice(free)
        pos = self.grid_to_world(gx, gy)
        self.food = Food(pos)
        self.food.grid_pos = (gx, gy)
        self.entities.append(self.food)

    def get_direction(self, key):
        if key in ('left arrow', 'a'):
            return Direction(-1, 0, 0)
        if key in ('right arrow', 'd'):
            return Direction(1, 0, 0)
        if key in ('up arrow', 'w'):
            return Direction(0, 0, 1)
        if key in ('down arrow', 's'):
            return Direction(0, 0, -1)
        return None

    def end_game(self):
        self.game_over = True
        game_over_text.enabled = True
        restart_text.enabled = True
        for seg in self.snake_entities():
            seg.color = color.rgb(150, 30, 30)

    def snake_entities(self):
        return [e for e in self.entities if isinstance(e, SnakeSegment)]

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction

        head_gx, head_gy = self.snake[-1]
        new_gx = head_gx + int(self.direction.x)
        new_gy = head_gy + int(self.direction.z)

        if new_gx < 0 or new_gx >= GRID_SIZE or new_gy < 0 or new_gy >= GRID_SIZE:
            self.end_game()
            return

        new_pos = (new_gx, new_gy)

        if new_pos in self.snake:
            self.end_game()
            return

        ate = False
        if hasattr(self, 'food') and new_pos == self.food.grid_pos:
            ate = True

        new_seg = SnakeSegment(self.grid_to_world(new_gx, new_gy))
        self.entities.append(new_seg)
        self.snake.append(new_pos)

        segs = self.snake_entities()
        if len(segs) >= 2:
            segs[-1].color = color.lime
            segs[-2].color = color.green
        if len(segs) >= 3:
            segs[-3].color = color.green

        if ate:
            self.score += 1
            self.move_interval = max(MIN_SPEED, INITIAL_SPEED - self.score * SPEED_INCREMENT)
            destroy(self.food)
            self.entities.remove(self.food)
            self.spawn_food()
            update_score_text()
        else:
            old_gx, old_gy = self.snake.pop(0)
            old_seg = segs[0]
            destroy(old_seg)
            self.entities.remove(old_seg)

    def update(self):
        if self.game_over:
            return
        self.move_timer += time.dt
        if self.move_timer >= self.move_interval:
            self.move_timer = 0.0
            self.step()

game_over_text = Text(
    text='GAME OVER',
    position=(0, 0.3, 0),
    scale=3,
    origin=(0, 0),
    color=color.red,
    font='Consolas',
    enabled=False
)

restart_text = Text(
    text='Press R to restart',
    position=(0, 0.15, 0),
    scale=1.8,
    origin=(0, 0),
    color=color.white,
    font='Consolas',
    enabled=False
)

score_text = Text(
    text='Score: 0',
    position=(-0.85, 0.45),
    scale=1.8,
    color=color.white,
    font='Consolas'
)

def update_score_text():
    score_text.text = f'Score: {game.score}'

game = Game()

def input(key):
    if game.game_over:
        if key == 'r':
            game_over_text.enabled = False
            restart_text.enabled = False
            game.start()
        return

    d = game.get_direction(key)
    if d is not None:
        if (d.x + game.direction.x, d.z + game.direction.z) != (0, 0):
            game.next_direction = d

app.run()
