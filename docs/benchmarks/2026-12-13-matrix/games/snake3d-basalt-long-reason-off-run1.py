from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.2
MIN_SPEED = 0.07
SPEED_INCREMENT = 0.003

app = Ursina()

window.color = color.rgb(20, 20, 40)
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

Direction = Vec3

class SnakeSegment(Entity):
    def __init__(self, position=(0, 0, 0), **kwargs):
        super().__init__(
            model='cube',
            color=color.rgb(50, 200, 50),
            scale=CELL_SIZE * 0.9,
            position=position,
            texture='white_cube',
            **kwargs
        )

class Food(Entity):
    def __init__(self, position=(0, 0, 0), **kwargs):
        super().__init__(
            model='cube',
            color=color.rgb(255, 50, 50),
            scale=CELL_SIZE * 0.8,
            position=position,
            texture='white_cube',
            **kwargs
        )
        self.bob_time = 0

    def update(self):
        dt = time.dt
        self.bob_time += dt
        self.y = 0.5 + abs(sin(self.bob_time * 3)) * 0.3
        self.rotation_y += 90 * dt

class Wall(Entity):
    def __init__(self, position, scale, **kwargs):
        super().__init__(
            model='cube',
            color=color.rgb(80, 80, 120),
            position=position,
            scale=scale,
            texture='white_cube',
            **kwargs
        )

class GameOverText(Entity):
    def __init__(self, **kwargs):
        super().__init__(
            text='GAME OVER\n\nPress R to restart',
            font='Consolas',
            color=color.white,
            scale=3,
            position=(0, 0, -1),
            origin=(0, 0),
            **kwargs
        )

class ScoreText(Entity):
    def __init__(self, **kwargs):
        super().__init__(
            text='Score: 0',
            font='Consolas',
            color=color.white,
            scale=2,
            position=(-0.85, 0.45),
            origin=(0, 0),
            **kwargs
        )

class SpeedText(Entity):
    def __init__(self, **kwargs):
        super().__init__(
            text='Speed: 1',
            font='Consolas',
            color=color.rgb(180, 180, 255),
            scale=1.5,
            position=(-0.85, 0.40),
            origin=(0, 0),
            **kwargs
        )

