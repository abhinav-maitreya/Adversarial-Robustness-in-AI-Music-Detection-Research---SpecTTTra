"""
SONICS Data Processing Studio - GUI Main Module (PySide6)
Contains the 4-window workflow (Initialize, Perturbation, Processing, Processing Complete)
with rich visual design, input validation, confirmation dialogs, and background processing.
"""

import sys
import os
import time
from PySide6.QtCore import Qt, QSize, Signal
from PySide6.QtGui import QFont, QIcon, QColor, QPalette
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QSpinBox, QComboBox, QPushButton, QProgressBar, QCheckBox,
    QFileDialog, QMessageBox, QFrame, QStackedWidget, QGroupBox, QGridLayout,
    QTextEdit, QDialog, QDialogButtonBox, QGraphicsDropShadowEffect
)

from dataset_manager import (
    validate_sonics_directory, parse_division_ratio,
    validate_saving_directory, select_and_export_subset
)
from worker_thread import AudioProcessingWorker


DARK_STYLESHEET = """
QMainWindow {
    background-color: #0F172A;
}

QWidget {
    font-family: 'Segoe UI', 'Outfit', sans-serif;
    color: #F8FAFC;
}

/* Header & Step Bar */
#HeaderCard {
    background-color: #1E293B;
    border-radius: 12px;
    border: 1px solid #334155;
    padding: 16px;
}

.StepBadge {
    background-color: #334155;
    color: #94A3B8;
    border-radius: 16px;
    padding: 6px 16px;
    font-weight: 600;
    font-size: 13px;
}

.StepBadgeActive {
    background-color: #3B82F6;
    color: #FFFFFF;
    border-radius: 16px;
    padding: 6px 16px;
    font-weight: 700;
    font-size: 13px;
}

.StepBadgeDone {
    background-color: #10B981;
    color: #FFFFFF;
    border-radius: 16px;
    padding: 6px 16px;
    font-weight: 600;
    font-size: 13px;
}

/* Section Cards */
#ContentCard {
    background-color: #1E293B;
    border-radius: 14px;
    border: 1px solid #334155;
    padding: 24px;
}

QLabel {
    font-size: 14px;
    color: #E2E8F0;
}

.HeadingText {
    font-size: 24px;
    font-weight: 700;
    color: #F8FAFC;
}

.SubHeadingText {
    font-size: 14px;
    color: #94A3B8;
}

/* Inputs & Combos */
QLineEdit, QSpinBox, QComboBox {
    background-color: #0F172A;
    border: 1px solid #475569;
    border-radius: 8px;
    padding: 10px 14px;
    font-size: 14px;
    color: #F8FAFC;
    selection-background-color: #3B82F6;
}

QLineEdit:focus, QSpinBox:focus, QComboBox:focus {
    border: 2px solid #3B82F6;
}

QComboBox::drop-down {
    border: none;
    padding-right: 12px;
}

QComboBox QAbstractItemView {
    background-color: #1E293B;
    border: 1px solid #475569;
    selection-background-color: #3B82F6;
    color: #F8FAFC;
}

/* Buttons */
QPushButton {
    background-color: #3B82F6;
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 12px 24px;
    font-size: 14px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #2563EB;
}

QPushButton:pressed {
    background-color: #1D4ED8;
}

QPushButton#SecondaryBtn {
    background-color: #334155;
    color: #E2E8F0;
}

QPushButton#SecondaryBtn:hover {
    background-color: #475569;
}

QPushButton#DangerBtn {
    background-color: #EF4444;
    color: #FFFFFF;
}

QPushButton#DangerBtn:hover {
    background-color: #DC2626;
}

QPushButton#SuccessBtn {
    background-color: #10B981;
    color: #FFFFFF;
}

QPushButton#SuccessBtn:hover {
    background-color: #059669;
}

/* Checkboxes & Toggles */
QCheckBox {
    font-size: 14px;
    color: #E2E8F0;
    spacing: 10px;
}

QCheckBox::indicator {
    width: 20px;
    height: 20px;
    border-radius: 4px;
    border: 1px solid #475569;
    background-color: #0F172A;
}

QCheckBox::indicator:checked {
    background-color: #3B82F6;
    border: 1px solid #3B82F6;
    image: url(none);
}

/* Progress Bar */
QProgressBar {
    background-color: #0F172A;
    border: 1px solid #334155;
    border-radius: 10px;
    text-align: center;
    color: #FFFFFF;
    font-weight: 700;
    height: 28px;
}

QProgressBar::chunk {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3B82F6, stop:1 #60A5FA);
    border-radius: 9px;
}

/* Info Box */
#InfoBox {
    background-color: #0F172A;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 12px;
}
"""


