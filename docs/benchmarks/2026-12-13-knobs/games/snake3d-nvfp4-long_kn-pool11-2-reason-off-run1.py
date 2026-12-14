from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
Direction = Vec3

class SnakeSegment(Entity):
    def __init__(self, position, **kwargs):
        super().__init__(
            model='cube',
            color=color.green,
            scale=(0.9, 0.9, 0.9),
            position=position,
            shader=lit_with_shadows_shader,
            **kwargs
        )

class Food(Entity):
    def __init__(self, position, **kwargs):
        super().__init__(
            model='cube',
            color=color.red,
            scale=(0.85, 0.85, 0.85),
            position=position,
            shader=lit_with_shadows_shader,
            **kwargs
        )
        self.bob_time = 0

    def update(self):
        self.bob_time += time.dt
        self.y = self.position.y + 0.15 * abs(sin(self.bob_time * 3))
        self.rotation_y += 90 * time.dt

class SnakeGame:
    def __init__(self):
        self.entities = []
        self.score_text = None
        self.game_over_text = None
        self.instructions_text = None
        self.setup()

    def grid_to_world(self, gx, gy):
        x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        z = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return Vec3(x, 0.45, z)

    def setup(self):
        self.game_over = False
        self.score = 0
        self.speed = BASE_SPEED
        self.move_timer = 0
        self.direction = Direction(1, 0, 0)
        self.next_direction = Direction(1, 0, 0)
        self.grow_pending = 0

        self.clear_entities()
        self.build_board()
        self.build_snake()
        self.spawn_food()
        self.build_ui()

    def clear_entities(self):
        for e in self.entities:
            if e:
                destroy(e)
        self.entities.clear()

    def build_board(self):
        floor = Entity(
            model='cube',
            texture='white_cube',
            color=color.rgb(34, 85, 34),
            scale=(GRID_SIZE * CELL_SIZE, 0.4, GRID_SIZE * CELL_SIZE),
            y=-0.2,
            shader=lit_with_shadows_shader
        )
        self.entities.append(floor)

        grid_line_color = color.rgb(50, 110, 50)
        half = GRID_SIZE * CELL_SIZE / 2
        for i in range(GRID_SIZE + 1):
            pos = -half + i * CELL_SIZE
            h_line = Entity(
                model='cube', color=grid_line_color,
                scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
                position=(0, 0.01, pos)
            )
            v_line = Entity(
                model='cube', color=grid_line_color,
                scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
                position=(pos, 0.01, 0)
            )
            self.entities.append(h_line)
            self.entities.append(v_line)

        wall_color = color.rgb(80, 60, 40)
        wall_h = 0.8
        wall_t = 0.3
        wall_offset = half + wall_t / 2

        walls = [
            ((0, wall_h / 2, half + wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
            ((0, wall_h / 2, -half - wall_t / 2), (GRID_SIZE * CELL_SIZE + wall_t * 2, wall_h, wall_t)),
            ((half + wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE + wall_t * 2)),
            ((-half - wall_t / 2, wall_h / 2, 0), (wall_t, wall_h, GRID_SIZE * CELL_SIZE + wall_t * 2)),
        ]
        for pos, sc in walls:
            w = Entity(model='cube', color=wall_color, position=pos, scale=sc,
                       shader=lit_with_shadows_shader)
            self.entities.append(w)

    def build_snake(self):
        self.snake = []
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        for i in range(3):
            gx = start_x - i
            pos = self.grid_to_world(gx, start_y)
            seg = SnakeSegment(pos)
            if i == 0:
                seg.color = color.rgb(0, 200, 0)
                seg.scale = (0.95, 0.95, 0.95)
            else:
                shade = max(0, 200 - i * 15)
                seg.color = color.rgb(0, shade, 0)
            self.snake.append({'grid': (gx, start_y), 'entity': seg})
            self.entities.append(seg)

    def spawn_food(self):
        occupied = set(s['grid'] for s in self.snake)
        free = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free.append((x, y))
        if not free:
            self.end_game()
            return
        pos_grid = random.choice(free)
        world_pos = self.grid_to_world(*pos_grid)
        world_pos = Vec3(world_pos.x, 0.45, world_pos.z)
        self.food = Food(world_pos)
        self.food.grid_pos = pos_grid
        self.entities.append(self.food)

    def build_ui(self):
        self.score_text = Text(
            text=f'Score: 0',
            position=(-0.85, 0.45),
            scale=2,
            color=color.white,
            font='Consolas'
        )
        self.speed_text = Text(
            text=f'Speed: {self.speed:.1f}',
            position=(-0.85, 0.38),
            scale=1.5,
            color=color.rgb(200, 200, 200),
            font='Consolas'
        )
        self.game_over_text = Text(
            text='',
            position=(0, 0.05),
            scale=3,
            color=color.red,
            origin=(0, 0),
            font='Consolas'
        )
        self.instructions_text = Text(
            text='Arrow Keys / WASD to move | R to restart',
            position=(0, -0.45),
            scale=1.3,
            color=color.rgb(180, 180, 180),
            origin=(0, 0),
            font='Consolas'
        )

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'
        self.speed_text.text = f'Speed: {self.speed:.1f}'

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER\nPress R to restart'
        for seg in self.snake:
            seg['entity'].color = color.rgb(150, 50, 50)

    def restart(self):
        if self.food:
            destroy(self.food)
            if self.food in self.entities:
                self.entities.remove(self.food)
        self.setup()

    def get_input_direction(self):
        new_dir = None
        if held_keys['up arrow'] or held_keys['w']:
            new_dir = Direction(0, 0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            new_dir = Direction(0, 0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            new_dir = Direction(-1, 0, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            new_dir = Direction(1, 0, 0)
        return new_dir

    def move_snake(self):
        input_dir = self.get_input_direction()
        if input_dir:
            opposite = (
                (input_dir.x == -self.direction.x and input_dir.z == -self.direction.z)
            )
            if not opposite:
                self.next_direction = input_dir

        self.direction = self.next_direction

        head = self.snake[0]
        new_gx = head['grid'][0] + int(self.direction.x)
        new_gy = head['grid'][1] + int(self.direction.z)

        if new_gx < 0 or new_gx >= GRID_SIZE or new_gy < 0 or new_gy >= GRID_SIZE:
            self.end_game()
            return

        new_grid = (new_gx, new_gy)

        body_check = list(s['grid'] for s in self.snake)
        if self.grow_pending <= 0 and len(body_check) > 1:
            body_check = body_check[:-1]
        if new_grid in body_check:
            self.end_game()
            return

        old_head = self.snake.pop()
        destroy(old_head['entity'])
        if old_head['entity'] in self.entities:
            self.entities.remove(old_head['entity'])

        new_pos = self.grid_to_world(new_gx, new_gy)
        head_seg = SnakeSegment(new_pos)
        head_seg.color = color.rgb(0, 220, 0)
        head_seg.scale = (0.95, 0.95, 0.95)
        self.snake.insert(0, {'grid': new_grid, 'entity': head_seg})
        self.entities.append(head_seg)

        for i, seg in enumerate(self.snake[1:], 1):
            shade = max(0, 200 - i * 8)
            seg['entity'].color = color.rgb(0, shade, 0)

        if new_grid == self.food.grid_pos:
            self.score += 10
            self.grow_pending += 1
            self.speed = min(MAX_SPEED, BASE_SPEED + self.score * SPEED_INCREMENT / 10)
            destroy(self.food)
            if self.food in self.entities:
                self.entities.remove(self.food)
            self.spawn_food()
            self.update_score()

        if self.grow_pending > 0:
            self.grow_pending -= 1
            tail = self.snake[-1]
            tg = tail['grid']
            new_tail_pos = self.grid_to_world(tg[0], tg[1])
            extra_seg = SnakeSegment(new_tail_pos)
            idx = len(self.snake)
            shade = max(0, 200 - idx * 8)
            extra_seg.color = color.rgb(0, shade, 0)
            self.snake.append({'grid': tg, 'entity': extra_seg})
            self.entities.append(extra_seg)

    def update(self):
        if held_keys['r']:
            self.restart()
            held_keys['r'] = False
            return

        if self.game_over:
            return

        self.move_timer += time.dt
        interval = 1.0 / self.speed
        if self.move_timer >= interval:
            self.move_timer -= interval
            self.move_snake()

game = SnakeGame()

def input(key):
    if key == 'r':
        game.restart()

app.run()
