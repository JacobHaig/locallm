from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID = 20
CELL = 1.0
WALL_H = 0.5

Direction = Vec3
UP = Vec3(0, 0, 1)
DOWN = Vec3(0, 0, -1)
LEFT = Vec3(-1, 0, 0)
RIGHT = Vec3(1, 0, 0)

snake_model = Model(model='cube', scale=(CELL * 0.9, CELL * 0.5, CELL * 0.9),
                    color=color.green, shader=lit_with_shadows_shader)
head_model = Model(model='cube', scale=(CELL * 0.95, CELL * 0.6, CELL * 0.95),
                   color=color.lime, shader=lit_with_shadows_shader)
food_model = Model(model='sphere', scale=CELL * 0.7, color=color.red,
                   shader=lit_with_shadows_shader)

floor = Entity(model='plane', scale=(GRID * CELL, 1, GRID * CELL),
               position=(0, -0.01, 0), color=color.dark_gray,
               texture='white_cube', texture_scale=(GRID, GRID))

grid_lines = Entity(parent=floor, model=Mesh(vertices=[], triangles=[], mode='lines'),
                   color=color.gray, scale=(1, 1, 1))

def build_grid_lines():
    verts = []
    tris = []
    idx = 0
    half = GRID * CELL / 2
    for i in range(GRID + 1):
        x = -half + i * CELL
        verts.append((x, 0.01, -half))
        verts.append((x, 0.01, half))
        idx += 2
    for i in range(GRID + 1):
        z = -half + i * CELL
        verts.append((-half, 0.01, z))
        verts.append((half, 0.01, z))
        idx += 2
    grid_lines.model = Mesh(vertices=verts, mode='lines')

build_grid_lines()

wall_color = color.rgb(80, 80, 100)
half = GRID * CELL / 2
for pos, sc in [((0, WALL_H / 2, half + CELL / 2), (GRID * CELL + CELL, WALL_H, CELL / 2)),
                ((0, WALL_H / 2, -half - CELL / 2), (GRID * CELL + CELL, WALL_H, CELL / 2)),
                ((half + CELL / 2, WALL_H / 2, 0), (CELL / 2, WALL_H, GRID * CELL + CELL)),
                ((-half - CELL / 2, WALL_H / 2, 0), (CELL / 2, WALL_H, GRID * CELL + CELL))]:
    Entity(model='cube', position=pos, scale=sc, color=wall_color,
           shader=lit_with_shadows_shader)

DirectionalLight(y=30, rotation=(50, -30, 0), shadows=True)
AmbientLight(intensity=0.5)

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white)
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                  scale=1.5, color=color.orange)
game_over_text = Text(text='', position=(0, 0.5), origin=(0.5, 0.5),
                      scale=3, color=color.red)
restart_text = Text(text='', position=(0, 0.4), origin=(0.5, 0.5),
                    scale=2, color=color.yellow)

class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        self.game_over = False
        self.score = 0
        self.speed_level = 1
        self.base_interval = 0.2
        self.move_timer = 0
        self.direction = RIGHT
        self.next_direction = RIGHT
        self.snake = []
        cx, cz = GRID // 2, GRID // 2
        for i in range(3):
            self.snake.append((cx - i, cz))
        self.grow_pending = 0
        self.snake_entities = []
        self.head_entity = None
        self.food_entity = None
        game_over_text.text = ''
        restart_text.text = ''
        self._build_snake_visuals()
        self.spawn_food()
        self._update_ui()

    def _grid_to_world(self, gx, gz):
        wx = (gx - GRID / 2 + 0.5) * CELL
        wz = (gz - GRID / 2 + 0.5) * CELL
        return wx, 0.25, wz

    def _build_snake_visuals(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        for i, (gx, gz) in enumerate(self.snake):
            if i == 0:
                e = Entity(model='cube', scale=(CELL * 0.95, CELL * 0.6, CELL * 0.95),
                           color=color.lime, position=self._grid_to_world(gx, gz),
                           shader=lit_with_shadows_shader)
                self.head_entity = e
            else:
                shade = max(0.3, 1.0 - i * 0.03)
                c = color.lerp(color.green, color.dark_green, min(i / 15.0, 1.0))
                e = Entity(model='cube', scale=(CELL * 0.85, CELL * 0.5, CELL * 0.85),
                           color=c, position=self._grid_to_world(gx, gz),
                           shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID):
            for z in range(GRID):
                if (x, z) not in occupied:
                    free.append((x, z))
        if not free:
            self._end_game()
            return
        pos = random.choice(free)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(model='sphere', scale=CELL * 0.7,
                                  color=color.red,
                                  position=self._grid_to_world(pos[0], pos[1]),
                                  shader=lit_with_shadows_shader)
        self.food_pos = pos

    def _update_ui(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.speed_level}'

    def _end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        if self.head_entity:
            self.head_entity.color = color.red

    def _get_interval(self):
        return max(0.05, self.base_interval - (self.speed_level - 1) * 0.012)

    def set_direction(self, new_dir):
        if not self.game_over:
            self.next_direction = new_dir

    def update(self, dt):
        if self.game_over:
            return
        self.move_timer += dt
        interval = self._get_interval()
        if self.move_timer < interval:
            return
        self.move_timer = 0

        opp = {RIGHT: LEFT, LEFT: RIGHT, UP: DOWN, DOWN: UP}
        if self.next_direction != opp.get(self.direction):
            self.direction = self.next_direction

        head_x, head_z = self.snake[0]
        dx, dz = int(self.direction.x), int(self.direction.z)
        new_x, new_z = head_x + dx, head_z + dz

        if new_x < 0 or new_x >= GRID or new_z < 0 or new_z >= GRID:
            self._end_game()
            return

        new_head = (new_x, new_z)
        body_to_check = self.snake if self.grow_pending > 0 else self.snake[:-1]
        if new_head in body_to_check:
            self._end_game()
            return

        self.snake.insert(0, new_head)
        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            self.snake.pop()

        if new_head == self.food_pos:
            self.score += 1
            self.grow_pending += 1
            if self.score % 5 == 0:
                self.speed_level += 1
            self.spawn_food()

        self._update_snake_visuals()
        self._update_ui()

    def _update_snake_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            i = len(self.snake_entities)
            c = color.lerp(color.green, color.dark_green, min(i / 15.0, 1.0))
            e = Entity(model='cube', scale=(CELL * 0.85, CELL * 0.5, CELL * 0.85),
                       color=c, shader=lit_with_shadows_shader)
            self.snake_entities.append(e)
        while len(self.snake_entities) > len(self.snake):
            e = self.snake_entities.pop()
            destroy(e)
            self.head_entity = self.snake_entities[0] if self.snake_entities else None

        for i, (gx, gz) in enumerate(self.snake):
            e = self.snake_entities[i]
            e.position = self._grid_to_world(gx, gz)

        if self.head_entity:
            self.head_entity.color = color.lime

game = SnakeGame()

def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction(UP)
    elif key in ('down arrow', 's'):
        game.set_direction(DOWN)
    elif key in ('left arrow', 'a'):
        game.set_direction(LEFT)
    elif key in ('right arrow', 'd'):
        game.set_direction(RIGHT)
    elif key == 'r':
        game.restart()

def update():
    game.update(time.dt)

app.run()