class ConfirmationSummaryDialog(QDialog):
    """Confirmation Dialog shown before starting processing."""
    def __init__(self, init_data, pert_data, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Confirm Processing Launch")
        self.resize(520, 480)
        self.setStyleSheet(DARK_STYLESHEET)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Summary of Configurations")
        title.setProperty("class", "HeadingText")
        title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        layout.addWidget(title)

        summary_text = (
            "<b>Dataset & Selection:</b><br>"
            f"• <b>SONICS Source:</b> {init_data['sonics_dir']}<br>"
            f"• <b>Saving Directory:</b> {init_data['saving_dir']}<br>"
            f"• <b>Total Tracks:</b> {init_data['total_tracks']}<br>"
            f"• <b>Division Ratio:</b> {init_data['ratio_str']} "
            f"({init_data['real_requested']} Real, {init_data['fake_requested']} Synthetic)<br>"
            f"• <b>Random Seed:</b> {init_data['random_seed']}<br><br>"
            "<b>Perturbation Parameters:</b><br>"
            f"• <b>Resampling:</b> {pert_data['resampling']}<br>"
            f"• <b>Lossy Codec:</b> {pert_data['lossy_codec']}<br>"
            f"• <b>Pitch Shift:</b> {pert_data['pitch']}<br>"
            f"• <b>Tempo Stretch:</b> {pert_data['tempo']}<br>"
            f"• <b>Butterworth 8kHz Low-Pass:</b> {'ON' if pert_data['butterworth_8khz'] else 'OFF'}<br>"
            f"• <b>LUFS Normalization (-14 LUFS):</b> {'ON' if pert_data['normalize_14lufs'] else 'OFF'}<br>"
        )

        display_area = QTextEdit()
        display_area.setReadOnly(True)
        display_area.setHtml(summary_text)
        layout.addWidget(display_area)

        btn_box = QHBoxLayout()
        btn_box.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("SecondaryBtn")
        cancel_btn.clicked.connect(self.reject)
        btn_box.addWidget(cancel_btn)

        confirm_btn = QPushButton("Confirm & Start")
        confirm_btn.setObjectName("SuccessBtn")
        confirm_btn.clicked.connect(self.accept)
        btn_box.addWidget(confirm_btn)

        layout.addLayout(btn_box)


class SonicsApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SONICS Dataset Preparation Studio")
        self.resize(850, 720)
        self.setStyleSheet(DARK_STYLESHEET)

        # State storage
        self.init_data = {
            "sonics_dir": "",
            "saving_dir": "",
            "total_tracks": 600,
            "ratio_str": "1 by 1",
            "random_seed": 42,
            "real_requested": 300,
            "fake_requested": 300,
        }

        self.pert_data = {
            "resampling": "16 kHz",
            "lossy_codec": "None",
            "pitch": "None",
            "tempo": "None",
            "butterworth_8khz": False,
            "normalize_14lufs": False,
        }

        self.prepared_tasks_data = None
        self.worker_thread = None

        self.init_ui()

    def init_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(16)

        # Top Navigation/Step Bar
        header_card = QFrame()
        header_card.setObjectName("HeaderCard")
        header_layout = QHBoxLayout(header_card)
        header_layout.setContentsMargins(16, 12, 16, 12)

        title_label = QLabel("SONICS Dataset Processor")
        title_label.setFont(QFont("Segoe UI", 16, QFont.Bold))
        header_layout.addWidget(title_label)
        header_layout.addStretch()

        self.step_badges = []
        step_names = ["1. Initialize", "2. Perturbation", "3. Processing", "4. Complete"]
        for idx, name in enumerate(step_names):
            badge = QLabel(name)
            badge.setProperty("class", "StepBadgeActive" if idx == 0 else "StepBadge")
            header_layout.addWidget(badge)
            self.step_badges.append(badge)

        main_layout.addWidget(header_card)

        # Stacked Widget for the 4 Windows
        self.stacked_widget = QStackedWidget()
        
        # 1. Initialize Window
        self.window_init = self.create_initialize_window()
        self.stacked_widget.addWidget(self.window_init)

        # 2. Perturbation Window
        self.window_pert = self.create_perturbation_window()
        self.stacked_widget.addWidget(self.window_pert)

        # 3. Processing Window
        self.window_proc = self.create_processing_window()
        self.stacked_widget.addWidget(self.window_proc)

        # 4. Processing Complete Window
        self.window_comp = self.create_complete_window()
        self.stacked_widget.addWidget(self.window_comp)

        main_layout.addWidget(self.stacked_widget, stretch=1)

    def update_step_indicator(self, active_index: int):
        for idx, badge in enumerate(self.step_badges):
            if idx < active_index:
                badge.setProperty("class", "StepBadgeDone")
            elif idx == active_index:
                badge.setProperty("class", "StepBadgeActive")
            else:
                badge.setProperty("class", "StepBadge")
            badge.style().unpolish(badge)
            badge.style().polish(badge)

    # =========================================================================
    # 1. INITIALIZE WINDOW
    # =========================================================================
    def create_initialize_window(self) -> QWidget:
        card = QFrame()
        card.setObjectName("ContentCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        heading = QLabel("Initialize")
        heading.setFont(QFont("Segoe UI", 20, QFont.Bold))
        layout.addWidget(heading)

        grid = QGridLayout()
        grid.setSpacing(14)

        # a) SONICS Directory
        grid.addWidget(QLabel("a) SONICS Directory:"), 0, 0)
        self.init_sonics_input = QLineEdit()
        self.init_sonics_input.setPlaceholderText("Select root directory containing SONICS dataset...")
        self.init_sonics_input.textChanged.connect(self.on_sonics_dir_changed)
        grid.addWidget(self.init_sonics_input, 0, 1)

        browse_sonics_btn = QPushButton("Browse...")
        browse_sonics_btn.setObjectName("SecondaryBtn")
        browse_sonics_btn.clicked.connect(self.browse_sonics_dir)
        grid.addWidget(browse_sonics_btn, 0, 2)

        # Detection display box
        self.detection_label = QLabel("SONICS Status: Please select a valid dataset folder.")
        self.detection_label.setObjectName("InfoBox")
        grid.addWidget(self.detection_label, 1, 1, 1, 2)

        # b) Batch Size / Total Track
        grid.addWidget(QLabel("b) Total Tracks (Batch Size):"), 2, 0)
        self.init_batch_input = QSpinBox()
        self.init_batch_input.setRange(1, 1000000)
        self.init_batch_input.setValue(600)
        grid.addWidget(self.init_batch_input, 2, 1, 1, 2)

        # c) Division Ratio
        grid.addWidget(QLabel("c) Division Ratio ('real' by 'fake'):"), 3, 0)
        self.init_ratio_input = QLineEdit("1 by 1")
        self.init_ratio_input.setPlaceholderText("e.g. 1 by 1, 1:2, 3 by 1")
        grid.addWidget(self.init_ratio_input, 3, 1, 1, 2)

        # d) Saving Directory
        grid.addWidget(QLabel("d) Saving Directory:"), 4, 0)
        self.init_saving_input = QLineEdit()
        self.init_saving_input.setPlaceholderText("Select target directory for processed dataset...")
        grid.addWidget(self.init_saving_input, 4, 1)

        browse_saving_btn = QPushButton("Browse...")
        browse_saving_btn.setObjectName("SecondaryBtn")
        browse_saving_btn.clicked.connect(self.browse_saving_dir)
        grid.addWidget(browse_saving_btn, 4, 2)

        # e) Random Seed Value
        grid.addWidget(QLabel("e) Random Seed Value:"), 5, 0)
        self.init_seed_input = QSpinBox()
        self.init_seed_input.setRange(0, 2147483647)
        self.init_seed_input.setValue(42)
        grid.addWidget(self.init_seed_input, 5, 1, 1, 2)

        layout.addLayout(grid)
        layout.addStretch()

        # Bottom Next Button
        bottom_box = QHBoxLayout()
        bottom_box.addStretch()
        next_btn = QPushButton("Next  ➔")
        next_btn.clicked.connect(self.on_init_next_clicked)
        bottom_box.addWidget(next_btn)

        layout.addLayout(bottom_box)
        return card

    def browse_sonics_dir(self):
        path = QFileDialog.getExistingDirectory(self, "Select SONICS Dataset Directory")
        if path:
            self.init_sonics_input.setText(path)

    def browse_saving_dir(self):
        path = QFileDialog.getExistingDirectory(self, "Select Saving Directory")
        if path:
            self.init_saving_input.setText(path)

    def on_sonics_dir_changed(self, text):
        if not text or not os.path.exists(text):
            self.detection_label.setText("SONICS Status: Path does not exist.")
            return

        ds_info = validate_sonics_directory(text)
        if ds_info["valid"]:
            self.detection_label.setText(
                f"✅ Valid SONICS Dataset Detected!\n"
                f"• Real Songs found: {ds_info['real_count']}\n"
                f"• Fake (Synthetic) Songs found: {ds_info['fake_count']}"
            )
        else:
            self.detection_label.setText(f"❌ {ds_info['error']}")

    def on_init_next_clicked(self):
        sonics_dir = self.init_sonics_input.text().strip()
        saving_dir = self.init_saving_input.text().strip()
        total_tracks = self.init_batch_input.value()
        ratio_str = self.init_ratio_input.text().strip()
        seed_val = self.init_seed_input.value()

        # 1. Check SONICS directory format
        ds_info = validate_sonics_directory(sonics_dir)
        if not ds_info["valid"]:
            QMessageBox.critical(self, "Invalid SONICS Directory", ds_info["error"])
            return

        # 2. Check Ratio division
        try:
            real_req, fake_req = parse_division_ratio(ratio_str, total_tracks)
        except ValueError as ve:
            QMessageBox.critical(self, "Ratio Division Error", str(ve))
            return

        # 3. Check Batch size vs available files
        if real_req > ds_info["real_count"]:
            QMessageBox.critical(
                self, "Batch Size Error",
                f"Batch size requirement failed:\nRequested {real_req} real songs, but only {ds_info['real_count']} exist in real_songs!"
            )
            return
        if fake_req > ds_info["fake_count"]:
            QMessageBox.critical(
                self, "Batch Size Error",
                f"Batch size requirement failed:\nRequested {fake_req} fake songs, but only {ds_info['fake_count']} exist in fake_songs!"
            )
            return

        # 4. Check Saving directory empty condition
        try:
            validate_saving_directory(saving_dir)
        except ValueError as ve:
            QMessageBox.critical(self, "Saving Directory Error", str(ve))
            return

        # Prepare subset selection and metadata CSV creation
        try:
            tasks_info = select_and_export_subset(
                sonics_dir, saving_dir, total_tracks, ratio_str, seed_val
            )
            self.prepared_tasks_data = tasks_info

            # Save state
            self.init_data = {
                "sonics_dir": sonics_dir,
                "saving_dir": saving_dir,
                "total_tracks": total_tracks,
                "ratio_str": ratio_str,
                "random_seed": seed_val,
                "real_requested": real_req,
                "fake_requested": fake_req,
            }

            # Navigate to Perturbation window
            self.stacked_widget.setCurrentIndex(1)
            self.update_step_indicator(1)

        except Exception as e:
            QMessageBox.critical(self, "Initialization Error", f"Failed to initialize dataset subset:\n{str(e)}")

    # =========================================================================
    # 2. PERTURBATION WINDOW
    # =========================================================================
    def create_perturbation_window(self) -> QWidget:
        card = QFrame()
        card.setObjectName("ContentCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        heading = QLabel("Perturbation")
        heading.setFont(QFont("Segoe UI", 20, QFont.Bold))
        layout.addWidget(heading)

        subnote = QLabel(
            "<b>Standardized Audio Baseline:</b> WAV, Mono, 16 kHz, PCM 16-bit.<br>"
            "<i>Note: Original SONICS files will remain untouched.</i>"
        )
        subnote.setObjectName("InfoBox")
        layout.addWidget(subnote)

        grid = QGridLayout()
        grid.setSpacing(14)

        # a) Resampling
        grid.addWidget(QLabel("a) Resampling:"), 0, 0)
        self.pert_resample_combo = QComboBox()
        self.pert_resample_combo.addItems(["16 kHz", "22.05 kHz", "44.1 kHz", "48 kHz", "None"])
        grid.addWidget(self.pert_resample_combo, 0, 1)

        # b) Lossy Codec
        grid.addWidget(QLabel("b) Lossy Codec:"), 1, 0)
        self.pert_codec_combo = QComboBox()
        self.pert_codec_combo.addItems(["MP3 128 kbps", "MP3 192 kbps", "MP3 320 kbps", "AAC 128 kbps", "None"])
        grid.addWidget(self.pert_codec_combo, 1, 1)

        # c) Pitch
        grid.addWidget(QLabel("c) Pitch Shift:"), 2, 0)
        self.pert_pitch_combo = QComboBox()
        self.pert_pitch_combo.addItems(["-2 semitones", "-1 semitone", "+1 semitone", "+2 semitones", "None"])
        self.pert_pitch_combo.setCurrentText("None")
        grid.addWidget(self.pert_pitch_combo, 2, 1)

        # d) Tempo
        grid.addWidget(QLabel("d) Tempo Stretch:"), 3, 0)
        self.pert_tempo_combo = QComboBox()
        self.pert_tempo_combo.addItems(["-10%", "-5%", "+5%", "+10%", "None"])
        self.pert_tempo_combo.setCurrentText("None")
        grid.addWidget(self.pert_tempo_combo, 3, 1)

        # e) Butterworth Low-pass filter
        grid.addWidget(QLabel("e) Butterworth Low-pass (8 kHz Cutoff):"), 4, 0)
        self.pert_butterworth_check = QCheckBox("Enable Filter (ON)")
        grid.addWidget(self.pert_butterworth_check, 4, 1)

        # f) LUFS Loudness Normalization
        grid.addWidget(QLabel("f) Normalize to -14 LUFS Loudness:"), 5, 0)
        self.pert_lufs_check = QCheckBox("Enable LUFS Normalization (ON)")
        grid.addWidget(self.pert_lufs_check, 5, 1)

        layout.addLayout(grid)
        layout.addStretch()

        # Bottom Buttons (Back & Start)
        bottom_box = QHBoxLayout()
        back_btn = QPushButton("⬅ Back")
        back_btn.setObjectName("SecondaryBtn")
        back_btn.clicked.connect(self.on_pert_back_clicked)
        bottom_box.addWidget(back_btn)

        bottom_box.addStretch()

        start_btn = QPushButton("Start Processing  ▶")
        start_btn.setObjectName("SuccessBtn")
        start_btn.clicked.connect(self.on_pert_start_clicked)
        bottom_box.addWidget(start_btn)

        layout.addLayout(bottom_box)
        return card

    def on_pert_back_clicked(self):
        reply = QMessageBox.question(
            self, "Confirm Navigation",
            "Are you sure you want to go back to the Initialize window?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.stacked_widget.setCurrentIndex(0)
            self.update_step_indicator(0)

    def on_pert_start_clicked(self):
        # Save perturbation state
        self.pert_data = {
            "resampling": self.pert_resample_combo.currentText(),
            "lossy_codec": self.pert_codec_combo.currentText(),
            "pitch": self.pert_pitch_combo.currentText(),
            "tempo": self.pert_tempo_combo.currentText(),
            "butterworth_8khz": self.pert_butterworth_check.isChecked(),
            "normalize_14lufs": self.pert_lufs_check.isChecked(),
        }

        # Show summary confirmation dialog
        dlg = ConfirmationSummaryDialog(self.init_data, self.pert_data, self)
        if dlg.exec() == QDialog.Accepted:
            self.launch_processing()

    # =========================================================================
    # 3. PROCESSING WINDOW
    # =========================================================================
    def create_processing_window(self) -> QWidget:
        card = QFrame()
        card.setObjectName("ContentCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        heading = QLabel("Processing")
        heading.setFont(QFont("Segoe UI", 20, QFont.Bold))
        layout.addWidget(heading)

        # Status & Stats
        self.proc_status_label = QLabel("Initializing background audio tasks...")
        self.proc_status_label.setFont(QFont("Segoe UI", 13, QFont.DemiBold))
        layout.addWidget(self.proc_status_label)

        # Progress Bar
        self.proc_progress_bar = QProgressBar()
        self.proc_progress_bar.setRange(0, 100)
        self.proc_progress_bar.setValue(0)
        layout.addWidget(self.proc_progress_bar)

        # ETA Label
        self.proc_eta_label = QLabel("Estimated Time Left: Calculating...")
        self.proc_eta_label.setFont(QFont("Segoe UI", 13))
        layout.addWidget(self.proc_eta_label)

        # Destination Label
        self.proc_dir_label = QLabel("Saving to Directory: ...")
        self.proc_dir_label.setObjectName("InfoBox")
        layout.addWidget(self.proc_dir_label)

        layout.addStretch()

        # Cancel Button
        cancel_box = QHBoxLayout()
        cancel_box.addStretch()
        cancel_btn = QPushButton("Cancel Processing ✖")
        cancel_btn.setObjectName("DangerBtn")
        cancel_btn.clicked.connect(self.on_proc_cancel_clicked)
        cancel_box.addWidget(cancel_btn)

        layout.addLayout(cancel_box)
        return card

    def launch_processing(self):
        self.stacked_widget.setCurrentIndex(2)
        self.update_step_indicator(2)

        tasks = self.prepared_tasks_data["tasks"]
        saving_dir = self.init_data["saving_dir"]

        self.proc_dir_label.setText(f"📁 Saving to Directory: {saving_dir}")
        self.proc_progress_bar.setValue(0)
        self.proc_status_label.setText(f"Processed 0 / {len(tasks)} files (Remaining: {len(tasks)})")
        self.proc_eta_label.setText("Estimated Time Left: Calculating...")

        # Start background worker thread
        self.worker_thread = AudioProcessingWorker(tasks, self.pert_data, parent=self)
        self.worker_thread.progress_updated.connect(self.on_worker_progress)
        self.worker_thread.processing_complete.connect(self.on_worker_complete)
        self.worker_thread.processing_cancelled.connect(self.on_worker_cancelled)
        self.worker_thread.start()

    def on_worker_progress(self, completed, total, current_filename, eta_seconds):
        percent = int((completed / total) * 100) if total > 0 else 0
        self.proc_progress_bar.setValue(percent)

        remaining = total - completed
        self.proc_status_label.setText(
            f"Processed {completed} / {total} files (Remaining: {remaining})\n"
            f"Current file: {current_filename}"
        )

        if eta_seconds > 0:
            m, s = divmod(int(eta_seconds), 60)
            h, m = divmod(m, 60)
            if h > 0:
                eta_str = f"{h}h {m}m {s}s"
            elif m > 0:
                eta_str = f"{m}m {s}s"
            else:
                eta_str = f"{s}s"
            self.proc_eta_label.setText(f"Estimated Time Left: {eta_str}")
        else:
            self.proc_eta_label.setText("Estimated Time Left: Almost done...")

    def on_proc_cancel_clicked(self):
        reply = QMessageBox.question(
            self, "Confirm Cancellation",
            "Are you sure you want to cancel the audio dataset preparation?\n"
            "Processing will safely stop without corrupting already processed files.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            if self.worker_thread and self.worker_thread.isRunning():
                self.worker_thread.cancel()

    def on_worker_cancelled(self, summary):
        QMessageBox.information(
            self, "Processing Cancelled",
            f"Processing safely stopped!\n\nCompleted: {summary['completed']} / {summary['total']}\n"
            f"Successful: {summary['success']}\nFailed: {summary['failed']}"
        )
        # Return to Initialize window
        self.stacked_widget.setCurrentIndex(0)
        self.update_step_indicator(0)

    def on_worker_complete(self, summary):
        # Update Complete Window statistics and show complete screen
        self.show_complete_window(summary)

    # =========================================================================
    # 4. PROCESSING COMPLETE WINDOW
    # =========================================================================
    def create_complete_window(self) -> QWidget:
        card = QFrame()
        card.setObjectName("ContentCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)

        heading = QLabel("Processing Complete")
        heading.setFont(QFont("Segoe UI", 20, QFont.Bold))
        layout.addWidget(heading)

        self.comp_saved_label = QLabel("Saved to directory: ...")
        self.comp_saved_label.setFont(QFont("Segoe UI", 13, QFont.DemiBold))
        layout.addWidget(self.comp_saved_label)

        sub_msg = QLabel("Dataset preparation complete.")
        sub_msg.setFont(QFont("Segoe UI", 14, QFont.Bold))
        sub_msg.setStyleSheet("color: #10B981;")
        layout.addWidget(sub_msg)

        # Summary Statistics Display Table / Text
        self.comp_summary_display = QTextEdit()
        self.comp_summary_display.setReadOnly(True)
        self.comp_summary_display.setFont(QFont("Consolas", 12))
        layout.addWidget(self.comp_summary_display)

        layout.addStretch()

        # Finish Button
        bottom_box = QHBoxLayout()
        bottom_box.addStretch()

        finish_btn = QPushButton("Finish")
        finish_btn.setObjectName("SuccessBtn")
        finish_btn.clicked.connect(self.on_comp_finish_clicked)
        bottom_box.addWidget(finish_btn)

        layout.addLayout(bottom_box)
        return card

    def show_complete_window(self, summary):
        self.stacked_widget.setCurrentIndex(3)
        self.update_step_indicator(3)

        saving_dir = self.init_data["saving_dir"]
        self.comp_saved_label.setText(f"Saved to directory: \"{saving_dir}\"")

        summary_text = (
            f"Requested:              {self.init_data['total_tracks']}\n"
            f"Real:                   {self.init_data['real_requested']}\n"
            f"Synthetic:              {self.init_data['fake_requested']}\n"
            f"Successfully converted: {summary['success']}\n"
            f"Failed:                 {summary['failed']}\n"
        )
        self.comp_summary_display.setPlainText(summary_text)

    def on_comp_finish_clicked(self):
        # Redirect back to Initialize window retaining settings
        self.stacked_widget.setCurrentIndex(0)
        self.update_step_indicator(0)


def main():
    app = QApplication(sys.argv)
    window = SonicsApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
