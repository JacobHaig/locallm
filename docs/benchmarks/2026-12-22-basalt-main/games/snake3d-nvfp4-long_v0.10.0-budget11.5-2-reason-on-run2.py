import random
from ursina import *

GRID = 20

app = Ursina()
scene.background_color = color.rgb(25, 28, 40)

Camera.position = (0, 24, -17)
Camera.look_at(Vec3(0, 0, 0))
Camera.fov = 55


def cell_pos(cell):
    return Vec3(cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)


# Floor
Entity('cube', position=(0, -0.25, 0), scale=(GRID, 0.5, GRID), color=color.rgb(40, 70, 40))

# Walls
wall_color = color.rgb(90, 90, 110)
Entity('cube', position=(0, 0.5, GRID / 2 + 0.5), scale=(GRID + 2, 1, 1), color=wall_color)
Entity('cube', position=(0, 0.5, -GRID / 2 - 0.5), scale=(GRID + 2, 1, 1), color=wall_color)
Entity('cube', position=(GRID / 2 + 0.5, 0.5, 0), scale=(1, 1, GRID + 2), color=wall_color)
Entity('cube', position=(-GRID / 2 - 0.5, 0.5, 0), scale=(1, 1, GRID + 2), color=wall_color)

score_text = Text(text='Score: 0', position=(-0.8, 0.45), scale=1.8, origin=(-0.5, 0.5), color=color.white)
game_over_text = Text(text='GAME OVER\npress R to restart', origin=(0, 0), scale=2.2, color=color.red, enabled=False)


class SnakeGame:
    def __init__(self):
        self.segments = []
        self.ents = []
        self.food = None
        self.food_ent = None
        self.direction = (1, 0)
        self.pending_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.reset()

    def reset(self):
        for e in self.ents:
            destroy(e)
        self.ents = []
        if self.food_ent:
            destroy(self.food_ent)
            self.food_ent = None

        c = GRID // 2
        self.segments = [(c, c), (c - 1, c), (c - 2, c)]
        for i, seg in enumerate(self.segments):
            col = color.lime if i == 0 else color.green
            self.ents.append(Entity('cube', position=cell_pos(seg), scale=0.9, color=col))

        self.direction = (1, 0)
        self.pending_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        self.spawn_food()

    @property
    def interval(self):
        return max(0.06, 0.18 - self.score * 0.006)

    def spawn_food(self):
        free = [(i, j) for i in range(GRID) for j in range(GRID) if (i, j) not in self.segments]
        if not free:
            self.end_game()
            return
        self.food = random.choice(free)
        if self.food_ent:
            destroy(self.food_ent)
        self.food_ent = Entity('cube', position=cell_pos(self.food), scale=0.7, color=color.red,
                               rotation_y=45, rotation_x=45)

    def end_game(self):
        self.game_over = True
        game_over_text.enabled = True

    def steer(self, new_dir):
        cur = self.pending_direction
        if (new_dir[0] == -cur[0] and new_dir[1] == -cur[1]):
            return
        self.pending_direction = new_dir

    def handle_input(self):
        if held_keys['r']:
            self.reset()
            return
        if self.game_over:
            return
        if held_keys['up arrow'] or held_keys['w']:
            self.steer((0, 1))
        elif held_keys['down arrow'] or held_keys['s']:
            self.steer((0, -1))
        elif held_keys['left arrow'] or held_keys['a']:
            self.steer((-1, 0))
        elif held_keys['right arrow'] or held_keys['d']:
            self.steer((1, 0))

    def tick(self):
        self.direction = self.pending_direction
        d = self.direction
        head = self.segments[0]
        new_head = (head[0] + d[0], head[1] + d[1])

        eating = (new_head == self.food)
        body = self.segments if eating else self.segments[:-1]

        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID) or new_head in body:
            self.end_game()
            return

        self.segments.insert(0, new_head)
        head_ent = Entity('cube', position=cell_pos(new_head), scale=0.9, color=color.lime)
        self.ents.insert(0, head_ent)

        if eating:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            destroy(self.food_ent)
            self.food_ent = None
            self.food = None
            self.spawn_food()
        else:
            self.segments.pop()
            destroy(self.ents.pop())

        # recolor so head stays bright and body fades slightly
        for i, e in enumerate(self.ents):
            if i == 0:
                e.color = color.lime
            else:
                e.color = color.lerp(color.green, color.rgb(0, 90, 0), min(1.0, i / max(1, len(self.ents))))

    def update(self):
        self.handle_input()
        if self.game_over:
            return
        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.tick()
        if self.food_ent:
            self.food_ent.rotation_y += 90 * time.dt
            self.food_ent.y = 0.6 + 0.1 * abs(sin(time.time * 4))


game = SnakeGame()


def update():
    game.update()


app.run()
