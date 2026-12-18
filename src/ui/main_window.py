"""rea-video Studio main window — native Qt widgets only, no web engine."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QThread, QTimer, Qt, Signal
from PySide6.QtGui import QAction, QDesktopServices, QIcon, QPixmap
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMainWindow, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton,
    QDoubleSpinBox, QGroupBox, QScrollArea, QSlider, QSpinBox,
    QSplitter, QStackedWidget, QTextBrowser,
    QToolButton, QVBoxLayout, QWidget,
)

from core import deps, settings as settings_mod
from core.library import failed_jobs, scan_library, unique_output_dir
from core.models import Breakdown, JobOptions
from core.pdf import export_pdf
from core.performance import (GPU_UNAVAILABLE_REASON, PerfProfile,
                              builtin_presets, detect_gpus, logical_cores,
                              process_rss_bytes, system_ram)
from core.preflight import failures as preflight_failures, run_preflight
from core.runner import (STAGE_LABELS, STAGES, JobRunner, build_command,
                         log_tail, mark_failed)
from theme.tokens import BUCKET_LABELS, stylesheet, tokens
from ui.timeline import TimelineWidget

ASSETS = Path(__file__).resolve().parent.parent / "assets"
VERSION = "0.4.0"
VIDEO_FILTER = "Video (*.mp4 *.mov *.mkv *.webm);;All files (*)"


class JobThread(QThread):
    log = Signal(str)
    stage = Signal(str, object, object)
    finished_code = Signal(int)

    def __init__(self, runner: JobRunner):
        super().__init__()
        self.runner = runner

    def run(self) -> None:  # noqa: D102
        try:
            code = self.runner.run()
        except Exception as exc:  # noqa: BLE001
            self.log.emit(f"ERROR: {exc}")
            code = 1
        self.finished_code.emit(code)


def card() -> QFrame:
    frame = QFrame()
    frame.setObjectName("card")
    return frame


def fmt_time(s: float) -> str:
    return f"{int(s // 60):02d}:{s % 60:05.2f}"


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = settings_mod.Settings.load()
        self.setWindowTitle("rea-video Studio")
        self.resize(1240, 820)
        icon = ASSETS / "app.ico"
        if icon.exists():
            self.setWindowIcon(QIcon(str(icon)))
        self.setAcceptDrops(True)
        self.runner: JobRunner | None = None
        self.thread: JobThread | None = None
        self.current: Breakdown | None = None
        self.video_path: Path | None = None
        self._build()
        self.apply_theme()
        self.refresh_library()

    # ---------------------------------------------------------- layout --
    def _build(self) -> None:
        root = QWidget()
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.addWidget(self._nav_rail())
        self.pages = QStackedWidget()
        self.pages.addWidget(self._home_page())        # 0
        _scroll = QScrollArea(); _scroll.setWidgetResizable(True)
        _scroll.setWidget(self._new_page())
        self.pages.addWidget(_scroll)                  # 1
        self.pages.addWidget(self._library_page())     # 2
        self.pages.addWidget(self._result_page())      # 3
        self.pages.addWidget(self._settings_page())    # 4
        body.addWidget(self.pages, 1)
        outer.addLayout(body, 1)
        outer.addWidget(self._log_drawer())
        self.setCentralWidget(root)

        wizard = QAction("First-run setup…", self)
        wizard.triggered.connect(lambda: self.show_wizard(force=True))
        self.menuBar().addMenu("File").addAction(wizard)
        help_menu = self.menuBar().addMenu("Help")
        diag = QAction("Diagnostics…", self)
        diag.triggered.connect(self.show_diagnostics)
        help_menu.addAction(diag)
        selfcheck = QAction("Run self-check", self)
        selfcheck.triggered.connect(self.run_self_check)
        help_menu.addAction(selfcheck)
        about = QAction("About rea-video Studio", self)
        about.triggered.connect(self.show_about)
        help_menu.addAction(about)

    def _nav_rail(self) -> QWidget:
        rail = QWidget()
        rail.setFixedWidth(132)
        layout = QVBoxLayout(rail)
        logo = QLabel()
        pix = QPixmap(str(ASSETS / "logo-48.png"))
        if not pix.isNull():
            logo.setPixmap(pix)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(logo)
        brand = QLabel("rea-video\nSTUDIO")
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand.setObjectName("caption")
        layout.addWidget(brand)
        layout.addSpacing(14)
        self.nav_buttons: list[QToolButton] = []
        for i, (label, page) in enumerate(
                [("Home", 0), ("New\nBreakdown", 1), ("Library", 2), ("Settings", 4)]):
            btn = QToolButton()
            btn.setObjectName("nav")
            btn.setText(label)
            btn.setCheckable(True)
            btn.setAccessibleName(label.replace("\n", " "))
            btn.clicked.connect(lambda _=False, p=page: self.show_page(p))
            layout.addWidget(btn)
            self.nav_buttons.append(btn)
        layout.addStretch(1)
        self.nav_buttons[0].setChecked(True)
        return rail

    def show_page(self, page: int) -> None:
        self.pages.setCurrentIndex(page)
        for i, btn in enumerate(self.nav_buttons):
            btn.setChecked([0, 1, 2, 4][i] == page)
        if page in (0, 2):
            self.refresh_library()

    def _log_drawer(self) -> QWidget:
        wrap = QWidget()
        layout = QVBoxLayout(wrap)
        layout.setContentsMargins(12, 4, 12, 8)
        row = QHBoxLayout()
        self.log_toggle = QPushButton("Log ▾")
        self.log_toggle.setAccessibleName("Toggle log drawer")
        self.log_toggle.clicked.connect(self._toggle_log)
        row.addWidget(self.log_toggle)
        row.addStretch(1)
        layout.addLayout(row)
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(4000)
        self.log_view.setFixedHeight(130)
        self.log_view.setAccessibleName("Job log")
        layout.addWidget(self.log_view)
        return wrap

    def _toggle_log(self) -> None:
        visible = not self.log_view.isVisible()
        self.log_view.setVisible(visible)
        self.log_toggle.setText("Log ▾" if visible else "Log ▸")

    def log(self, line: str) -> None:
        self.log_view.appendPlainText(line)

    # ------------------------------------------------------------ home --
    def _home_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        eyebrow = QLabel("FILM-LAB SUITE")
        eyebrow.setObjectName("caption")
        layout.addWidget(eyebrow)
        title = QLabel("Recent breakdowns")
        title.setObjectName("hero")
        layout.addWidget(title)
        sub = QLabel("Drop a video anywhere, or start a new breakdown. "
                      "Every shot classified: filmed, AI, coded, uncertain.")
        sub.setObjectName("muted")
        layout.addWidget(sub)
        self.home_grid = QGridLayout()
        self.home_grid.setSpacing(14)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        holder = QWidget()
        holder.setLayout(self.home_grid)
        scroll.setWidget(holder)
        layout.addWidget(scroll, 1)
        return page

    def _breakdown_card(self, bd: Breakdown) -> QWidget:
        t = tokens(self.settings.theme)
        frame = card()
        layout = QVBoxLayout(frame)
        thumb = QLabel()
        thumb.setFixedHeight(120)
        thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        source = bd.storyboard or (bd.shots[0].thumbnail if bd.shots else None)
        if source:
            pix = QPixmap(str(source))
            if not pix.isNull():
                thumb.setPixmap(pix.scaledToHeight(
                    120, Qt.TransformationMode.SmoothTransformation))
        layout.addWidget(thumb)
        name = QLabel(bd.title)
        name.setWordWrap(True)
        layout.addWidget(name)
        badge = QLabel(f"● {BUCKET_LABELS[bd.dominant_bucket]}")
        badge.setStyleSheet(f"color: {t[bd.dominant_bucket]}; font-weight: 600;")
        layout.addWidget(badge)
        meta = QLabel(f"{len(bd.shots)} shots · {fmt_time(bd.duration)}")
        meta.setObjectName("muted")
        layout.addWidget(meta)
        open_btn = QPushButton("Open")
        open_btn.setAccessibleName(f"Open breakdown {bd.title}")
        open_btn.clicked.connect(lambda _=False, b=bd: self.open_breakdown(b))
        layout.addWidget(open_btn)
        return frame

    # ------------------------------------------------------------- new --
    def _new_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        title = QLabel("New breakdown")
        title.setObjectName("h1")
        layout.addWidget(title)

        drop = card()
        dl = QVBoxLayout(drop)
        self.drop_label = QLabel("Drag & drop a video here (mp4, mov, mkv, webm)")
        self.drop_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.drop_label.setMinimumHeight(90)
        dl.addWidget(self.drop_label)
        browse = QPushButton("Browse…")
        browse.clicked.connect(self._browse_video)
        dl.addWidget(browse)
        layout.addWidget(drop)

        opts = card()
        form = QFormLayout(opts)
        self.lang_combo = QComboBox()
        self.lang_combo.addItem("English", "en")
        self.lang_combo.addItem("中文 (Chinese)", "zh")
        form.addRow("Report language", self.lang_combo)
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("Tools only (offline, free)", False)
        self.mode_combo.addItem("With vision model (API key)", True)
        self.mode_combo.currentIndexChanged.connect(self._mode_changed)
        form.addRow("Analysis mode", self.mode_combo)
        self.highlights_check = QCheckBox(
            "Highlights / magic-moment analysis (needs vision model)")
        self.highlights_check.setEnabled(False)
        form.addRow("", self.highlights_check)
        self.provider_combo = QComboBox()
        self.provider_combo.addItem("Gemini", "gemini")
        self.provider_combo.addItem("OpenAI-compatible (Doubao / Ark…)", "openai")
        form.addRow("Model provider", self.provider_combo)
        self.endpoint_edit = QLineEdit(self.settings.endpoint)
        self.endpoint_edit.setPlaceholderText("https://…/v1  (OpenAI-compatible only)")
        form.addRow("API endpoint", self.endpoint_edit)
        self.model_edit = QLineEdit(self.settings.model)
        self.model_edit.setPlaceholderText("Model name (optional)")
        form.addRow("Model", self.model_edit)
        self.key_edit = QLineEdit()
        self.key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.key_edit.setPlaceholderText("Stored in Windows Credential Manager, never in a file")
        form.addRow("API key", self.key_edit)
        self._mode_changed()  # initial state matches the default (tools-only)
        layout.addWidget(opts)

        layout.addWidget(self._performance_card())
        layout.addWidget(self._advanced_card())
        layout.addWidget(self._batch_card())
        self.resource_label = QLabel("")
        self.resource_label.setAccessibleName("Live resource use")
        layout.addWidget(self.resource_label)
        self.stage_label = QLabel("")
        layout.addWidget(self.stage_label)
        self.progress = QProgressBar()
        self.progress.setRange(0, len(STAGES))
        self.progress.setValue(0)
        layout.addWidget(self.progress)

        row = QHBoxLayout()
        self.run_btn = QPushButton("Run breakdown")
        self.run_btn.setObjectName("primary")
        self.run_btn.clicked.connect(self._run_job)
        row.addWidget(self.run_btn)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setObjectName("danger")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self._cancel_job)
        row.addWidget(self.cancel_btn)
        self.dry_btn = QPushButton("Dry run")
        self.dry_btn.setAccessibleName("Dry run: validate and show command")
        self.dry_btn.clicked.connect(self._dry_run)
        row.addWidget(self.dry_btn)
        self.retry_btn = QPushButton("Retry last job")
        self.retry_btn.setAccessibleName("Retry last job with same options")
        self.retry_btn.setEnabled(False)
        self.retry_btn.clicked.connect(self._retry_job)
        row.addWidget(self.retry_btn)
        row.addStretch(1)
        layout.addLayout(row)
        layout.addStretch(1)
        return page

    # performance / advanced / batch -----------------------------------
    def _performance_card(self) -> QWidget:
        box = QGroupBox("Performance")
        form = QFormLayout(box)
        self.preset_combo = QComboBox()
        self.preset_combo.setAccessibleName("Performance preset")
        for name in list(builtin_presets()) + list(self.settings.perf_custom):
            self.preset_combo.addItem(name)
        self.preset_combo.addItem("Custom")
        idx = self.preset_combo.findText(self.settings.perf_preset)
        if idx >= 0:
            self.preset_combo.setCurrentIndex(idx)
        self.preset_combo.currentTextChanged.connect(self._preset_changed)
        form.addRow("Preset", self.preset_combo)
        cores = logical_cores()
        self.threads_slider = QSlider(Qt.Orientation.Horizontal)
        self.threads_slider.setRange(1, cores)
        self.threads_slider.setValue(max(1, cores - 1))
        self.threads_slider.setAccessibleName("CPU threads")
        self.threads_label = QLabel(f"{max(1, cores-1)} of {cores} cores")
        self.threads_slider.valueChanged.connect(
            lambda v: self.threads_label.setText(f"{v} of {cores} cores"))
        trow = QHBoxLayout(); trow.addWidget(self.threads_slider)
        trow.addWidget(self.threads_label)
        form.addRow("CPU threads", trow)
        self.priority_combo = QComboBox()
        self.priority_combo.setAccessibleName("Process priority")
        for label, value in (("Normal", "normal"),
                             ("Below normal", "below_normal"),
                             ("Idle", "idle")):
            self.priority_combo.addItem(label, value)
        form.addRow("Priority", self.priority_combo)
        self.mem_cap_spin = QDoubleSpinBox()
        self.mem_cap_spin.setRange(0, 256); self.mem_cap_spin.setDecimals(1)
        self.mem_cap_spin.setSuffix(" GB (0 = no cap)")
        self.mem_cap_spin.setAccessibleName("Memory limit in gigabytes")
        total, avail = system_ram()
        ram = (f"RAM: {avail/1024**3:.1f} GB available of "
               f"{total/1024**3:.1f} GB" if total else "RAM: unknown")
        form.addRow("Memory limit", self.mem_cap_spin)
        form.addRow("", QLabel(ram))
        self.gpu_combo = QComboBox()
        self.gpu_combo.setAccessibleName("GPU (unavailable)")
        self.gpu_combo.addItem("CPU only (engine default)", "cpu")
        for gpu in detect_gpus():
            self.gpu_combo.addItem(f"{gpu} — unavailable", "gpu")
        self.gpu_combo.setEnabled(False)
        self.gpu_combo.setToolTip(GPU_UNAVAILABLE_REASON)
        form.addRow("GPU", self.gpu_combo)
        form.addRow("", QLabel("GPU unavailable: " + GPU_UNAVAILABLE_REASON))
        save_row = QHBoxLayout()
        self.preset_name_edit = QLineEdit()
        self.preset_name_edit.setPlaceholderText("Save current as preset…")
        self.preset_name_edit.setAccessibleName("New preset name")
        save_btn = QPushButton("Save preset")
        save_btn.clicked.connect(self._save_preset)
        save_row.addWidget(self.preset_name_edit); save_row.addWidget(save_btn)
        form.addRow("", save_row)
        self._preset_changed(self.preset_combo.currentText())
        return box

    def _preset_changed(self, name: str) -> None:
        presets = {**builtin_presets(),
                   **{k: PerfProfile.from_dict(v) for k, v in
                      self.settings.perf_custom.items()}}
        profile = presets.get(name)
        if profile is None:
            return
        self.threads_slider.setValue(profile.effective_threads())
        idx = self.priority_combo.findData(profile.priority)
        if idx >= 0:
            self.priority_combo.setCurrentIndex(idx)
        self.mem_cap_spin.setValue(profile.memory_cap_gb)

    def _current_profile(self) -> PerfProfile:
        return PerfProfile(
            name=self.preset_combo.currentText(),
            threads=self.threads_slider.value(),
            priority=str(self.priority_combo.currentData()),
            memory_cap_gb=self.mem_cap_spin.value(), gpu="cpu")

    def _save_preset(self) -> None:
        name = self.preset_name_edit.text().strip()
        if not name:
            return
        profile = self._current_profile(); profile.name = name
        self.settings.perf_custom[name] = profile.to_dict()
        self.settings.save()
        if self.preset_combo.findText(name) < 0:
            self.preset_combo.insertItem(self.preset_combo.count() - 1, name)
        self.preset_combo.setCurrentText(name)
        self.log(f"Saved performance preset '{name}' (no keys stored)")

    def _advanced_card(self) -> QWidget:
        box = QGroupBox("Advanced")
        box.setCheckable(True); box.setChecked(False)
        form = QFormLayout(box)
        def spin(name, lo, hi, val, tip):
            w = QSpinBox(); w.setRange(lo, hi); w.setValue(val)
            w.setAccessibleName(name); w.setToolTip(tip); return w
        def check(name, tip):
            w = QCheckBox(name); w.setAccessibleName(name)
            w.setToolTip(tip); return w
        self.max_shots_spin = spin("Max vision shots", 1, 500, 60,
            "Most shots sent to the vision model (default 60) — flag: --max-vlm-shots")
        form.addRow("Max vision shots", self.max_shots_spin)
        self.workers_spin = spin("Vision workers", 0, 32, 0,
            "Parallel vision-model calls (0 = engine default) — flag: --workers")
        form.addRow("Vision workers", self.workers_spin)
        self.ocr_combo = QComboBox()
        self.ocr_combo.setAccessibleName("OCR language")
        self.ocr_combo.setToolTip("Subtitle/overlay OCR language — flag: --ocr-lang")
        for label, value in (("Default (Chinese/mixed)", None), ("English", "en"),
                             ("Japanese", "ja"), ("Korean", "ko")):
            self.ocr_combo.addItem(label, value)
        form.addRow("OCR language", self.ocr_combo)
        self.packaging_check = check("Packaging layer (subtitles, stickers, SFX)",
            "On by default; off saves ~30-50s per minute — flag: --no-packaging when off")
        self.packaging_check.setChecked(True)
        form.addRow("", self.packaging_check)
        self.no_ocr_check = check("Skip OCR", "flag: --no-ocr")
        form.addRow("", self.no_ocr_check)
        self.no_stems_check = check("Skip voice/music separation",
            "Faster; no stems output — flag: --no-stems")
        form.addRow("", self.no_stems_check)
        self.no_asr_check = check("Skip speech recognition", "flag: --no-asr")
        form.addRow("", self.no_asr_check)
        self.keep_temp_check = check("Keep intermediate files",
            "App-level: when off, temp files are deleted after success only")
        self.keep_temp_check.setChecked(True)
        form.addRow("", self.keep_temp_check)
        return box

    def _batch_card(self) -> QWidget:
        box = QGroupBox("Batch queue")
        layout = QVBoxLayout(box)
        self.batch_list = QListWidget()
        self.batch_list.setAccessibleName("Batch queue with per-item status")
        self.batch_list.setMaximumHeight(110)
        layout.addWidget(self.batch_list)
        row = QHBoxLayout()
        add_btn = QPushButton("Add current video to queue")
        add_btn.clicked.connect(self._batch_add)
        clear_btn = QPushButton("Clear queue")
        clear_btn.clicked.connect(self._batch_clear)
        row.addWidget(add_btn); row.addWidget(clear_btn); row.addStretch(1)
        layout.addLayout(row)
        self._batch: list[Path] = []
        return box

    def _batch_add(self) -> None:
        if self.video_path is None:
            QMessageBox.information(self, "No video", "Choose a video first.")
            return
        self._batch.append(self.video_path)
        self.batch_list.addItem(f"Queued — {self.video_path.name}")

    def _batch_clear(self) -> None:
        self._batch.clear(); self.batch_list.clear()

    def _collect_options(self, video: Path, out: Path) -> JobOptions:
        return JobOptions(
            video=video, output_dir=out,
            language=str(self.lang_combo.currentData()),
            use_vlm=bool(self.mode_combo.currentData()),
            highlights=self.highlights_check.isChecked(),
            provider=str(self.provider_combo.currentData()),
            endpoint=self.endpoint_edit.text().strip(),
            model=self.model_edit.text().strip(),
            max_vlm_shots=self.max_shots_spin.value(),
            workers=self.workers_spin.value(),
            ocr_lang=self.ocr_combo.currentData(),
            packaging=self.packaging_check.isChecked(),
            no_ocr=self.no_ocr_check.isChecked(),
            no_stems=self.no_stems_check.isChecked(),
            no_asr=self.no_asr_check.isChecked(),
            keep_intermediates=self.keep_temp_check.isChecked(),
            perf=self._current_profile().to_dict())

    def _dry_run(self) -> None:
        if self.video_path is None:
            QMessageBox.information(self, "No video", "Choose a video first.")
            return
        out = unique_output_dir(self.settings.library_root(), self.video_path)
        opts = self._collect_options(self.video_path, out)
        key = self.key_edit.text().strip() or settings_mod.get_api_key(opts.provider)
        checks = run_preflight(opts, self.settings.ffmpeg_path, key)
        lines = [f"{'OK ' if c.ok else 'FAIL'} {c.name}: {c.message}"
                 + (f"\n     Fix: {c.fix}" if c.fix else "") for c in checks]
        lines.append("\nCommand:\n" + subprocess.list2cmdline(build_command(opts)))
        QMessageBox.information(self, "Dry run", "\n".join(lines))

    def _retry_job(self) -> None:
        last = getattr(self, "_last_opts", None)
        if last is None:
            return
        self.video_path = last.video
        self._start_job(last.video)

    # diagnostics / self-check ------------------------------------------
    def show_diagnostics(self) -> None:
        import platform as _platform
        total, avail = system_ram()
        try:
            import rea_video
            engine_ver = getattr(rea_video, "__version__", "installed")
        except ImportError:
            engine_ver = "not importable"
        try:
            import keyring
            backend = type(keyring.get_keyring()).__name__
        except Exception:
            backend = "unavailable"
        ffmpeg = deps.check_all(self.settings.ffmpeg_path)
        lines = [
            f"rea-video Studio {VERSION}",
            f"OS: {_platform.platform()}",
            f"CPU: {_platform.processor() or 'unknown'} ({logical_cores()} logical cores)",
            f"RAM: {avail/1024**3:.1f} GB available of {total/1024**3:.1f} GB" if total else "RAM: unknown",
            f"GPUs detected: {', '.join(detect_gpus()) or 'none'} (engine uses CPU)",
            *[f"{d.name}: {d.detail}" for d in ffmpeg],
            f"rea-video engine: {engine_ver}",
            f"Python: {sys.version.split()[0]} ({'frozen exe' if getattr(sys,'frozen',False) else 'source'})",
            f"Keyring backend: {backend}",
            "Last engine command: " + (subprocess.list2cmdline(JobRunner.last_command)
                                       if JobRunner.last_command else "(none yet)"),
        ]
        text = "\n".join(lines)
        dlg = QDialog(self); dlg.setWindowTitle("Diagnostics")
        layout = QVBoxLayout(dlg)
        view = QPlainTextEdit(text); view.setReadOnly(True)
        view.setAccessibleName("Diagnostics text")
        layout.addWidget(view)
        copy_btn = QPushButton("Copy diagnostics")
        from PySide6.QtWidgets import QApplication as _App
        copy_btn.clicked.connect(lambda: _App.clipboard().setText(text))
        layout.addWidget(copy_btn)
        dlg.resize(640, 420); dlg.exec()

    def run_self_check(self) -> None:
        self.log("Running self-check (generated 5s video, tools-only)…")
        from core.selfcheck import run_selfcheck
        class _T(QThread):
            done = Signal(bool, str)
            def run(self_inner):  # noqa: N805
                ok, report = run_selfcheck(
                    self.settings.ffmpeg_path,
                    on_log=lambda l: self.thread.log.emit(l) if self.thread else None)
                self_inner.done.emit(ok, report)
        self._selfcheck_thread = _T()
        self._selfcheck_thread.done.connect(
            lambda ok, report: QMessageBox.information(
                self, "Self-check", ("PASS — " if ok else "") + report))
        self._selfcheck_thread.start()

    def _show_job_error(self, out: Path, code: int) -> None:
        tail = log_tail(out, 30)
        dlg = QDialog(self); dlg.setWindowTitle("Breakdown failed")
        layout = QVBoxLayout(dlg)
        layout.addWidget(QLabel(
            f"The engine exited with code {code}. Last log lines:"))
        view = QPlainTextEdit(tail); view.setReadOnly(True)
        view.setAccessibleName("Last 30 log lines")
        layout.addWidget(view)
        row = QHBoxLayout()
        from PySide6.QtWidgets import QApplication as _App
        copy_btn = QPushButton("Copy log")
        copy_btn.clicked.connect(lambda: _App.clipboard().setText(tail))
        open_btn = QPushButton("Open log file")
        open_btn.clicked.connect(lambda: QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(out / "run.log"))))
        row.addWidget(copy_btn); row.addWidget(open_btn)
        layout.addLayout(row)
        dlg.resize(680, 440); dlg.exec()

    def _mode_changed(self) -> None:
        vlm = bool(self.mode_combo.currentData())
        self.highlights_check.setEnabled(vlm)
        for w in (self.provider_combo, self.endpoint_edit,
                  self.model_edit, self.key_edit):
            w.setEnabled(vlm)

    def _browse_video(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Choose a video", "", VIDEO_FILTER)
        if path:
            self.set_video(Path(path))

    def set_video(self, path: Path) -> None:
        self.video_path = Path(path)
        self.drop_label.setText(f"🎬 {self.video_path.name}\n{self.video_path}")
        self.show_page(1)

    # drag & drop ------------------------------------------------------
    def dragEnterEvent(self, event) -> None:  # noqa: N802
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:  # noqa: N802
        for url in event.mimeData().urls():
            path = Path(url.toLocalFile())
            if path.suffix.lower() in {".mp4", ".mov", ".mkv", ".webm"}:
                self.set_video(path)
                return

    # job --------------------------------------------------------------
    def _run_job(self) -> None:
        if self._batch:
            video = self._batch.pop(0)
            if self.batch_list.count():
                self.batch_list.item(0).setText(f"Running — {video.name}")
            self._start_job(video)
            return
        if self.video_path is None:
            QMessageBox.information(self, "No video", "Choose or drop a video first.")
            return
        self._start_job(self.video_path)

    def _start_job(self, video: Path) -> None:
        use_vlm = bool(self.mode_combo.currentData())
        provider = str(self.provider_combo.currentData())
        key = self.key_edit.text().strip() or settings_mod.get_api_key(provider)
        if self.key_edit.text().strip():
            try:
                settings_mod.set_api_key(provider, self.key_edit.text().strip())
                self.key_edit.clear()
            except settings_mod.SecretStoreUnavailable as exc:
                QMessageBox.warning(self, "Cannot store key", str(exc))
                return
        out = unique_output_dir(self.settings.library_root(), video)
        opts = self._collect_options(video, out)
        checks = run_preflight(opts, self.settings.ffmpeg_path, key)
        bad = preflight_failures(checks)
        for c in checks:
            self.log(f"[preflight] {'OK' if c.ok else 'FAIL'} {c.name}: {c.message}")
        if bad:
            QMessageBox.warning(self, "Cannot start breakdown",
                "\n\n".join(f"{c.message}\nFix: {c.fix}" for c in bad))
            return
        self._last_opts = opts
        self.settings.perf_preset = self.preset_combo.currentText()
        self.settings.perf_current = opts.perf
        self.settings.save()
        self._job_out = out
        self._job_started = __import__("time").time()
        self.runner = JobRunner(opts, api_key=key,
                                on_log=self._thread_log,
                                on_stage=self._thread_stage,
                                ffmpeg_dir=self.settings.ffmpeg_path)
        self.thread = JobThread(self.runner)
        self.thread.log.connect(self.log)
        self.thread.stage.connect(self._on_stage)
        self.thread.finished_code.connect(self._job_done)
        self.run_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.progress.setValue(0)
        self.log(f"Starting breakdown → {out}")
        self.thread.start()
        self._resource_timer = QTimer(self)
        self._resource_timer.timeout.connect(self._update_resources)
        self._resource_timer.start(1000)

    def _update_resources(self) -> None:
        import time as _time
        proc = getattr(self.runner, "_proc", None) if self.runner else None
        if proc is None or proc.poll() is not None:
            return
        rss = process_rss_bytes(proc.pid)
        total, avail = system_ram()
        elapsed = int(_time.time() - getattr(self, "_job_started", _time.time()))
        self.resource_label.setText(
            f"Elapsed {elapsed//60:02d}:{elapsed%60:02d} · "
            f"job RAM {rss/1024**3:.2f} GB" if rss else
            f"Elapsed {elapsed//60:02d}:{elapsed%60:02d}")
        if avail:
            self.resource_label.setText(
                self.resource_label.text() +
                f" · {avail/1024**3:.1f} GB RAM available · GPU: CPU (engine)")

    # callbacks arrive on worker threads; re-emit through the QThread signals
    def _thread_log(self, line: str) -> None:
        if self.thread:
            self.thread.log.emit(line)

    def _thread_stage(self, step: str, done, total) -> None:
        if self.thread:
            self.thread.stage.emit(step, done, total)

    def _on_stage(self, step: str, done, total) -> None:
        idx = STAGES.index(step) if step in STAGES else 0
        self.progress.setValue(idx + 1)
        label = STAGE_LABELS.get(step, step)
        if done is not None and total:
            label += f"  ({done}/{total})"
        self.stage_label.setText(label)

    def _cancel_job(self) -> None:
        if self.runner:
            self.log("Cancelling…")
            self.runner.cancel()

    def _job_done(self, code: int) -> None:
        self.run_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.retry_btn.setEnabled(True)
        timer = getattr(self, "_resource_timer", None)
        if timer:
            timer.stop()
        out = getattr(self, "_job_out", None)
        if self.batch_list.count() and getattr(self, "_batch", None) is not None:
            item = self.batch_list.item(0)
            if item and item.text().startswith("Running"):
                item.setText(("Done — " if code == 0 else "Failed — ")
                             + item.text().removeprefix("Running — "))
                self.batch_list.takeItem(0)
        if code == 0 and out is not None:
            self.progress.setValue(len(STAGES))
            self.stage_label.setText("Done")
            self.refresh_library()
            from core.models import parse_breakdown
            bd = parse_breakdown(out)
            if bd and not self._batch:
                self.open_breakdown(bd)
        else:
            if getattr(self.runner, "memory_exceeded", False):
                reason = "Cancelled: memory limit exceeded (see run.log)."
            elif code == -1:
                reason = "Cancelled by user."
            else:
                reason = f"rea-video exited with code {code}."
            if out is not None:
                mark_failed(out, reason)
            self.stage_label.setText(reason)
            self.log(reason)
            if code not in (0, -1) and out is not None:
                self._show_job_error(out, code)
        if self._batch:
            self._run_job()

    def _library_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        title = QLabel("Library")
        title.setObjectName("h1")
        layout.addWidget(title)
        self.library_list = QListWidget()
        self.library_list.setAccessibleName("Past breakdowns")
        self.library_list.itemDoubleClicked.connect(self._library_open)
        layout.addWidget(self.library_list, 1)
        row = QHBoxLayout()
        open_btn = QPushButton("Open selected")
        open_btn.clicked.connect(lambda: self._library_open(self.library_list.currentItem()))
        row.addWidget(open_btn)
        folder_btn = QPushButton("Open library folder")
        folder_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(
                QUrl.fromLocalFile(str(self.settings.library_root()))))
        row.addWidget(folder_btn)
        row.addStretch(1)
        layout.addLayout(row)
        return page

    def refresh_library(self) -> None:
        root = self.settings.library_root()
        breakdowns = scan_library(root)
        # home grid
        while self.home_grid.count():
            item = self.home_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        if not breakdowns:
            empty = QLabel("No breakdowns yet. Your first one will appear here.")
            empty.setObjectName("muted")
            self.home_grid.addWidget(empty, 0, 0)
        for i, bd in enumerate(breakdowns[:9]):
            self.home_grid.addWidget(self._breakdown_card(bd), i // 3, i % 3)
        # library list
        self.library_list.clear()
        self._library_items: list[Breakdown] = breakdowns
        for bd in breakdowns:
            item = QListWidgetItem(
                f"{bd.title}   ·   {len(bd.shots)} shots · {fmt_time(bd.duration)}"
                f"   ·   {BUCKET_LABELS[bd.dominant_bucket]}")
            self.library_list.addItem(item)
        for folder, reason in failed_jobs(root):
            item = QListWidgetItem(f"⚠ {folder.name} — failed: {reason}")
            self.library_list.addItem(item)

    def _library_open(self, item) -> None:
        if item is None:
            return
        row = self.library_list.row(item)
        if 0 <= row < len(getattr(self, "_library_items", [])):
            self.open_breakdown(self._library_items[row])

    # ---------------------------------------------------------- result --
    def _result_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        self.result_title = QLabel("Breakdown")
        self.result_title.setObjectName("h1")
        layout.addWidget(self.result_title)
        self.result_meta = QLabel("")
        self.result_meta.setObjectName("muted")
        self.result_meta.setWordWrap(True)
        layout.addWidget(self.result_meta)
        self.timeline = TimelineWidget(self.settings.theme)
        self.timeline.shot_selected.connect(self._shot_selected)
        layout.addWidget(self.timeline)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.shot_list = QListWidget()
        self.shot_list.setAccessibleName("Shot list")
        self.shot_list.currentRowChanged.connect(
            lambda row: self._shot_selected(row + 1) if row >= 0 else None)
        splitter.addWidget(self.shot_list)
        self.shot_detail = QTextBrowser()
        self.shot_detail.setAccessibleName("Selected shot detail")
        splitter.addWidget(self.shot_detail)
        splitter.setSizes([380, 640])
        layout.addWidget(splitter, 1)

        row = QHBoxLayout()
        for label, slot in [("Open HTML report in browser", self._open_html),
                            ("Open VIDEO.md folder", self._open_folder),
                            ("Export PDF", self._export_pdf)]:
            btn = QPushButton(label)
            btn.clicked.connect(slot)
            row.addWidget(btn)
        row.addStretch(1)
        layout.addLayout(row)
        return page

    def open_breakdown(self, bd: Breakdown) -> None:
        self.current = bd
        self.result_title.setText(bd.title)
        meta = f"{len(bd.shots)} shots · {fmt_time(bd.duration)} · dominant: " \
               f"{BUCKET_LABELS[bd.dominant_bucket]}"
        if bd.vlm_status:
            meta += f" · VLM: {bd.vlm_status}"
        if bd.verdict:
            meta += f"\n{bd.verdict}"
        self.result_meta.setText(meta)
        self.timeline.theme = self.settings.theme
        self.timeline.set_shots(bd.shots, bd.duration)
        self.shot_list.clear()
        for shot in bd.shots:
            conf = f" · {shot.confidence:.0%}" if shot.confidence is not None else ""
            item = QListWidgetItem(
                f"#{shot.index}  {fmt_time(shot.start)}–{fmt_time(shot.end)}"
                f"  {shot.display_label}{conf}")
            if shot.thumbnail:
                item.setIcon(QIcon(str(shot.thumbnail)))
            self.shot_list.addItem(item)
        if bd.shots:
            self.shot_list.setCurrentRow(0)
        self.show_page(3)

    def _shot_selected(self, index: int) -> None:
        if not self.current or not (1 <= index <= len(self.current.shots)):
            return
        shot = self.current.shots[index - 1]
        self.timeline.select(index)
        if self.shot_list.currentRow() != index - 1:
            self.shot_list.setCurrentRow(index - 1)
        parts = [f"<h2>Shot #{shot.index} — {shot.display_label}</h2>",
                 f"<p>{fmt_time(shot.start)} – {fmt_time(shot.end)}"
                 f" ({shot.duration:.1f}s)"
                 + (f" · confidence {shot.confidence:.0%}"
                    if shot.confidence is not None else "") + "</p>"]
        if shot.thumbnail:
            parts.append(f'<p><img src="{shot.thumbnail.as_uri()}" width="420"></p>')
        for heading, text in [("What is seen", shot.description),
                              ("Evidence", shot.evidence),
                              ("Remake notes", shot.remake)]:
            if text:
                parts.append(f"<h3>{heading}</h3><p>{text}</p>")
        self.shot_detail.setHtml("".join(parts))

    def _open_html(self) -> None:
        if self.current and self.current.report_html.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.current.report_html)))

    def _open_folder(self) -> None:
        if self.current:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.current.folder)))

    def _export_pdf(self) -> None:
        if not self.current:
            return
        md = self.current.folder / "report.md"
        if not md.exists():
            QMessageBox.information(self, "No report.md",
                                    "This breakdown has no report.md to export.")
            return
        target, _ = QFileDialog.getSaveFileName(
            self, "Export PDF", str(self.current.folder / "report.pdf"),
            "PDF (*.pdf)")
        if target:
            export_pdf(md, Path(target))
            self.log(f"PDF exported → {target}")

    # -------------------------------------------------------- settings --
    def _settings_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        title = QLabel("Settings")
        title.setObjectName("h1")
        layout.addWidget(title)
        form_card = card()
        form = QFormLayout(form_card)
        self.set_lang = QComboBox()
        self.set_lang.addItem("English", "en")
        self.set_lang.addItem("中文 (Chinese)", "zh")
        self.set_lang.setCurrentIndex(0 if self.settings.language == "en" else 1)
        form.addRow("Default report language", self.set_lang)
        self.set_theme = QComboBox()
        self.set_theme.addItem("Dark", "dark")
        self.set_theme.addItem("Light", "light")
        self.set_theme.setCurrentIndex(0 if self.settings.theme == "dark" else 1)
        form.addRow("Theme", self.set_theme)
        self.set_ffmpeg = QLineEdit(self.settings.ffmpeg_path)
        self.set_ffmpeg.setPlaceholderText("Folder with ffmpeg.exe (blank = use PATH)")
        form.addRow("ffmpeg folder", self.set_ffmpeg)
        self.set_output = QLineEdit(self.settings.output_root)
        self.set_output.setPlaceholderText(str(self.settings.library_root()))
        form.addRow("Default output / library folder", self.set_output)
        self.set_endpoint = QLineEdit(self.settings.endpoint)
        form.addRow("Model endpoint", self.set_endpoint)
        self.set_model = QLineEdit(self.settings.model)
        form.addRow("Model name", self.set_model)
        self.set_motion = QCheckBox("Reduce motion (disable transitions)")
        self.set_motion.setChecked(self.settings.reduce_motion)
        form.addRow("", self.set_motion)
        layout.addWidget(form_card)
        save = QPushButton("Save settings")
        save.setObjectName("primary")
        save.clicked.connect(self._save_settings)
        layout.addWidget(save)
        check = QPushButton("Check dependencies")
        check.clicked.connect(lambda: self.show_wizard(force=True))
        layout.addWidget(check)
        layout.addStretch(1)
        return page

    def _save_settings(self) -> None:
        s = self.settings
        s.language = str(self.set_lang.currentData())
        s.theme = str(self.set_theme.currentData())
        s.ffmpeg_path = self.set_ffmpeg.text().strip()
        s.output_root = self.set_output.text().strip()
        s.endpoint = self.set_endpoint.text().strip()
        s.model = self.set_model.text().strip()
        s.reduce_motion = self.set_motion.isChecked()
        s.save()
        self.apply_theme()
        self.refresh_library()
        self.log("Settings saved.")

    def apply_theme(self) -> None:
        self.setStyleSheet(stylesheet(self.settings.theme))
        self.timeline.theme = self.settings.theme
        self.timeline.update()

    # ---------------------------------------------------------- wizard --
    def show_wizard(self, force: bool = False) -> None:
        if self.settings.first_run_done and not force:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("rea-video Studio — setup check")
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel(
            "Checking what the breakdown engine needs. Everything here is "
            "free and offline except the optional vision model."))
        status_box = QPlainTextEdit()
        status_box.setReadOnly(True)
        layout.addWidget(status_box)

        def refresh() -> None:
            lines = []
            for dep in deps.check_all(self.settings.ffmpeg_path):
                lines.append(f"{'✓' if dep.ok else '✗'} {dep.name}: {dep.detail}")
            lines.append("")
            lines.append("Optional vision model: get a Gemini key at "
                         "aistudio.google.com/apikey, or use an "
                         "OpenAI-compatible endpoint (e.g. Doubao/Ark). "
                         "Keys are stored in Windows Credential Manager.")
            status_box.setPlainText("\n".join(lines))

        refresh()
        row = QHBoxLayout()
        if os.name == "nt":
            dl = QPushButton("Download ffmpeg")
            def _download() -> None:
                dl.setEnabled(False)
                status_box.appendPlainText("Downloading ffmpeg…")
                try:
                    dest = deps.download_ffmpeg()
                    self.settings.ffmpeg_path = str(dest)
                    self.settings.save()
                    status_box.appendPlainText(f"ffmpeg installed to {dest}")
                except Exception as exc:  # noqa: BLE001
                    status_box.appendPlainText(f"Download failed: {exc}")
                refresh()
            dl.clicked.connect(_download)
            row.addWidget(dl)
        done = QPushButton("Done")
        done.setObjectName("primary")
        def _done() -> None:
            self.settings.first_run_done = True
            self.settings.save()
            dialog.accept()
        done.clicked.connect(_done)
        row.addWidget(done)
        layout.addLayout(row)
        dialog.resize(620, 420)
        dialog.exec()

    # ----------------------------------------------------------- about --
    def show_about(self) -> None:
        QMessageBox.about(
            self, "About rea-video Studio",
            f"<h2>rea-video Studio {VERSION}</h2>"
            "<p>Native desktop workbench for "
            "<a href='https://github.com/JuneYaooo/rea-video'>rea-video</a>, "
            "the open-source shot-by-shot video breakdown engine "
            "(Apache-2.0, by JuneYaooo and contributors).</p>"
            "<p>This app contains no WebView2 or browser engine; the UI is "
            "fully native Qt widgets.</p>"
            "<p>Only remake content you have the rights to.</p>")

    def closeEvent(self, event) -> None:  # noqa: N802
        if self.thread and self.thread.isRunning():
            answer = QMessageBox.question(
                self, "Breakdown running",
                "A breakdown is still running. Cancel it and quit?")
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            if self.runner:
                self.runner.cancel()
            self.thread.wait(8000)
        super().closeEvent(event)