class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        self.game_over = False
        self.score = 0
        self.speed = BASE_SPEED
        self.speed_level = 1
        self.move_timer = 0
        self.grow_pending = 0

        if hasattr(self, 'game_over_text') and self.game_over_text:
            destroy(self.game_over_text)
            self.game_over_text = None

        for seg in self.snake_segments:
            destroy(seg)
        if self.food:
            destroy(self.food)

        self.snake_segments = []
        self.direction = Direction(1, 0, 0)
        self.next_direction = Direction(1, 0, 0)

        center = GRID_SIZE // 2
        start_pos = (center, 0, center)
        head = SnakeSegment(position=self.grid_to_world(start_pos))
        head.color = color.rgb(30, 255, 80)
        self.snake_segments.append(head)

        self.food = None
        self.spawn_food()

        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1'

    def grid_to_world(self, grid_pos):
        offset = GRID_SIZE / 2 - 0.5
        return (
            grid_pos[0] - offset,
            0.5,
            grid_pos[2] - offset
        )

    def world_to_grid(self, world_pos):
        offset = GRID_SIZE / 2 - 0.5
        return (
            int(round(world_pos[0] + offset)),
            int(round(world_pos[1] - 0.5)),
            int(round(world_pos[2] + offset))
        )

    def get_snake_grid_positions(self):
        positions = []
        for seg in self.snake_segments:
            gx, gy, gz = self.world_to_grid(seg.position)
            positions.append((gx, gy, gz))
        return positions

    def spawn_food(self):
        occupied = set()
        for seg in self.snake_segments:
            gx, gy, gz = self.world_to_grid(seg.position)
            occupied.add((gx, gz))

        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free_cells.append((x, 0, z))

        if free_cells:
            pos = random.choice(free_cells)
            world_pos = self.grid_to_world(pos)
            if self.food:
                self.food.position = world_pos
            else:
                self.food = Food(position=world_pos)

    def set_direction(self, new_dir):
        dot = self.direction.dot(new_dir)
        if dot < 0.99:
            self.next_direction = new_dir

    def check_collision(self, grid_pos):
        x, y, z = grid_pos
        if x < 0 or x >= GRID_SIZE or z < 0 or z >= GRID_SIZE:
            return True
        snake_positions = self.get_snake_grid_positions()
        head_grid = (x, z)
        for i, pos in enumerate(snake_positions):
            if i == 0:
                continue
            if (pos[0], pos[2]) == head_grid:
                return True
        return False

    def update(self):
        if self.game_over:
            return

        self.move_timer += time.dt
        if self.move_timer < self.speed:
            return

        self.move_timer = 0

        self.direction = self.next_direction

        head = self.snake_segments[0]
        head_grid = self.world_to_grid(head.position)
        new_grid = (
            head_grid[0] + int(self.direction.x),
            head_grid[1],
            head_grid[2] + int(self.direction.z)
        )

        if self.check_collision(new_grid):
            self.game_over = True
            self.game_over_text = GameOverText()
            head.color = color.rgb(255, 30, 30)
            return

        new_world = self.grid_to_world(new_grid)

        old_positions = [seg.position for seg in self.snake_segments]

        for i in range(len(self.snake_segments) - 1, 0, -1):
            self.snake_segments[i].position = old_positions[i - 1]

        head.position = new_world

        head.color = color.rgb(30, 255, 80)
        for i in range(1, len(self.snake_segments)):
            t = i / max(len(self.snake_segments), 1)
            r = int(30 + t * 20)
            g = int(200 - t * 80)
            b = int(50 + t * 30)
            self.snake_segments[i].color = color.rgb(r, g, b)

        food_grid = self.world_to_grid(self.food.position)
        if (new_grid[0], new_grid[2]) == (food_grid[0], food_grid[2]):
            self.score += 1
            score_text.text = f'Score: {self.score}'

            tail = self.snake_segments[-1]
            tail_pos = tail.position
            new_seg = SnakeSegment(position=tail_pos)
            self.snake_segments.append(new_seg)

            self.spawn_food()

            self.speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            self.speed_level = self.score + 1
            speed_text.text = f'Speed: {self.speed_level}'

    def update_colors(self):
        if self.game_over:
            return
        for i, seg in enumerate(self.snake_segments):
            if i == 0:
                seg.color = color.rgb(30, 255, 80)
            else:
                t = i / max(len(self.snake_segments), 1)
                r = int(30 + t * 20)
                g = int(200 - t * 80)
                b = int(50 + t * 30)
                seg.color = color.rgb(r, g, b)


def create_board():
    board = Entity(
        model='cube',
        color=color.rgb(40, 60, 40),
        position=(0, -0.05, 0),
        scale=(GRID_SIZE, 0.1, GRID_SIZE),
        texture='white_cube'
    )

    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            if (x + z) % 2 == 0:
                Entity(
                    model='cube',
                    color=color.rgb(50, 75, 50),
                    position=(x - GRID_SIZE / 2 + 0.5, 0.01, z - GRID_SIZE / 2 + 0.5),
                    scale=(CELL_SIZE, 0.02, CELL_SIZE),
                    texture='white_cube'
                )

    wall_h = 1.0
    wall_t = 0.3
    offset = GRID_SIZE / 2

    Wall(position=(0, wall_h / 2, offset + wall_t / 2), scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t))
    Wall(position=(0, wall_h / 2, -offset - wall_t / 2), scale=(GRID_SIZE + wall_t * 2, wall_h, wall_t))
    Wall(position=(offset + wall_t / 2, wall_h / 2, 0), scale=(wall_t, wall_h, GRID_SIZE))
    Wall(position=(-offset - wall_t / 2, wall_h / 2, 0), scale=(wall_t, wall_h, GRID_SIZE))


def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction(Direction(0, 0, -1))
    elif key in ('down arrow', 's'):
        game.set_direction(Direction(0, 0, 1))
    elif key in ('left arrow', 'a'):
        game.set_direction(Direction(-1, 0, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction(Direction(1, 0, 0))
    elif key == 'r':
        game.restart()


def update():
    game.update()
    game.update_colors()


camera = Entity(
    position=(0, 22, 18),
    rotation=(45, 0, 0)
)

create_board()

score_text = ScoreText()
speed_text = SpeedText()

game = SnakeGame()

app.run()
