"""3D exercise simulator page."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QHBoxLayout, QVBoxLayout, QListWidget, QListWidgetItem, QLineEdit, QSlider, QCheckBox, QWidget,
                               QLabel, QComboBox)

from data.exercises import EXERCISES, BY_ID
from data.gym import GYM_EXERCISES, GYM_BY_ID, substitutes
from engines.animations import ANIMS
from ..icons import icon
from ..kit import Card, label, button, clear_layout, WrapChips
from ..theme import C
from ..viewer_widget import ViewerWidget, VIEWS
from .base import Page

FILTERS = ["all", "home", "gym", "upper", "lower", "core", "flex"]
UPPER = {"chest", "back", "shoulders", "biceps", "triceps"}
LOWER = {"quads", "hamstrings", "glutes", "calves"}


def _tags(e):
    if "group" not in e:
        return ["home", *e["tags"]]
    g = e["group"]
    return ["gym", "upper" if g in UPPER else "lower" if g in LOWER else "core"]


class SimulatorPage(Page):
    title_key = "nav_3d"
    subtitle_key = "sim_sub"

    def build(self):
        self.current = None
        row = QHBoxLayout()
        row.setSpacing(16)
        self.body.addLayout(row, 1)

        # ---- left: exercise list
        left = Card()
        left.setFixedWidth(270)
        self.search = QLineEdit()
        self.search.setPlaceholderText(self.t("search"))
        self.search.textChanged.connect(self._fill_list)
        left.add(self.search)
        self.filter = QComboBox()
        for k in FILTERS:
            self.filter.addItem(self.t(f"filter_{k}"), k)
        self.filter.currentIndexChanged.connect(lambda _=0: self._fill_list())
        left.add(self.filter)
        self.list = QListWidget()
        self.list.setMinimumHeight(420)
        self.list.currentItemChanged.connect(self._picked)
        left.add(self.list)
        row.addWidget(left)

        # ---- centre: viewer + controls
        mid = QVBoxLayout()
        mid.setSpacing(12)
        self.viewer = ViewerWidget()
        self.viewer.setMinimumHeight(470)
        self.viewer.playingChanged.connect(self._sync_play_icon)
        self.viewer.positionChanged.connect(self._sync_slider)
        self.viewer.phaseChanged.connect(self._phase)
        vcard = Card()
        vcard.lay.setContentsMargins(6, 6, 6, 6)
        vcard.add(self.viewer)
        mid.addWidget(vcard, 1)

        ctrl = Card()
        r1 = QHBoxLayout()
        self.btn_start = button(self.t("sim_start_pos"), icon=icon("eye"))
        self.btn_start.clicked.connect(self.viewer.start_position)
        self.btn_play = button(self.t("sim_pause"), "primary", icon("pause", "#FFFFFF"))
        self.btn_play.clicked.connect(self.viewer.toggle)
        self.btn_replay = button(self.t("sim_replay"), icon=icon("replay"))
        self.btn_replay.clicked.connect(self.viewer.replay)
        for b in (self.btn_start, self.btn_play, self.btn_replay):
            r1.addWidget(b)
        r1.addStretch(1)
        r1.addWidget(label(self.t("sim_speed"), "muted"))
        self.speed = QSlider(Qt.Horizontal)
        self.speed.setRange(25, 200)
        self.speed.setValue(100)
        self.speed.setFixedWidth(150)
        self.speed_lbl = label("1.0×", "muted")
        self.speed.valueChanged.connect(self._speed)
        r1.addWidget(self.speed)
        r1.addWidget(self.speed_lbl)
        ctrl.add_layout(r1)
        self.scrub = QSlider(Qt.Horizontal)
        self.scrub.setRange(0, 1000)
        self.scrub.sliderMoved.connect(self._scrub)
        ctrl.add(self.scrub)
        r2 = QHBoxLayout()
        r2.addWidget(label(self.t("sim_camera"), "muted"))
        for key in VIEWS:
            b = button(self.t(f"view_{key}"), "ghost")
            b.clicked.connect(lambda _=False, k=key: self.viewer.set_view(k))
            r2.addWidget(b)
        r2.addStretch(1)
        self.chk_m = QCheckBox(self.t("sim_muscles"))
        self.chk_g = QCheckBox(self.t("sim_guides"))
        self.chk_f = QCheckBox(self.t("sim_floor"))
        for c, attr in ((self.chk_m, "show_muscles"), (self.chk_g, "show_guides"), (self.chk_f, "show_floor")):
            c.setChecked(True)
            c.toggled.connect(lambda v, a=attr: setattr(self.viewer, a, v))
            r2.addWidget(c)
        ctrl.add_layout(r2)
        ctrl.add(label(self.t("sim_hint"), "faint", wrap=True))
        mid.addWidget(ctrl)
        row.addLayout(mid, 1)

        # ---- right: info
        right = QVBoxLayout()
        right.setSpacing(12)
        self.info_card = Card(hot=True)
        self.lbl_name = label("", "h2", wrap=True)
        self.lbl_meta = label("", "muted", wrap=True)
        self.lbl_phase = label("", "h3")
        self.lbl_phase.setStyleSheet(f"color:{C['purple']};")
        self.chips_box = QWidget()
        self.chips_lay = QHBoxLayout(self.chips_box)
        self.chips_lay.setContentsMargins(0, 0, 0, 0)
        for w in (self.lbl_name, self.lbl_meta, self.lbl_phase, self.chips_box):
            self.info_card.add(w)
        right.addWidget(self.info_card)
        self.detail = Card()
        self.lbl_steps = label("", wrap=True)
        self.lbl_mist = label("", wrap=True)
        self.lbl_var = label("", wrap=True)
        self.detail.add(label(self.t("steps"), "h3"))
        self.detail.add(self.lbl_steps)
        self.hd_mist = label(self.t("mistakes"), "h3")
        self.detail.add(self.hd_mist)
        self.detail.add(self.lbl_mist)
        self.hd_var = label(self.t("variations"), "h3")
        self.detail.add(self.hd_var)
        self.detail.add(self.lbl_var)
        right.addWidget(self.detail)
        note = Card()
        note.add(label(self.t("sim_disclaimer"), "faint", wrap=True))
        right.addWidget(note)
        right.addStretch(1)
        rw = QWidget()
        rw.setFixedWidth(330)
        rw.setLayout(right)
        row.addWidget(rw)

        self._fill_list()
        if self.list.count():
            self.list.setCurrentRow(0)

    # ---------- list ----------
    def _fill_list(self, *_):
        q = self.search.text().strip().lower()
        flt = self.filter.currentData() or "all"
        keep = self.current
        self.list.blockSignals(True)
        self.list.clear()
        for e in sorted(EXERCISES, key=lambda x: (x["min_level"], x["id"])) + GYM_EXERCISES:
            name = self.ctx.name(e)
            if q and q not in name.lower() and q not in e["name_en"].lower():
                continue
            if flt != "all" and flt not in _tags(e):
                continue
            extra = self.t("filter_gym") if "group" in e else f"{self.t('lv_short')}{self.ctx.n(e['min_level'] + 1)}"
            it = QListWidgetItem(f"{name}   ·   {extra}")
            it.setData(Qt.UserRole, e["id"])
            self.list.addItem(it)
            if e["id"] == keep:
                self.list.setCurrentItem(it)
        self.list.blockSignals(False)

    def _picked(self, item, _prev=None):
        if item is not None:
            self.show_exercise(item.data(Qt.UserRole))

    def open_exercise(self, ex_id):
        self.filter.setCurrentIndex(0)
        self.search.clear()
        self._fill_list()
        for i in range(self.list.count()):
            if self.list.item(i).data(Qt.UserRole) == ex_id:
                self.list.setCurrentRow(i)
                break
        self.show_exercise(ex_id)

    # ---------- details ----------
    def show_exercise(self, ex_id):
        e = BY_ID.get(ex_id) or GYM_BY_ID.get(ex_id)
        if e is None or ex_id not in ANIMS:
            return
        gym = "group" in e
        self.current = ex_id
        labels = {k: self.t(k) for k in ("g_straight_line", "g_knee_toe", "g_neck_neutral")}
        self.viewer.figure = self.ctx.db.get_setting("sex", "male")
        self.viewer.set_exercise(ex_id, labels)
        self.scrub.setValue(0)
        lang = self.ctx.i18n.lang
        self.lbl_name.setText(self.ctx.name(e))
        if gym:
            self.lbl_meta.setText(f"{self.t('mg_' + e['group'])}   ·   {self.t('eq_' + e['equipment'])}")
        else:
            self.lbl_meta.setText(f"{self.t('level')}: {self.t('lv_' + str(e['min_level']))}+   ·   "
                                  f"{self.t('kind_' + e['kind'])}")
        clear_layout(self.chips_lay)
        for i, m in enumerate(ANIMS[ex_id].muscles):
            lb = label(self.t("m_" + m), "chipHot" if i < 2 else "chipBlue")
            self.chips_lay.addWidget(lb)
        self.chips_lay.addStretch(1)
        self.hd_mist.setVisible(not gym)
        self.lbl_mist.setVisible(not gym)
        self.hd_var.setText(self.t("gym_substitutes") if gym else self.t("variations"))
        if gym:
            self.lbl_steps.setText(self.ctx.i18n.pick(e, "how"))
            self.lbl_var.setText("\n".join("• " + self.ctx.name(GYM_BY_ID[s]) for s in substitutes(ex_id)[:5]))
        else:
            self.lbl_steps.setText("\n".join(f"{self.ctx.n(i + 1)}. {s}" for i, s in enumerate(e["steps_" + lang])))
            self.lbl_mist.setText("\n".join("• " + s for s in e["mistakes_" + lang]))
            self.lbl_var.setText(f"▼ {self.t('easier')}: {e['easier_' + lang]}\n▲ {self.t('harder')}: {e['harder_' + lang]}")
        self.lbl_phase.setText("")

    def _phase(self, key):
        self.lbl_phase.setText(f"{self.t('sim_now')}: {self.t(key)}" if key else "")

    # ---------- controls ----------
    def _sync_play_icon(self, playing):
        self.btn_play.setText(self.t("sim_pause") if playing else self.t("sim_play"))
        self.btn_play.setIcon(icon("pause" if playing else "play", "#FFFFFF"))

    def _sync_slider(self, p):
        self.scrub.blockSignals(True)
        self.scrub.setValue(int(p * 1000))
        self.scrub.blockSignals(False)

    def _scrub(self, v):
        self.viewer.set_playing(False)
        self.viewer.set_phase(v / 1000.0)

    def _speed(self, v):
        self.viewer.set_speed(v / 100.0)
        self.speed_lbl.setText(f"{self.ctx.n(v / 100.0, 2)}×")

    def hideEvent(self, e):
        super().hideEvent(e)
        self.viewer.set_playing(False)

    def showEvent(self, e):
        super().showEvent(e)
        if self.current:
            self.viewer.set_playing(True)
