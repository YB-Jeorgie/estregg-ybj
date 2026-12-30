#!/usr/bin/env python3

import sys, time, random, math, os, platform, json, argparse

VERSION = "estregg-ybj: version: v1.2.6"
SECRET_CODE = "354936"

# Cleanly handle cross-platform curses import
try:
    import curses
except ImportError:
    if platform.system() == 'Windows':
        print("❌ Error: 'windows-curses' is required to run ESTREGG on Windows.")
        print("👉 Please run: pip install windows-curses")
        sys.exit(1)
    else:
        raise

CLEAR_CMD = 'cls' if platform.system() == 'Windows' else 'clear'
SAVE_FILE = "estregg_save.json"
TOTAL_LEVELS = 100


class ESTREGG:

    def __init__(self, stdscr):
        self.scr = stdscr

        try:
            curses.curs_set(0)
        except curses.error:
            pass

        self.scr.nodelay(True)

        if curses.has_colors():
            try:
                curses.start_color()
                curses.use_default_colors()
                curses.init_pair(1, curses.COLOR_CYAN, -1)     # Wormhole / A Button / START Box
                curses.init_pair(2, curses.COLOR_RED, -1)      # Fire / B Button / NEW GAME Box
                curses.init_pair(3, curses.COLOR_GREEN, -1)    # Thrusters / Y Button / Progress Bar
                curses.init_pair(4, curses.COLOR_MAGENTA, -1)  # White Hole / X Button / PROGRESS Box
                curses.init_pair(5, curses.COLOR_WHITE, -1)    # Rocket / D-Pad
                curses.init_pair(6, curses.COLOR_YELLOW, -1)   # Stars / Shining Text
                curses.init_pair(7, curses.COLOR_CYAN, -1)     # Planets
            except curses.error:
                pass

        self.current_screen = 'TITLE'
        self.galaxy_num = 1
        self.code_clue_level = random.randint(1, TOTAL_LEVELS)
        self.world_x, self.world_y = 30.0, 15.0
        self.cam_x, self.cam_y = 0.0, 0.0
        self.direction = 'UP'
        self.autopilot = False
        self.zoom = 1.0
        self.settings_open = False
        self.info_open = False
        self.manual_open = False
        self.star_info_open = False
        self.focused_star_details = None

        self.cmd_prompt_open = False
        self.cmd_input = ""

        self.show_stars = True
        self.speed_multiplier = 1.0
        self.last_input_source = "Keyboard"
        self.last_pressed_key = "None"

        self.is_landed = False
        self.current_landed_planet = None
        self.launch_charge = 0
        self.cooldown_landing = 0

        self.dpad_state = {'UP': False, 'DOWN': False, 'LEFT': False, 'RIGHT': False}
        self.action_state = {'A': False, 'B': False, 'X': False, 'Y': False}

        # Added event & easter-egg states
        self.a_press_count = 0
        self.a_glitch_used_this_level = False
        self.a_glitch_end_time = 0.0

        self.key_history = []
        self.recent_keys_timed = []  # list of (key_char, timestamp)

        self.villain_transmission_msg = None
        self.villain_transmission_end_time = 0.0
        self.villain_messages = [
            "📡 VILLAIN TRANSMISSION: Calling all villains! The ESTREGG sector is ripe for takeover...",
            "📡 VILLAIN TRANSMISSION: Calling all villains! Shadows gather across the cosmos—join the dark alliance!",
            "📡 VILLAIN TRANSMISSION: Calling all villains! Mysterious signal detected: 'No hero can stop our grand scheme!'",
            "📡 VILLAIN TRANSMISSION: Calling all villains! Every rogue mastermind on frequency 00.00—report in!"
        ]

        self.spaghetti_planet_spawned = False
        self.g_press_count = 0
        self.gameoverse_portal = None
        self.gameoverse_portal_end_time = 0.0

        self.glitch_dimension_end_time = 0.0
        self.eamp_used_this_level = False
        self.mr_puzzles_takeover = False

        self.stars = []
        self._generate_galaxy_content()
        self.load_progress()

    def get_progress_pct(self):
        return min(100, int((self.galaxy_num / TOTAL_LEVELS) * 100))

    def get_progress_bar_str(self, width=20):
        pct = self.get_progress_pct()
        filled = int(width * (pct / 100.0))
        empty = width - filled
        return f"[{'#' * filled}{' ' * empty}] {pct}%"

    def _generate_galaxy_content(self):
        planet_types = ['ring', 'gas', 'rock']
        prefix = f"ESTREGG-G{self.galaxy_num}-"
        self.planets = []
        for i in range(10):
            angle = random.uniform(0, 2 * math.pi)
            dist = random.uniform(40, 280)
            planet = {
                'x': math.cos(angle) * dist,
                'y': math.sin(angle) * dist,
                'name': f"{prefix}Planet-{i+1}",
                'flagged': False,
                'type': random.choice(planet_types)
            }
            if self.galaxy_num == self.code_clue_level and i == 0:
                planet['clue'] = f"DIGITS:{SECRET_CODE}"
            self.planets.append(planet)

        self.wormholes = [
            {'x': 180, 'y': 180, 'name': f"ESTREGG Hyper-Portal Alpha-{self.galaxy_num}"},
            {'x': -180, 'y': -180, 'name': f"ESTREGG Hyper-Portal Beta-{self.galaxy_num}"}
        ]

        self.black_hole = {'x': 0, 'y': -140, 'name': 'Sagittarius A*'}
        self.white_hole = {'x': -180, 'y': 100, 'name': 'Polaris Emitter'}
        self.stars = []

        # Reset per-level additions and counters
        self.a_press_count = 0
        self.a_glitch_used_this_level = False
        self.spaghetti_planet_spawned = False
        self.g_press_count = 0
        self.gameoverse_portal = None
        self.eamp_used_this_level = False

    def save_progress(self):
        data = {
            'galaxy_num': self.galaxy_num,
            'code_clue_level': self.code_clue_level,
            'world_x': self.world_x,
            'world_y': self.world_y,
            'show_stars': self.show_stars,
            'speed_multiplier': self.speed_multiplier
        }
        try:
            with open(SAVE_FILE, 'w') as f:
                json.dump(data, f)
        except Exception:
            pass

    def load_progress(self):
        if os.path.exists(SAVE_FILE):
            try:
                with open(SAVE_FILE, 'r') as f:
                    data = json.load(f)
                    self.galaxy_num = data.get('galaxy_num', 1)
                    self.code_clue_level = data.get('code_clue_level', random.randint(1, TOTAL_LEVELS))
                    self.world_x = data.get('world_x', 30.0)
                    self.world_y = data.get('world_y', 15.0)
                    self.show_stars = data.get('show_stars', True)
                    self.speed_multiplier = data.get('speed_multiplier', 1.0)
                    self._generate_galaxy_content()
            except Exception:
                pass

    def start_new_game(self):
        self.galaxy_num = 1
        self.code_clue_level = random.randint(1, TOTAL_LEVELS)
        self.world_x, self.world_y = 30.0, 15.0
        self.cam_x, self.cam_y = 0.0, 0.0
        self.autopilot = False
        self.is_landed = False
        self._generate_galaxy_content()
        self.save_progress()
        self.current_screen = 'GAME'

    def _safe_addstr(self, y, x, text, attr=curses.A_NORMAL):
        h, w = self.scr.getmaxyx()
        if 0 <= y < h:
            if x < 0:
                text = text[-x:]
                x = 0
            if x + len(text) >= w:
                text = text[:max(0, w - x - 1)]
            if text and x < w - 1:
                try:
                    self.scr.addstr(int(y), int(x), text, attr)
                except curses.error:
                    pass

    def _typewriter_line(self, y, x, text, attr=curses.A_NORMAL, delay=0.04, pause_after=0.0):
        typed = ""
        for ch in text:
            typed += ch
            self._safe_addstr(y, x, typed + "_", attr)
            self.scr.refresh()
            time.sleep(delay)
        self._safe_addstr(y, x, typed, attr)
        self.scr.refresh()
        if pause_after > 0:
            time.sleep(pause_after)

    def _wait_for_yn_choice(self, y, x):
        self.scr.nodelay(False)
        try:
            while True:
                self._safe_addstr(y, x, "Type Y or N: ", curses.color_pair(6) | curses.A_BOLD)
                self.scr.refresh()
                key = self.scr.getch()
                if key in (ord('y'), ord('Y')):
                    return 'Y'
                if key in (ord('n'), ord('N')):
                    return 'N'
        finally:
            self.scr.nodelay(True)

    def run_code_reveal_command(self):
        h, w = self.scr.getmaxyx()
        cx, cy = w // 2, h // 2

        # Briefly learn/scan the screen before revealing the code
        scan_frames = [
            "🔍 LEARNING SCREEN TELEMETRY...",
            "🔍 DECODING PLANETARY CLUES...",
            "🔍 EXTRACTING 6-DIGIT KEY..."
        ]
        for frame in scan_frames:
            self.scr.erase()
            self._safe_addstr(cy, max(2, cx - len(frame) // 2), frame, curses.color_pair(1) | curses.A_BOLD)
            self.scr.refresh()
            time.sleep(0.45)

        start_time = time.time()
        while time.time() - start_time < 10.0:
            rem = max(0, int(10.0 - (time.time() - start_time)))
            self.scr.erase()
            banner = f"=== CODE REVEALED: {SECRET_CODE} ==="
            sub = f"Clue sector detected in Level #{self.code_clue_level} | Returning in {rem}s..."
            self._safe_addstr(cy - 1, max(2, cx - len(banner) // 2), banner, curses.color_pair(6) | curses.A_BOLD)
            self._safe_addstr(cy + 1, max(2, cx - len(sub) // 2), sub, curses.color_pair(3) | curses.A_BOLD)
            self.scr.refresh()
            time.sleep(0.1)

    def run_ctrl_h_sequence(self):
        h, w = self.scr.getmaxyx()
        cx, cy = w // 2, h // 2

        self.scr.erase()
        prompt = "Enter the 6-digit code (clues are hidden in one randomized level; Esc to cancel):"
        self._safe_addstr(cy - 2, max(2, cx - len(prompt) // 2), prompt, curses.color_pair(6) | curses.A_BOLD)
        self.scr.refresh()

        entered = ""
        self.scr.nodelay(False)
        try:
            while True:
                box = f"> {entered.ljust(6, '_')}"
                self._safe_addstr(cy, max(2, cx - len(box) // 2), box, curses.color_pair(1) | curses.A_BOLD)
                self.scr.refresh()

                key = self.scr.getch()
                if key == 27:  # Esc cancels back to gameplay
                    return
                if key in (10, 13):
                    if len(entered) == 6:
                        break
                elif key in (8, 127, curses.KEY_BACKSPACE):
                    entered = entered[:-1]
                elif key in range(ord('0'), ord('9') + 1) and len(entered) < 6:
                    entered += chr(key)
        finally:
            self.scr.nodelay(True)

        self.scr.erase()
        self.scr.refresh()

        if entered != SECRET_CODE:
            err_msg = f"Invalid code '{entered}'. Returning to gameplay..."
            self._safe_addstr(cy, max(2, cx - len(err_msg) // 2), err_msg, curses.color_pair(2) | curses.A_BOLD)
            self.scr.refresh()
            time.sleep(2.0)
            return

        # Valid code sequence
        lines_and_delays = [
            ("Oh...", 2.5),
            ("Your here. I was wondering when will you come", 1.5),
            ("This Game is not what you think, Course it has planets and all, but this update, is more than enough", 5.6),
        ]

        start_y = max(2, cy - 4)
        for idx, (msg, pause_sec) in enumerate(lines_and_delays):
            x_pos = max(2, min(cx - len(msg) // 2, max(2, w - len(msg) - 4)))
            self._typewriter_line(start_y + idx * 2, x_pos, msg, curses.color_pair(5) | curses.A_BOLD, delay=0.035, pause_after=pause_sec)

        q_msg = "Do you want to know why I said that?"
        q_x = max(2, cx - len(q_msg) // 2)
        self._typewriter_line(start_y + 7, q_x, q_msg, curses.color_pair(6) | curses.A_BOLD, delay=0.035, pause_after=0.3)

        choice = self._wait_for_yn_choice(start_y + 9, max(2, cx - 10))
        self.scr.erase()
        self.scr.refresh()

        if choice == 'Y':
            reply = 'Then suit yourself... Go to "yb-jeorgie.github.io/estregg" then press Ctrl + H, then you will know'
            r_x = max(2, min(cx - len(reply) // 2, max(2, w - len(reply) - 4)))
            self._typewriter_line(cy, r_x, reply, curses.color_pair(3) | curses.A_BOLD, delay=0.035, pause_after=4.0)
        else:
            reply = "Then why are you still here?"
            r_x = max(2, cx - len(reply) // 2)
            self._typewriter_line(cy, r_x, reply, curses.color_pair(2) | curses.A_BOLD, delay=0.04, pause_after=2.5)
            self.current_screen = 'TITLE'

    def _init_stars(self, h, w):
        if not self.stars:
            star_classes = ['Class O (Blue)', 'Class B (Blue-White)', 'Class A (White)', 'Class F (Yellow-White)', 'Class G (Solar)', 'Class M (Red Dwarf)']
            safe_star_chars = ['.', '*', '+', 'o', 'x']
            for _ in range(4000):
                self.stars.append({
                    'x': random.randint(-1500, 1500),
                    'y': random.randint(-1500, 1500),
                    'char': random.choice(safe_star_chars),
                    'class': random.choice(star_classes),
                    'radius': round(random.uniform(0.5, 12.5), 2),
                    'mass': round(random.uniform(0.1, 25.0), 2)
                })

    def _draw_background_stars(self, h, w):
        self._init_stars(h, w)
        for star in self.stars[:120]:
            sx = (star['x'] + 1500) % w
            sy = (star['y'] + 1500) % h
            self._safe_addstr(sy, sx, star['char'], curses.color_pair(6) | curses.A_DIM)

    def trigger_level_advance(self):
        if self.galaxy_num >= TOTAL_LEVELS:
            self.save_progress()
            self.trigger_trophy_win_animation()
            self.current_screen = 'TITLE'
        else:
            self.trigger_wormhole_animation()
            self.galaxy_num += 1
            self._generate_galaxy_content()
            self.world_x, self.world_y = 0.0, 0.0
            self.cam_x, self.cam_y = 0.0, 0.0
            self.save_progress()

    def trigger_wormhole_animation(self):
        h, w = self.scr.getmaxyx()
        center_x, center_y = w // 2, h // 2
        for step in range(35):
            self.scr.erase()
            for _ in range(120):
                sx = random.randint(0, max(1, w - 2))
                sy = random.randint(0, max(1, h - 1))
                length = random.randint(2, max(3, step // 3))
                trail = "=" if abs(sx - center_x) > abs(sy - center_y) else "|"
                for l in range(length):
                    self._safe_addstr(sy, min(w - 2, sx + l), trail, curses.color_pair(1) | curses.A_BOLD)
            self._safe_addstr(center_y - 1, center_x - 5, ">>>>====>>", curses.color_pair(5) | curses.A_BOLD)
            self._safe_addstr(center_y,     center_x - 18, "===>> ENTERING ESTREGG WORMHOLE >>==", curses.color_pair(1) | curses.A_BOLD)
            self._safe_addstr(center_y + 1, center_x - 5, ">>>>====>>", curses.color_pair(5) | curses.A_BOLD)
            self.scr.refresh()
            time.sleep(0.04)

        for step in range(25):
            self.scr.erase()
            radius = step * 2
            for angle in range(0, 360, 15):
                rad = math.radians(angle)
                ex = int(center_x + math.cos(rad) * radius)
                ey = int(center_y + math.sin(rad) * (radius / 2))
                self._safe_addstr(ey, ex, "@", curses.color_pair(4) | curses.A_BOLD)
            self._safe_addstr(center_y, center_x - 17, f"ESTREGG: ARRIVED IN LEVEL #{self.galaxy_num}", curses.color_pair(3) | curses.A_BOLD)
            self.scr.refresh()
            time.sleep(0.03)

    def trigger_last_level_sequence(self):
        self.galaxy_num = TOTAL_LEVELS
        self._generate_galaxy_content()
        self.world_x, self.world_y = 0.0, 0.0
        self.cam_x, self.cam_y = 0.0, 0.0

    def trigger_trophy_win_animation(self):
        h, w = self.scr.getmaxyx()
        cx = w // 2
        start_time = time.time()

        while time.time() - start_time < 10.0:
            self.scr.erase()
            elapsed = time.time() - start_time
            prog = min(1.0, elapsed / 4.0)

            for _ in range(30):
                self._safe_addstr(random.randint(0, h-1), random.randint(0, w-2), "*", curses.color_pair(6) | curses.A_DIM)

            ry = h // 2 + 2
            self._safe_addstr(ry - 1, cx - 2, " /\\ ", curses.color_pair(5) | curses.A_BOLD)
            self._safe_addstr(ry,     cx - 2, "|==|", curses.color_pair(5) | curses.A_BOLD)
            self._safe_addstr(ry + 1, cx - 2, "/\"\"\\", curses.color_pair(5) | curses.A_BOLD)

            trophy_y = int(prog * (ry - 2))
            trophy_attr = curses.color_pair(6) | curses.A_BOLD | (curses.A_BLINK if int(elapsed * 8) % 2 == 0 else 0)
            self._safe_addstr(trophy_y, cx - 2, "🏆", trophy_attr)

            if prog >= 0.9:
                for _ in range(40):
                    conf_char = random.choice(["*", "o", "+", "x", "@", "#"])
                    conf_color = random.choice([1, 2, 3, 4, 6])
                    self._safe_addstr(random.randint(0, h-1), random.randint(0, w-2), conf_char, curses.color_pair(conf_color) | curses.A_BOLD)

                win_attr = curses.color_pair(6) | curses.A_BOLD | (curses.A_REVERSE if int(elapsed * 10) % 2 == 0 else 0)
                self._safe_addstr(ry - 5, cx - 18, "✨ YOU COMPLETED ALL 100 LEVELS! ✨", win_attr)

            float_y = int((h // 2 + 6) + math.sin(elapsed * 3) * 2)
            save_msg = "💾 DON'T FORGET TO SAVE YOUR GAME WITH Ctrl + S !"
            save_attr = curses.color_pair(1) | curses.A_BOLD | (curses.A_BLINK if int(elapsed * 4) % 2 == 0 else 0)
            self._safe_addstr(float_y, cx - len(save_msg) // 2, save_msg, save_attr)

            self.scr.refresh()
            time.sleep(0.05)

    def trigger_jeorgie_animation(self):
        h, w = self.scr.getmaxyx()
        center_x = w // 2
        start_time = time.time()

        ship_art = [
            "     /\\     ",
            "    /  \\    ",
            "   | JE |   ",
            "  /| OR |\\  ",
            " | | GI | | ",
            " |_| E! |_| ",
            "    / || \\   ",
            "   /  ||  \\  "
        ]

        while time.time() - start_time < 10.0:
            self.scr.erase()
            elapsed = time.time() - start_time
            progress = elapsed / 10.0

            ship_y = int((h + len(ship_art)) * (1.0 - progress)) - len(ship_art)

            for _ in range(40):
                sx = random.randint(0, max(1, w - 2))
                sy = random.randint(0, max(1, h - 1))
                self._safe_addstr(sy, sx, ".", curses.color_pair(6) | curses.A_DIM)

            for idx, line in enumerate(ship_art):
                ly = ship_y + idx
                lx = center_x - len(line) // 2
                self._safe_addstr(ly, lx, line, curses.color_pair(5) | curses.A_BOLD)

            flame = random.choice(["  (  (  )  )  ", "   )  )  (   ", "  || || || || "])
            self._safe_addstr(ship_y + len(ship_art), center_x - len(flame) // 2, flame, curses.color_pair(2) | curses.A_BOLD)

            self._safe_addstr(h - 2, 2, f"🚀 LAUNCHING JEORGIE... [{10 - int(elapsed)}s]", curses.color_pair(3) | curses.A_BOLD)
            self.scr.refresh()
            time.sleep(0.05)

    def trigger_a_glitch_animation(self):
        h, w = self.scr.getmaxyx()
        glitch_chars = ["#", "%", "&", "@", "!", "?", "/", "\\", "~", "*"]
        start_time = time.time()
        while time.time() - start_time < 60.0:
            elapsed = time.time() - start_time
            remaining = max(0, int(60.0 - elapsed))
            self.scr.erase()
            for _ in range(max(40, (h * w) // 18)):
                gx = random.randint(0, max(1, w - 2))
                gy = random.randint(0, max(0, h - 1))
                gch = random.choice(glitch_chars)
                gcol = random.choice([1, 2, 3, 4, 5, 6])
                self._safe_addstr(gy, gx, gch, curses.color_pair(gcol) | curses.A_BOLD)

            banner = f"⚡ A-BUTTON OVERLOAD GLITCH! [{remaining}s left] ⚡"
            self._safe_addstr(max(1, h // 2), max(2, (w - len(banner)) // 2), banner, curses.color_pair(2) | curses.A_REVERSE | curses.A_BOLD)
            self.scr.refresh()
            time.sleep(0.06)

    def spawn_spaghetti_planet(self):
        if self.spaghetti_planet_spawned:
            return
        angle = random.uniform(0, 2 * math.pi)
        dist = random.uniform(50, 200)
        self.planets.append({
            'x': math.cos(angle) * dist,
            'y': math.sin(angle) * dist,
            'name': "Mario's Spaghetti Planet",
            'description': "A planet entirely made of spaghetti",
            'flagged': False,
            'type': 'spaghetti'
        })
        self.spaghetti_planet_spawned = True

    def spawn_gameoverse_portal(self):
        target_planet = self.planets[0] if self.planets else {'x': 50.0, 'y': 20.0, 'name': 'Unknown Planet'}
        self.gameoverse_portal = {
            'x': target_planet['x'] + 12.0,
            'y': target_planet['y'] + 6.0,
            'near_planet': target_planet['name'],
            'text': "GameOverse Portal: Discover a portal that leads to a mysterious dimension"
        }
        self.gameoverse_portal_end_time = time.time() + 20.0

    def trigger_multiverse_command(self):
        h, w = self.scr.getmaxyx()
        cx, cy = w // 2, h // 2

        zoom_out_start = time.time()
        while (time.time() - zoom_out_start) < 0.01:
            self.scr.erase()
            self._safe_addstr(cy, max(2, cx - 18), "🌌 ZOOMING OUT TO MULTIVERSE...", curses.color_pair(4) | curses.A_BOLD)
            self.scr.refresh()
            time.sleep(0.002)

        show_start = time.time()
        verses = [
            "[ ESTREGG PRIME UNIVERSE ]",
            "[ CARTOON VERSE: TOON REALMS & INK SKIES ]",
            "[ GAMEOVERSE & GLITCH DIMENSIONS ]",
            "[ PARALLEL GALAXY CLUSTERS ]"
        ]
        while (time.time() - show_start) < 10.0:
            elapsed = time.time() - show_start
            rem = max(0, int(10.0 - elapsed))
            self.scr.erase()
            for _ in range(60):
                sx = random.randint(0, max(1, w - 2))
                sy = random.randint(0, max(0, h - 1))
                self._safe_addstr(sy, sx, random.choice([".", "*", "+", "o"]), curses.color_pair(random.choice([1, 3, 4, 6])) | curses.A_BOLD)

            title = f"=== FULL MULTIVERSE & CARTOON VERSE [{rem}s] ==="
            self._safe_addstr(max(1, cy - 4), max(2, cx - len(title) // 2), title, curses.color_pair(6) | curses.A_BOLD)
            for idx, v in enumerate(verses):
                col = [1, 3, 4, 5][idx % 4]
                self._safe_addstr(max(2, cy - 2 + idx * 2), max(2, cx - len(v) // 2), v, curses.color_pair(col) | curses.A_BOLD)

            self.scr.refresh()
            time.sleep(0.06)

        zoom_in_start = time.time()
        while (time.time() - zoom_in_start) < 5.0:
            elapsed = time.time() - zoom_in_start
            rem = max(0, int(5.0 - elapsed))
            self.scr.erase()
            radius = max(1, int((1.0 - elapsed / 5.0) * min(cx, cy)))
            for angle in range(0, 360, 20):
                rad = math.radians(angle)
                zx = int(cx + math.cos(rad) * radius)
                zy = int(cy + math.sin(rad) * (radius / 2))
                self._safe_addstr(zy, zx, "*", curses.color_pair(1) | curses.A_BOLD)
            msg = f"🔭 ZOOMING BACK IN TO ESTREGG... [{rem}s]"
            self._safe_addstr(cy, max(2, cx - len(msg) // 2), msg, curses.color_pair(3) | curses.A_BOLD)
            self.scr.refresh()
            time.sleep(0.05)

    def run_mr_puzzles_takeover(self):
        self.mr_puzzles_takeover = True
        h, w = self.scr.getmaxyx()
        cx, cy = w // 2, h // 2
        pressed_kmp = set()

        while self.mr_puzzles_takeover:
            self.scr.erase()
            tick = int(time.time() * 6)
            border_ch = "#" if tick % 2 == 0 else "="
            for x in range(1, max(2, w - 2)):
                self._safe_addstr(0, x, border_ch, curses.color_pair(tick % 6 + 1) | curses.A_BOLD)
                self._safe_addstr(max(1, h - 2), x, border_ch, curses.color_pair((tick + 2) % 6 + 1) | curses.A_BOLD)

            lines = [
                "╔══════════════════════════════════════════════╗",
                "║   📺 MR. PUZZLES TERMINAL TAKEOVER! 📺      ║",
                "║   'Your terminal belongs to the show now!'   ║",
                "║                                              ║",
                "║   Press  [ K ] + [ M ] + [ P ]  at the same  ║",
                "║   time to defeat Mr. Puzzles & take control! ║",
                "╚══════════════════════════════════════════════╝"
            ]
            for idx, line in enumerate(lines):
                y_pos = max(2, cy - len(lines) // 2 + idx)
                x_pos = max(2, cx - len(line) // 2)
                attr = curses.color_pair(4 if idx % 2 == 0 else 1) | curses.A_BOLD
                self._safe_addstr(y_pos, x_pos, line, attr)

            status_txt = f"Keys detected: {sorted(list(pressed_kmp))}"
            self._safe_addstr(max(1, h - 1), 2, status_txt, curses.color_pair(6) | curses.A_BOLD)
            self.scr.refresh()

            try:
                k = self.scr.getch()
            except curses.error:
                k = -1

            if k != -1 and 32 <= k <= 126:
                ch = chr(k).lower()
                if ch in ('k', 'm', 'p'):
                    pressed_kmp.add(ch)
                else:
                    pressed_kmp.clear()

            if {'k', 'm', 'p'}.issubset(pressed_kmp):
                self.mr_puzzles_takeover = False
                self.scr.erase()
                defeat_msg = "💥 MR. PUZZLES DEFEATED! Terminal control restored! 💥"
                self._safe_addstr(cy, max(2, cx - len(defeat_msg) // 2), defeat_msg, curses.color_pair(3) | curses.A_BOLD)
                self.scr.refresh()
                time.sleep(1.5)
                break

            time.sleep(0.04)

    def run_eamp_command(self):
        colors = ["RED", "BLUE", "GREEN", "YELLOW", "MAGENTA", "CYAN", "ORANGE", "VIOLET"]
        fandoms = ["Mario", "TADC", "GameOverse", "SMG4", "Baldi", "FNF", "Super Bear", "Vocaloid"]
        planet_types = ['ring', 'gas', 'rock']

        num_new = random.randint(1, 3)
        for _ in range(num_new):
            color_name = random.choice(colors)
            fandom_name = random.choice(fandoms)
            angle = random.uniform(0, 2 * math.pi)
            dist = random.uniform(45, 290)
            idx_num = len(self.planets) + 1
            self.planets.append({
                'x': math.cos(angle) * dist,
                'y': math.sin(angle) * dist,
                'name': f"ESTREGG-G{self.galaxy_num}-Planet-{idx_num}",
                'color': color_name,
                'fandom': fandom_name,
                'flagged': False,
                'type': random.choice(planet_types)
            })
        self.eamp_used_this_level = True

    def _get_target_planet(self):
        unflagged = [p for p in self.planets if not p['flagged']]
        if not unflagged:
            return None
        return min(unflagged, key=lambda p: math.hypot(p['x'] - self.world_x, p['y'] - self.world_y))

    def _apply_space_physics(self):
        bh_dist = math.hypot(self.black_hole['x'] - self.world_x, self.black_hole['y'] - self.world_y)
        if bh_dist < 30:
            angle = math.atan2(self.black_hole['y'] - self.world_y, self.black_hole['x'] - self.world_x)
            if bh_dist > 6.0:
                self.world_x += math.cos(angle) * 0.9
                self.world_y += math.sin(angle) * 0.9
            else:
                self.world_x -= math.cos(angle) * 2.5
                self.world_y -= math.sin(angle) * 2.5

        wh_dist = math.hypot(self.white_hole['x'] - self.world_x, self.white_hole['y'] - self.world_y)
        if wh_dist < 35:
            angle = math.atan2(self.world_y - self.white_hole['y'], self.world_x - self.white_hole['x'])
            self.world_x += math.cos(angle) * 1.8
            self.world_y += math.sin(angle) * 1.8

    def _draw_planet(self, p, h, w, glitch_dim_active=False):
        px = int((p['x'] - self.cam_x) * self.zoom + (w // 2) * (1 - self.zoom))
        py = int((p['y'] - self.cam_y) * self.zoom + (h // 2) * (1 - self.zoom))

        if p.get('color') and p.get('fandom'):
            top_label = f"[{p['color']} | {p['fandom']}]"
            self._safe_addstr(py - 4, px - len(top_label) // 2, top_label, curses.color_pair(6) | curses.A_BOLD)
        elif p.get('type') == 'spaghetti':
            top_label = "[Mario's Spaghetti Planet - A planet entirely made of spaghetti]"
            self._safe_addstr(py - 4, px - len(top_label) // 2, top_label, curses.color_pair(6) | curses.A_BOLD)
        elif p.get('clue'):
            top_label = f"[{p['clue']}]"
            self._safe_addstr(py - 4, px - len(top_label) // 2, top_label, curses.color_pair(6) | curses.A_BOLD)

        if p.get('type') == 'spaghetti':
            art = ["  .~~~~~.  ", " / ~~~~~ \\ ", "|  ~~~~~  |", " \\ ~~~~~ / ", "  '~~~~~'  "]
            p_color = 6
        elif p['type'] == 'ring':
            art = ["   .---.   ", "  /     \\  ", "==|  O  |==", "  \\     /  ", "   '---'   "]
            p_color = random.choice([1, 2, 3, 4, 6]) if glitch_dim_active else 7
        elif p['type'] == 'gas':
            art = ["  .----.  ", " / ~~~  \\ ", "|  ===   |", " \\ ~~~  / ", "  '----'  "]
            p_color = random.choice([1, 2, 3, 4, 6]) if glitch_dim_active else 7
        else:
            art = ["  .---.  ", " / o   \\ ", "|   O   |", " \\   o / ", "  '---'  "]
            p_color = random.choice([1, 2, 3, 4, 6]) if glitch_dim_active else 7

        for idx, line in enumerate(art):
            ly = py + idx - 2
            lx = px - len(line) // 2
            self._safe_addstr(ly, lx, line, curses.color_pair(p_color) | curses.A_BOLD)

        if p['flagged']:
            self._safe_addstr(py - 3, px + 2, "[P]", curses.color_pair(3) | curses.A_BOLD)

    def focus_nearest_star_info(self):
        if not self.stars:
            return
        nearest = min(self.stars, key=lambda s: math.hypot(s['x'] - self.world_x, s['y'] - self.world_y))
        self.focused_star_details = nearest
        self.star_info_open = not self.star_info_open

    def draw_title_screen(self):
        self.scr.erase()
        h, w = self.scr.getmaxyx()
        cx = w // 2

        self._draw_background_stars(h, w)

        title_art = [
            "  EEEEE   SSSS   TTTTT  RRRR    EEEEE   GGGG   GGGG  ",
            "  E      S         T    R   R   E      G      G      ",
            "  EEE     SSS      T    RRRR    EEE    G  GG  G  GG  ",
            "  E          S     T    R  R    E      G   G  G   G  ",
            "  EEEEE  SSSS      T    R   R   EEEEE   GGGG   GGGG  "
        ]

        shine_attr = curses.color_pair(6) | curses.A_BOLD | (curses.A_BLINK if int(time.time() * 4) % 2 == 0 else 0)

        top_y = max(1, (h - 25) // 2)
        for idx, line in enumerate(title_art):
            self._safe_addstr(top_y + idx, cx - len(line) // 2, line, shine_attr)

        by = top_y + len(title_art) + 1
        subtext = "MADE BY YB-Jeorgie"
        self._safe_addstr(by, cx - len(subtext) // 2, subtext, curses.color_pair(5) | curses.A_BOLD)

        box_w = 42
        bx = cx - box_w // 2

        # START Box
        by += 2
        self._safe_addstr(by,     bx, "╔" + "═"*(box_w-2) + "╗", curses.color_pair(1))
        self._safe_addstr(by + 1, bx, "║" + " "*((box_w-2-5)//2) + "START" + " "*((box_w-2-5)//2 + (box_w-2-5)%2) + "║", curses.color_pair(1) | curses.A_BOLD)
        self._safe_addstr(by + 2, bx, "║" + " "*((box_w-2-7)//2) + "PRESS S" + " "*((box_w-2-7)//2 + (box_w-2-7)%2) + "║", curses.color_pair(1))
        self._safe_addstr(by + 3, bx, "╚" + "═"*(box_w-2) + "╝", curses.color_pair(1))

        # PROGRESS Box
        by += 5
        p_bar = self.get_progress_bar_str(20)
        p_lbl = f"LEVEL #{self.galaxy_num} / {TOTAL_LEVELS}"

        self._safe_addstr(by,     bx, "╔" + "═"*(box_w-2) + "╗", curses.color_pair(4))
        self._safe_addstr(by + 1, bx, "║" + " "*((box_w-2-8)//2) + "PROGRESS" + " "*((box_w-2-8)//2 + (box_w-2-8)%2) + "║", curses.color_pair(4) | curses.A_BOLD)
        self._safe_addstr(by + 2, bx, "║" + " "*((box_w-2-len(p_lbl))//2) + p_lbl + " "*((box_w-2-len(p_lbl))//2 + (box_w-2-len(p_lbl))%2) + "║", curses.color_pair(3) | curses.A_BOLD)
        self._safe_addstr(by + 3, bx, "║" + " "*((box_w-2-len(p_bar))//2) + p_bar + " "*((box_w-2-len(p_bar))//2 + (box_w-2-len(p_bar))%2) + "║", curses.color_pair(3))
        self._safe_addstr(by + 4, bx, "║" + " "*((box_w-2-11)//2) + "PRESS V / P" + " "*((box_w-2-11)//2 + (box_w-2-11)%2) + "║", curses.color_pair(4))
        self._safe_addstr(by + 5, bx, "╚" + "═"*(box_w-2) + "╝", curses.color_pair(4))

        # NEW GAME Box
        by += 7
        self._safe_addstr(by,     bx, "╔" + "═"*(box_w-2) + "╗", curses.color_pair(2))
        self._safe_addstr(by + 1, bx, "║" + " "*((box_w-2-8)//2) + "NEW GAME" + " "*((box_w-2-8)//2 + (box_w-2-8)%2) + "║", curses.color_pair(2) | curses.A_BOLD)
        self._safe_addstr(by + 2, bx, "║" + " "*((box_w-2-7)//2) + "PRESS N" + " "*((box_w-2-7)//2 + (box_w-2-7)%2) + "║", curses.color_pair(2))
        self._safe_addstr(by + 3, bx, "╚" + "═"*(box_w-2) + "╝", curses.color_pair(2))

        self.scr.refresh()

    def draw_progress_screen(self):
        self.scr.erase()
        h, w = self.scr.getmaxyx()
        cx = w // 2

        self._draw_background_stars(h, w)

        self._safe_addstr(2, cx - 12, "=== SAVED PROGRESS ===", curses.color_pair(6) | curses.A_BOLD)
        self._safe_addstr(5, cx - 18, f"Current Level: #{self.galaxy_num} / {TOTAL_LEVELS}", curses.color_pair(5))
        self._safe_addstr(6, cx - 18, f"Coordinates: ({self.world_x:.1f}, {self.world_y:.1f})", curses.color_pair(5))
        self._safe_addstr(8, cx - 18, f"Progress Bar: {self.get_progress_bar_str(20)}", curses.color_pair(3) | curses.A_BOLD)
        self._safe_addstr(12, cx - 18, "Press 'Q' or 'Esc' to Return to Title", curses.A_REVERSE)
        self.scr.refresh()

    def draw(self):
        if self.current_screen == 'TITLE':
            self.draw_title_screen()
            return
        elif self.current_screen == 'PROGRESS':
            self.draw_progress_screen()
            return

        self.scr.erase()
        h, w = self.scr.getmaxyx()

        if h < 10 or w < 30:
            self._safe_addstr(0, 0, "Terminal too small!")
            self.scr.refresh()
            return

        now = time.time()
        glitch_dim_active = now < self.glitch_dimension_end_time

        if glitch_dim_active:
            rem_gd = max(0, int(self.glitch_dimension_end_time - now))
            digital_chars = ["#", "%", "&", "@", "*", "+", "~", "0", "1"]
            for _ in range(max(50, (h * w) // 16)):
                dx = random.randint(0, max(1, w - 2))
                dy = random.randint(0, max(0, h - 1))
                dcol = random.choice([1, 2, 3, 4, 5, 6])
                self._safe_addstr(dy, dx, random.choice(digital_chars), curses.color_pair(dcol) | curses.A_BOLD)
            gd_banner = f"🎪 TADC GLITCH DIMENSION [{rem_gd}s] 🎪"
            self._safe_addstr(0, max(2, (w - len(gd_banner)) // 2), gd_banner, curses.color_pair(4) | curses.A_REVERSE | curses.A_BOLD)

        self._init_stars(h, w)

        margin_x = w // 4
        margin_y = h // 4
        screen_x = self.world_x - self.cam_x
        screen_y = self.world_y - self.cam_y

        if screen_x < margin_x: self.cam_x -= (margin_x - screen_x)
        elif screen_x > w - margin_x: self.cam_x += (screen_x - (w - margin_x))

        if screen_y < margin_y: self.cam_y -= (margin_y - screen_y)
        elif screen_y > h - margin_y: self.cam_y += (screen_y - (h - margin_y))

        if self.show_stars:
            for star in self.stars:
                sx = int((star['x'] - self.cam_x) * self.zoom + (w // 2) * (1 - self.zoom))
                sy = int((star['y'] - self.cam_y) * self.zoom + (h // 2) * (1 - self.zoom))
                if 0 <= sy < h - 1 and 0 <= sx < w - 1:
                    scol = random.choice([1, 2, 3, 4, 6]) if glitch_dim_active else 6
                    self._safe_addstr(sy, sx, star['char'], curses.color_pair(scol) | curses.A_DIM)

        for wh in self.wormholes:
            wx = int((wh['x'] - self.cam_x) * self.zoom + (w // 2) * (1 - self.zoom))
            wy = int((wh['y'] - self.cam_y) * self.zoom + (h // 2) * (1 - self.zoom))
            self._safe_addstr(wy, wx - 8, "( O WORMHOLE O )", curses.color_pair(1) | curses.A_BOLD)

        bhx = int((self.black_hole['x'] - self.cam_x) * self.zoom + (w // 2) * (1 - self.zoom))
        bhy = int((self.black_hole['y'] - self.cam_y) * self.zoom + (h // 2) * (1 - self.zoom))
        self._safe_addstr(bhy, bhx - 8, "(( BLACK HOLE ))", curses.A_REVERSE | curses.A_BOLD)

        whx = int((self.white_hole['x'] - self.cam_x) * self.zoom + (w // 2) * (1 - self.zoom))
        why = int((self.white_hole['y'] - self.cam_y) * self.zoom + (h // 2) * (1 - self.zoom))
        self._safe_addstr(why, whx - 8, "(( WHITE HOLE ))", curses.color_pair(4) | curses.A_BOLD)

        for p in self.planets:
            self._draw_planet(p, h, w, glitch_dim_active=glitch_dim_active)

        if self.gameoverse_portal and now < self.gameoverse_portal_end_time:
            gpx = int((self.gameoverse_portal['x'] - self.cam_x) * self.zoom + (w // 2) * (1 - self.zoom))
            gpy = int((self.gameoverse_portal['y'] - self.cam_y) * self.zoom + (h // 2) * (1 - self.zoom))
            self._safe_addstr(gpy - 1, gpx - 10, "╔══ GAMEOVERSE PORTAL ══╗", curses.color_pair(4) | curses.A_BOLD)
            self._safe_addstr(gpy,     gpx - 10, "║  ( ( ( MYSTERY ) ) )  ║", curses.color_pair(1) | curses.A_BOLD)
            self._safe_addstr(gpy + 1, gpx - 10, "╚═══════════════════════╝", curses.color_pair(4) | curses.A_BOLD)
            self._safe_addstr(gpy + 2, max(2, gpx - len(self.gameoverse_portal['text']) // 2), self.gameoverse_portal['text'], curses.color_pair(6) | curses.A_BOLD)

        if self.villain_transmission_msg and now < self.villain_transmission_end_time:
            vx = max(2, (w - len(self.villain_transmission_msg)) // 2)
            self._safe_addstr(0, vx, self.villain_transmission_msg, curses.color_pair(2) | curses.A_REVERSE | curses.A_BOLD)

        total_planets_cnt = len(self.planets)
        flagged_cnt = sum(1 for p in self.planets if p['flagged'])
        self._safe_addstr(1, 2, f"--- ESTREGG LEVEL #{self.galaxy_num} / {TOTAL_LEVELS} | PLANETS: {total_planets_cnt} ---", curses.color_pair(5))
        zoom_txt = f"{int(self.zoom * 100)}%"
        self._safe_addstr(2, 2, f"[AUTO: {'ON' if self.autopilot else 'OFF'}] [ZOOM: {zoom_txt}] [FLAGS: {flagged_cnt}/{total_planets_cnt}]", curses.color_pair(1) if self.autopilot else curses.color_pair(5))
        self._safe_addstr(3, 2, f"[TELEMETRY] POS: ({self.world_x:.1f}, {self.world_y:.1f}) | DIR: {self.direction} | LAST IN: {self.last_pressed_key}", curses.color_pair(6))

        sy = int((self.world_y - self.cam_y) * self.zoom + (h // 2) * (1 - self.zoom))
        sx = int((self.world_x - self.cam_x) * self.zoom + (w // 2) * (1 - self.zoom))
        flame = random.choice(["W", "V", "M", "Y", "v", "^"]) if not self.is_landed else ""

        if self.direction == 'UP':
            self._safe_addstr(sy-1, sx-1, " /\\ ", curses.color_pair(5) | curses.A_BOLD)
            self._safe_addstr(sy,   sx-1, "|==|", curses.color_pair(5) | curses.A_BOLD)
            self._safe_addstr(sy+1, sx-1, "/\"\"\\", curses.color_pair(5) | curses.A_BOLD)
            if flame: self._safe_addstr(sy+2, sx-1, f" {flame}{flame} ", curses.color_pair(2) | curses.A_BOLD)
        elif self.direction == 'DOWN':
            self._safe_addstr(sy-1, sx-1, "\\\"\"/", curses.color_pair(5) | curses.A_BOLD)
            self._safe_addstr(sy,   sx-1, "|==|", curses.color_pair(5) | curses.A_BOLD)
            self._safe_addstr(sy+1, sx-1, " \\/ ", curses.color_pair(5) | curses.A_BOLD)
            if flame: self._safe_addstr(sy-2, sx-1, f" {flame}{flame} ", curses.color_pair(2) | curses.A_BOLD)
        elif self.direction == 'LEFT':
            self._safe_addstr(sy-1, sx-1, " /\\ ", curses.color_pair(5) | curses.A_BOLD)
            self._safe_addstr(sy,   sx-2, "<|==|", curses.color_pair(5) | curses.A_BOLD)
            self._safe_addstr(sy+1, sx-1, " \\/ ", curses.color_pair(5) | curses.A_BOLD)
            if flame: self._safe_addstr(sy, sx+3, f"{flame}", curses.color_pair(2) | curses.A_BOLD)
        elif self.direction == 'RIGHT':
            self._safe_addstr(sy-1, sx-1, " /\\ ", curses.color_pair(5) | curses.A_BOLD)
            self._safe_addstr(sy,   sx-1, "|==|>", curses.color_pair(5) | curses.A_BOLD)
            self._safe_addstr(sy+1, sx-1, " \\/ ", curses.color_pair(5) | curses.A_BOLD)
            if flame: self._safe_addstr(sy, sx-2, f"{flame}", curses.color_pair(2) | curses.A_BOLD)

        if self.cooldown_landing > 0:
            self.cooldown_landing -= 1

        if not self.is_landed and self.cooldown_landing == 0:
            for p in self.planets:
                if abs(p['x'] - self.world_x) <= 3 and abs(p['y'] - self.world_y) <= 2:
                    p['flagged'] = True
                    self.autopilot = False
                    self.zoom = 1.0
                    self.is_landed = True
                    self.current_landed_planet = p

        if self.is_landed and self.current_landed_planet:
            self.world_x = self.current_landed_planet['x']
            self.world_y = self.current_landed_planet['y']

        by = max(0, h - 5)
        d_color = lambda k: curses.color_pair(5) | curses.A_BOLD if self.dpad_state[k] else curses.A_DIM
        self._safe_addstr(by,   3, " [^] ", d_color('UP'))
        self._safe_addstr(by+1, 1, "[<]", d_color('LEFT'))
        self._safe_addstr(by+1, 7, "[>]", d_color('RIGHT'))
        self._safe_addstr(by+2, 3, " [v] ", d_color('DOWN'))

        rx = max(15, w - 16)
        x_attr = (curses.color_pair(4) | curses.A_BOLD) if self.action_state['X'] else curses.A_DIM
        b_attr = (curses.color_pair(2) | curses.A_BOLD) if self.action_state['B'] else curses.A_DIM
        self._safe_addstr(by, rx+3, "(Y)", curses.color_pair(3) | (curses.A_BOLD if self.action_state['Y'] else curses.A_DIM))
        self._safe_addstr(by+1, rx, "(X)", x_attr)
        self._safe_addstr(by+1, rx+6, "(B)", b_attr)
        self._safe_addstr(by+2, rx+3, "(A)", curses.color_pair(1) | (curses.A_BOLD if self.action_state['A'] else curses.A_DIM))

        if self.info_open:
            mw, mh = min(58, w - 2), min(16, h - 2)
            mx, my = (w - mw) // 2, (h - mh) // 2
            for y in range(mh): self._safe_addstr(my + y, mx, " " * mw, curses.A_REVERSE)
            self._safe_addstr(my + 1, mx + 2, f"=== ESTREGG PLANETS (LEVEL #{self.galaxy_num}) ===", curses.A_REVERSE | curses.A_BOLD)
            flagged_cnt = sum(1 for p in self.planets if p['flagged'])
            total_p = len(self.planets)
            self._safe_addstr(my + 3, mx + 2, f"Progress: {flagged_cnt} / {total_p} Planets Flagged", curses.A_REVERSE | curses.A_BOLD)
            for idx, p in enumerate(self.planets):
                if idx < mh - 6:
                    status = "[FLAGGED]" if p['flagged'] else "[UNFLAGGED]"
                    extra = f" ({p['color']}/{p['fandom']})" if p.get('color') and p.get('fandom') else ""
                    clue = f" [{p['clue']}]" if p.get('clue') else ""
                    self._safe_addstr(my + 4 + idx, mx + 2, f"{p['name']}{extra}{clue} : {status}", curses.A_REVERSE)
            if flagged_cnt == total_p and total_p > 0:
                self._safe_addstr(my + mh - 2, mx + 2, "ALL FLAGS COLLECTED! PRESS 'A' FOR VICTORY!", curses.A_REVERSE | curses.color_pair(1) | curses.A_BOLD)

        if self.settings_open:
            mw, mh = min(50, w - 2), min(8, h - 2)
            mx, my = (w - mw) // 2, (h - mh) // 2
            for y in range(mh): self._safe_addstr(my + y, mx, " " * mw, curses.A_REVERSE)
            self._safe_addstr(my + 1, mx + 2, "=== ESTREGG SETTINGS (PRESS '3' TO CLOSE) ===", curses.A_REVERSE | curses.A_BOLD)
            self._safe_addstr(my + 3, mx + 2, f"[1] Toggle Starfield Rendering : {'ON' if self.show_stars else 'OFF'}", curses.A_REVERSE)
            self._safe_addstr(my + 4, mx + 2, f"[2] Thrust Speed Multiplier   : {self.speed_multiplier:.1f}x", curses.A_REVERSE)

        if self.star_info_open and self.focused_star_details:
            mw, mh = min(48, w - 2), min(7, h - 2)
            mx, my = (w - mw) // 2, (h - mh) // 2
            s = self.focused_star_details
            for y in range(mh): self._safe_addstr(my + y, mx, " " * mw, curses.A_REVERSE)
            self._safe_addstr(my + 1, mx + 2, "=== ESTREGG STAR DETAILS (R) ===", curses.A_REVERSE | curses.A_BOLD)
            self._safe_addstr(my + 3, mx + 2, f"Spectral Class: {s['class']}", curses.A_REVERSE)
            self._safe_addstr(my + 4, mx + 2, f"Solar Radius  : {s['radius']} R_sun", curses.A_REVERSE)
            self._safe_addstr(my + 5, mx + 2, f"Solar Mass    : {s['mass']} M_sun", curses.A_REVERSE)

        if self.manual_open:
            mw, mh = min(56, w - 2), min(13, h - 2)
            mx, my = (w - mw) // 2, (h - mh) // 2
            for y in range(mh): self._safe_addstr(my + y, mx, " " * mw, curses.A_REVERSE)
            self._safe_addstr(my + 1, mx + 2, "=== ESTREGG MANUAL ===", curses.A_REVERSE | curses.A_BOLD)
            self._safe_addstr(my + 3, mx + 2, "Arrow Keys : Navigate Rocket", curses.A_REVERSE)
            self._safe_addstr(my + 4, mx + 2, "A / I / B / X / Y / R / 3 : Game Controls", curses.A_REVERSE)
            self._safe_addstr(my + 5, mx + 2, "Ctrl + E   : Command Prompt (try 'code')", curses.A_REVERSE)
            self._safe_addstr(my + 6, mx + 2, "Ctrl + H   : 6-Digit Code Terminal", curses.A_REVERSE)
            self._safe_addstr(my + 7, mx + 2, "0, esc, q   : Exit Command Prompt/Manual", curses.A_REVERSE)
            self._safe_addstr(my + 9, mx + 2, "Press 0, esc, or q to close manual", curses.A_REVERSE | curses.A_BOLD)

        if self.cmd_prompt_open:
            mw, mh = min(50, w - 2), 5
            mx, my = (w - mw) // 2, h - 7
            for y in range(mh): self._safe_addstr(my + y, mx, " " * mw, curses.A_REVERSE)
            self._safe_addstr(my + 1, mx + 2, "=== ESTREGG COMMAND PROMPT ===", curses.A_REVERSE | curses.A_BOLD)
            self._safe_addstr(my + 3, mx + 2, f"> {self.cmd_input}_", curses.A_REVERSE)

        self.scr.refresh()

    def update_autopilot(self):
        if self.is_landed or not self.autopilot:
            self.zoom = 1.0
            return
        target = self._get_target_planet()
        if not target:
            self.autopilot = False
            self.zoom = 1.0
            return
        tx, ty = target['x'], target['y']
        dist = math.hypot(tx - self.world_x, ty - self.world_y)
        if dist > 40: self.zoom = max(0.4, self.zoom - 0.02)
        elif dist < 20: self.zoom = min(1.0, self.zoom + 0.04)

        speed = 1.2 * self.speed_multiplier
        if abs(self.world_x - tx) > 0.5:
            if self.world_x < tx: self.world_x += speed; self.direction = 'RIGHT'
            else: self.world_x -= speed; self.direction = 'LEFT'
        if abs(self.world_y - ty) > 0.5:
            if self.world_y < ty: self.world_y += speed; self.direction = 'DOWN'
            else: self.world_y -= speed; self.direction = 'UP'

    def process_movement(self, dir_name, step=1.0):
        step *= self.speed_multiplier
        self.direction = dir_name
        self.dpad_state[dir_name] = True
        if self.is_landed:
            self.launch_charge += 1
            if self.launch_charge >= 2:
                self.is_landed = False
                self.current_landed_planet = None
                self.launch_charge = 0
                self.cooldown_landing = 15
                self.world_y -= 6.0
            return

        if dir_name == 'UP': self.world_y -= step
        elif dir_name == 'DOWN': self.world_y += step
        elif dir_name == 'LEFT': self.world_x -= step
        elif dir_name == 'RIGHT': self.world_x += step

    def handle_input(self):
        for k in self.dpad_state: self.dpad_state[k] = False
        for k in self.action_state: self.action_state[k] = False

        try:
            key = self.scr.getch()
        except curses.error:
            key = -1

        if key != -1:
            self.last_input_source = "Keyboard"
            self.last_pressed_key = f"Keycode {key} ({chr(key) if 32 <= key <= 126 else 'Special'})"

        if self.current_screen == 'TITLE':
            if key in [ord('s'), ord('S')]:
                self.current_screen = 'GAME'
            elif key in [ord('v'), ord('V'), ord('p'), ord('P')]:
                self.current_screen = 'PROGRESS'
            elif key in [ord('n'), ord('N')]:
                self.start_new_game()
            elif key in [27, ord('q'), ord('Q')]:
                return False
            return True

        if self.current_screen == 'PROGRESS':
            if key in [27, ord('q'), ord('Q')]:
                self.current_screen = 'TITLE'
            return True

        if key == 19:  # Ctrl + S
            self.save_progress()
            return True

        if (self.cmd_prompt_open or self.manual_open) and key in [ord('0'), 27, ord('q'), ord('Q')]:
            self.cmd_prompt_open = False
            self.manual_open = False
            self.cmd_input = ""
            return True

        if self.cmd_prompt_open:
            if key in [10, 13]:
                cmd = self.cmd_input.strip()
                if cmd.lower() == "jeorgie":
                    self.cmd_prompt_open = False
                    self.cmd_input = ""
                    self.trigger_jeorgie_animation()
                elif cmd.lower() == "last level":
                    self.cmd_prompt_open = False
                    self.cmd_input = ""
                    self.trigger_last_level_sequence()
                elif cmd.lower() == "help":
                    self.cmd_prompt_open = False
                    self.cmd_input = ""
                    self.manual_open = True
                elif cmd.lower() == "estregg --multiverse":
                    self.cmd_prompt_open = False
                    self.cmd_input = ""
                    self.trigger_multiverse_command()
                elif cmd.upper() == "MPT":
                    self.cmd_prompt_open = False
                    self.cmd_input = ""
                    self.run_mr_puzzles_takeover()
                elif cmd.upper() == "EAMP":
                    self.cmd_prompt_open = False
                    self.cmd_input = ""
                    self.run_eamp_command()
                elif cmd.lower() == "code":
                    self.cmd_prompt_open = False
                    self.cmd_input = ""
                    self.run_code_reveal_command()
                elif cmd.lower() in ("h", "ctrl+h", "unlock"):
                    self.cmd_prompt_open = False
                    self.cmd_input = ""
                    self.run_ctrl_h_sequence()
                else:
                    self.cmd_input = ""
            elif key in [8, 127, curses.KEY_BACKSPACE]:
                self.cmd_input = self.cmd_input[:-1]
            elif 32 <= key <= 126:
                self.cmd_input += chr(key)
            return True

        if key in (8, curses.KEY_BACKSPACE):  # Ctrl + H (ASCII 8 or KEY_BACKSPACE in gameplay)
            self.cmd_prompt_open = False
            self.cmd_input = ""
            self.run_ctrl_h_sequence()
            return True

        if key == 5:  # Ctrl + E
            self.cmd_prompt_open = True
            self.cmd_input = ""
            return True

        if key in [ord('q'), ord('Q')]:
            self.current_screen = 'TITLE'
            return True

        # Track character sequences and simultaneous D + C in GAME screen
        now = time.time()
        if key != -1 and 32 <= key <= 126:
            ch_upper = chr(key).upper()
            self.key_history.append(ch_upper)
            if len(self.key_history) > 12:
                self.key_history = self.key_history[-12:]

            self.recent_keys_timed = [(k_ch, ts) for (k_ch, ts) in self.recent_keys_timed if now - ts <= 0.25]
            self.recent_keys_timed.append((ch_upper, now))
            recent_set = {k_ch for (k_ch, _) in self.recent_keys_timed}
            if {'D', 'C'}.issubset(recent_set):
                self.glitch_dimension_end_time = now + 60.0
                self.recent_keys_timed.clear()

            if self.key_history[-3:] == ['C', 'A', 'V']:
                self.villain_transmission_msg = random.choice(self.villain_messages)
                self.villain_transmission_end_time = now + 8.0
                self.key_history.clear()

            if self.key_history[-4:] == ['S', 'M', 'G', '4']:
                self.spawn_spaghetti_planet()
                self.key_history.clear()

            if ch_upper == 'G':
                self.g_press_count += 1
                if self.g_press_count % 4 == 0:
                    self.spawn_gameoverse_portal()

        if key == curses.KEY_UP: self.process_movement('UP')
        elif key == curses.KEY_DOWN: self.process_movement('DOWN')
        elif key == curses.KEY_LEFT: self.process_movement('LEFT')
        elif key == curses.KEY_RIGHT: self.process_movement('RIGHT')

        if key in [ord('a'), ord('A')]:
            self.action_state['A'] = True
            self.a_press_count += 1
            if self.a_press_count > 12 and not self.a_glitch_used_this_level:
                self.a_glitch_used_this_level = True
                self.trigger_a_glitch_animation()
            elif sum(1 for p in self.planets if p['flagged']) == len(self.planets) and len(self.planets) > 0:
                self.trigger_level_advance()
            else:
                self.autopilot = not self.autopilot
        elif key in [ord('i'), ord('I')]:
            self.info_open = not self.info_open
        elif key in [ord('b'), ord('B')]:
            self.process_movement('RIGHT', step=0.4)
            self.action_state['B'] = True
        elif key in [ord('x'), ord('X')]:
            self.process_movement('LEFT', step=0.4)
            self.action_state['X'] = True
        elif key in [ord('y'), ord('Y')]:
            self.process_movement('UP', step=0.4)
            self.action_state['Y'] = True
        elif key in [ord('r'), ord('R')]:
            self.focus_nearest_star_info()
        elif key == ord('3'):
            self.settings_open = not self.settings_open
        elif self.settings_open:
            if key == ord('1'):
                self.show_stars = not self.show_stars
            elif key == ord('2'):
                self.speed_multiplier = 2.0 if self.speed_multiplier == 1.0 else (3.0 if self.speed_multiplier == 2.0 else 1.0)
        return True

    def run(self):
        while True:
            if self.current_screen == 'GAME':
                self._apply_space_physics()
                self.update_autopilot()
            self.draw()
            if not self.handle_input():
                break
            time.sleep(0.03)

def main_curses(stdscr):
    app = ESTREGG(stdscr)
    app.run()

def main():
    args_str = " ".join(sys.argv).lower()
    version_keywords = ["v-estregg", "version-estregg", "v--estregg", "version--estregg", "-v", "--version"]

    if any(keyword in args_str for keyword in version_keywords):
        print(VERSION)
        sys.exit(0)

    curses.wrapper(main_curses)

if __name__ == "__main__":
    main()
