"""
Background Worker Thread for SONICS Audio Processing.
Runs audio conversion tasks in the background with real-time ETA calculation,
progress reporting, error recovery, and safe cancellation.
"""

import time
import os
from PySide6.QtCore import QThread, Signal
from audio_processor import process_single_audio_file


class AudioProcessingWorker(QThread):
    # Signals for UI updates
    progress_updated = Signal(int, int, str, float)  # completed, total, current_file, eta_seconds
    file_processed = Signal(bool, str, str)          # success, filename, error_msg
    processing_complete = Signal(dict)               # summary dict
    processing_cancelled = Signal(dict)              # partial summary dict

    def __init__(self, tasks, perturbations, parent=None):
        super().__init__(parent)
        self.tasks = tasks
        self.perturbations = perturbations
        self._is_cancelled = False

    def cancel(self):
        """Requests safe cancellation of the processing loop."""
        self._is_cancelled = True

    def run(self):
        total_tasks = len(self.tasks)
        completed_count = 0
        success_count = 0
        fail_count = 0
        errors = []

        start_time = time.time()

        for idx, (inp_path, out_path, category) in enumerate(self.tasks):
            if self._is_cancelled:
                # Clean up any partial output file
                if os.path.exists(out_path + ".tmp.wav"):
                    try:
                        os.remove(out_path + ".tmp.wav")
                    except Exception:
                        pass
                
                elapsed = time.time() - start_time
                summary = {
                    "total": total_tasks,
                    "completed": completed_count,
                    "success": success_count,
                    "failed": fail_count,
                    "elapsed": elapsed,
                    "cancelled": True,
                    "errors": errors
                }
                self.processing_cancelled.emit(summary)
                return

            filename = os.path.basename(inp_path)
            
            # Process single audio file with error handling
            try:
                process_single_audio_file(inp_path, out_path, self.perturbations)
                success_count += 1
                self.file_processed.emit(True, filename, "")
            except Exception as e:
                fail_count += 1
                err_msg = str(e)
                errors.append((filename, err_msg))
                self.file_processed.emit(False, filename, err_msg)

            completed_count += 1
            elapsed = time.time() - start_time
            rate = completed_count / elapsed if elapsed > 0 else 0
            remaining_sec = (total_tasks - completed_count) / rate if rate > 0 else 0.0

            self.progress_updated.emit(completed_count, total_tasks, filename, remaining_sec)

        elapsed = time.time() - start_time
        summary = {
            "total": total_tasks,
            "completed": completed_count,
            "success": success_count,
            "failed": fail_count,
            "elapsed": elapsed,
            "cancelled": False,
            "errors": errors
        }
        self.processing_complete.emit(summary)
