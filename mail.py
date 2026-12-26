import json
import os
import random

from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.core.window import Window
from kivy.core.text import Label as CoreLabel
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle, RoundedRectangle, Ellipse
from kivy.metrics import sp

Window.clearcolor = (0.05, 0.05, 0.15, 1)

RECORDS_FILE = 'records.json'
MAX_RECORDS = 5
MAX_LIVES = 3


# ====================== РЕКОРДЫ ======================
def _records_path():
    try:
        base = App.get_running_app().user_data_dir
    except Exception:
        base = '.'
    return os.path.join(base, RECORDS_FILE)


def load_records():
    try:
        path = _records_path()
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    return sorted([int(x) for x in data], reverse=True)[:MAX_RECORDS]
    except Exception as e:
        print("load_records error:", e)
    return []


def save_records(records):
    try:
        with open(_records_path(), 'w', encoding='utf-8') as f:
            json.dump(records, f)
    except Exception as e:
        print("save_records error:", e)


def add_record(score):
    if score <= 0:
        return load_records()
    records = load_records()
    records.append(int(score))
    records.sort(reverse=True)
    records = records[:MAX_RECORDS]
    save_records(records)
    return records


# ====================== ИГРОВОЙ ВИДЖЕТ ======================
class GameWidget(FloatLayout):
    def __init__(self, on_game_over=None, **kwargs):
        super().__init__(**kwargs)
        self.on_game_over = on_game_over
        self.score = 0
        self.lives = MAX_LIVES
        self.game_over = False
        self.paused = True

        self.paddle_w = 120
        self.paddle_h = 20
        self.paddle_x = 100
        self.paddle_y = 40
        self.balls = []
        self.spawn_timer = 0.0

        self._score_texture = None
        self._update_score_texture()

        Clock.schedule_interval(self.update, 1 / 60)

    def _update_score_texture(self):
        try:
            lbl = CoreLabel(
                text=f"Счёт: {self.score}",
                font_size=sp(36),
                bold=True
            )
            lbl.refresh()
            self._score_texture = lbl.texture
        except Exception as e:
            print("score texture error:", e)
            self._score_texture = None

    def reset(self):
        self.score = 0
        self.lives = MAX_LIVES
        self.game_over = False
        self.paused = False
        self.balls = []
        self.spawn_timer = 0
        self._update_score_texture()
        self.paddle_x = (self.width - self.paddle_w) / 2
        self.redraw()

    def update(self, dt):
        if self.game_over or self.paused:
            return

        # ---- спавн ----
        self.spawn_timer += dt
        if self.spawn_timer >= 0.6:
            self.spawn_timer = 0
            size = random.randint(30, 50)
            x = random.randint(0, max(1, int(self.width - size)))
            y = self.height
            speed = random.uniform(150, 320)

            if random.random() < 0.25:            # 25% — бомба
                kind = 'bomb'
                color = (0.95, 0.15, 0.15)
            else:
                kind = 'ball'
                color = (random.random(), random.random(), random.random())

            self.balls.append([x, y, size, speed, color, kind])

        # ---- движение и коллизии ----
        to_remove = []
        for i, b in enumerate(self.balls):
            if self.game_over:
                break

            b[1] -= b[3] * dt

            # поймали
            if (b[1] < self.paddle_y + self.paddle_h
                and b[1] + b[2] > self.paddle_y
                and b[0] + b[2] > self.paddle_x
                and b[0] < self.paddle_x + self.paddle_w):
                if b[5] == 'ball':
                    self.score += 1
                else:
                    self.score = max(0, self.score - 2)
                self._update_score_texture()
                to_remove.append(i)

            # промах (упало ниже экрана)
            elif b[1] + b[2] < 0:
                if b[5] == 'ball':
                    self.lives -= 1
                    if self.lives <= 0:
                        self.game_over = True
                # промах бомбы — без штрафа
                to_remove.append(i)

        for i in reversed(to_remove):
            self.balls.pop(i)
        self.redraw()

        if self.game_over and self.on_game_over:
            self.on_game_over(self.score)

    def redraw(self):
        self.canvas.clear()
        with self.canvas:
            # ---- Счёт (сверху слева) ----
            if self._score_texture is not None:
                Color(1, 1, 1, 1)
                Rectangle(
                    texture=self._score_texture,
                    pos=(20, self.height - self._score_texture.height - 20),
                    size=self._score_texture.size
                )

            # ---- Жизни (сверху справа, 3 кружка) ----
            for i in range(MAX_LIVES):
                if i < self.lives:
                    Color(1, 0.25, 0.3, 1)   # активная жизнь
                else:
                    Color(0.3, 0.3, 0.3, 1)  # потеряна
                Ellipse(
                    pos=(self.width - 45 - i * 45, self.height - 55),
                    size=(35, 35)
                )

            # ---- Платформа ----
            Color(0.2, 0.8, 1)
            RoundedRectangle(
                pos=(self.paddle_x, self.paddle_y),
                size=(self.paddle_w, self.paddle_h),
                radius=[10]
            )

            # ---- Шары и бомбы ----
            for b in self.balls:
                if b[5] == 'bomb':
                    Color(*b[4])
                    Ellipse(pos=(b[0], b[1]), size=(b[2], b[2]))
                    Color(1, 1, 1, 0.55)
                    hl = b[2] * 0.35
                    Ellipse(
                        pos=(b[0] + b[2] * 0.25, b[1] + b[2] * 0.5),
                        size=(hl, hl)
                    )
                else:
                    Color(*b[4])
                    Rectangle(pos=(b[0], b[1]), size=(b[2], b[2]))

    def _move_paddle(self, x):
        self.paddle_x = max(0, min(self.width - self.paddle_w,
                                   x - self.paddle_w / 2))

    def on_touch_move(self, touch):
        if not self.game_over and not self.paused:
            self._move_paddle(touch.x)

    def on_touch_down(self, touch):
        if not self.game_over and not self.paused:
            self._move_paddle(touch.x)
            return True
        return False


