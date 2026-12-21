from ursina import *
import random

GRID = 20
HALF = GRID / 2.0


def cell_to_world(x, y):
    return Vec3(x - HALF + 0.5, 0.5, y - HALF + 0.5)


def app():
    ursina = Ursina(title='3D Snake')
    window.borderless = False
    window.exit_button.visible = False
    window.fps_counter.enabled = False

    camera.position = (0, 26, -24)
    camera.rotation = (52, 0, 0)

    # ---- Board ----
    floor = Entity(model='plane', scale=GRID, texture='white_cube',
                   color=color.rgb(40, 90, 45), y=0)

    # checkerboard tiles for visual grid feel
    for x in range(GRID):
        for y in range(GRID):
            if (x + y) % 2 == 0:
                Entity(model='plane', scale=1, position=(x - HALF + 0.5, 0.01, y - HALF + 0.5),
                       color=color.rgb(50, 110, 55))

    # walls
    wall_h = 1.0
    wall_mat = color.rgb(120, 80, 50)
    for (px, py, sx, sz) in [
        (0, HALF, GRID + 1, 1),
        (0, -HALF, GRID + 1, 1),
        (HALF, 0, 1, GRID + 1),
        (-HALF, 0, 1, GRID + 1),
    ]:
        Entity(model='cube', scale=(sx, wall_h, sz),
               position=(px, wall_h / 2, py), color=wall_mat)

    # ---- UI ----
    score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white)
    game_over_text = Text(text='', position=(0, 0), origin=(0, 0), scale=2, color=color.red)
    hint_text = Text(text='Arrows / WASD to steer  |  R to restart',
                     position=(-0.85, -0.45), scale=1, color=color.light_gray)

    # ---- Game state ----
    state = {}

    def spawn_food():
        free = []
        occupied = set(state['cells'])
        for x in range(GRID):
            for y in range(GRID):
                if (x, y) not in occupied:
                    free.append((x, y))
        if not free:
            end_game('YOU WIN!')
            return
        cx, cy = random.choice(free)
        state['food_pos'] = (cx, cy)
        state['food'].position = cell_to_world(cx, cy)
        state['food'].color = color.red

    def reset():
        # clear old segments
        for e in state.get('segments', []):
            destroy(e)
        state['cells'] = [(9, 10), (9, 11), (9, 12)]  # head first, moving up (+y)
        state['direction'] = Vec2(0, 1)
        state['pending_dir'] = Vec2(0, 1)
        state['score'] = 0
        state['alive'] = True
        state['timer'] = 0.0
        state['base_speed'] = 0.18  # seconds per step

        state['segments'] = []
        for (cx, cy) in state['cells']:
            seg = Entity(model='cube', scale=1, position=cell_to_world(cx, cy),
                         color=color.green)
            state['segments'].append(seg)

        game_over_text.text = ''
        score_text.text = 'Score: 0'
        spawn_food()

    def end_game(msg):
        state['alive'] = False
        game_over_text.text = msg + '\nPress R to restart'
        for seg in state['segments']:
            seg.color = color.rgb(180, 40, 40)

    def step():
        state['direction'] = state['pending_dir']
        hx, hy = state['cells'][0]
        d = state['direction']
        nx, ny = hx + int(d.x), hy + int(d.y)

        # wall collision
        if nx < 0 or nx >= GRID or ny < 0 or ny >= GRID:
            end_game('GAME OVER!')
            return

        new_head = (nx, ny)
        # self collision (tail will move away unless we grow, but keep it simple & fair)
        body = state['cells']
        if new_head in body[:-1] if len(body) > 1 else False:
            end_game('GAME OVER!')
            return
        if new_head in body[:-1]:
            end_game('GAME OVER!')
            return

        ate = (new_head == state['food_pos'])

        # move snake: insert head, remove tail if not eating
        body.insert(0, new_head)
        if not ate:
            body.pop()
        state['cells'] = body

        # rebuild segment positions
        segs = state['segments']
        while len(segs) < len(body):
            seg = Entity(model='cube', scale=1, color=color.green)
            segs.append(seg)
        for i, (cx, cy) in enumerate(body):
            segs[i].position = cell_to_world(cx, cy)
            segs[i].color = color.lime if i == 0 else color.green

        if ate:
            state['score'] += 1
            score_text.text = f'Score: {state["score"]}'
            # head flash
            segs[0].scale = 1.2
            invoke(setattr, segs[0], 'scale', 1, delay=0.15)
            spawn_food()

    def input(key):
        if key in ('up arrow', 'w'):
            state['pending_dir'] = Vec2(0, 1)
        elif key in ('down arrow', 's'):
            state['pending_dir'] = Vec2(0, -1)
        elif key in ('left arrow', 'a'):
            state['pending_dir'] = Vec2(-1, 0)
        elif key in ('right arrow', 'd'):
            state['pending_dir'] = Vec2(1, 0)
        elif key == 'r':
            reset()

    def update():
        if not state['alive']:
            if held_keys['r']:
                pass  # handled in input
            return

        # prevent 180-degree reversal
        cur = state['direction']
        pend = state['pending_dir']
        if pend.x == -cur.x and pend.y == -cur.y:
            state['pending_dir'] = cur

        # speed increases with score
        speed = max(0.06, state['base_speed'] - state['score'] * 0.004)
        state['timer'] += time.dt
        while state['timer'] >= speed:
            state['timer'] -= speed
            step()
            if not state['alive']:
                break

    # ---- init ----
    state['segments'] = []
    state['food'] = Entity(model='cube', scale=0.8, color=color.red, y=0.5)
    state['cells'] = []
    reset()

    ursina.run()


if __name__ == '__main__':
    app()