# ====================== ЭКРАН МЕНЮ ======================
class MenuScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        layout = BoxLayout(
            orientation='vertical',
            spacing=20,
            padding=40,
            size_hint=(0.85, 0.85),
            pos_hint={'center_x': 0.5, 'center_y': 0.5}
        )

        layout.add_widget(Label(
            text='Лови шарики',
            font_size='42sp',
            bold=True,
            size_hint=(1, 0.18)
        ))

        self.btn_start = Button(
            text='Начать игру',
            font_size='24sp',
            size_hint=(1, 0.18)
        )
        self.btn_continue = Button(
            text='Продолжить',
            font_size='24sp',
            size_hint=(1, 0.18)
        )
        layout.add_widget(self.btn_start)
        layout.add_widget(self.btn_continue)

        self.records_label = Label(
            text='Рекорды:\nпока нет',
            font_size='20sp',
            halign='center',
            valign='middle',
            size_hint=(1, 0.40)
        )
        self.records_label.bind(
            size=lambda lbl, *_: setattr(lbl, 'text_size', lbl.size)
        )
        layout.add_widget(self.records_label)

        self.add_widget(layout)

    def on_enter(self):
        self.refresh_records()

    def refresh_records(self):
        records = load_records()
        if not records:
            self.records_label.text = 'Рекорды:\nпока нет'
        else:
            lines = ['Рекорды:']
            for i, r in enumerate(records, start=1):
                lines.append(f'{i}. {r}')
            self.records_label.text = '\n'.join(lines)

    def update_continue(self, has_game):
        self.btn_continue.disabled = not has_game
        self.btn_continue.opacity = 1 if has_game else 0.4


# ====================== ЭКРАН ИГРЫ ======================
class GameScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.game = GameWidget()
        self.add_widget(self.game)

        self.btn_pause = Button(
            text='Пауза',
            font_size='18sp',
            size_hint=(None, None),
            size=(120, 60),
            pos_hint={'right': 0.98, 'top': 0.98}
        )
        self.add_widget(self.btn_pause)


# ====================== ПРИЛОЖЕНИЕ ======================
class CatchGame(App):
    def build(self):
        self.title = "Лови шарики"

        self.sm = ScreenManager()

        self.menu_screen = MenuScreen(name='menu')
        self.game_screen = GameScreen(name='game')
        self.game_screen.game.on_game_over = self.handle_game_over

        self.menu_screen.btn_start.bind(on_press=self.start_game)
        self.menu_screen.btn_continue.bind(on_press=self.continue_game)
        self.game_screen.btn_pause.bind(on_press=self.pause_game)

        self.sm.add_widget(self.menu_screen)
        self.sm.add_widget(self.game_screen)

        self.has_game = False
        self.menu_screen.update_continue(False)

        return self.sm

    def start_game(self, btn):
        self.game_screen.game.reset()
        self.has_game = True
        self.sm.current = 'game'

    def continue_game(self, btn):
        if self.has_game:
            self.game_screen.game.paused = False
            self.sm.current = 'game'

    def pause_game(self, btn):
        if not self.game_screen.game.game_over:
            self.game_screen.game.paused = True
            self.sm.current = 'menu'
            self.menu_screen.update_continue(True)

    def handle_game_over(self, score):
        add_record(score)
        self.has_game = False
        self.sm.current = 'menu'
        self.menu_screen.update_continue(False)
        self.menu_screen.refresh_records()


if __name__ == '__main__':
    CatchGame().run()
