"""
Camera-based barcode scanner dialog using OpenCV and pyzbar.

Writes a debug log (scan_debug.log) next to the app so scanning issues
can be diagnosed instead of silently failing.

Supports two modes:
- Single-scan (default): scan once, show "Use Scanned Code" button
- Continuous (cashier): auto-accept on detection, beep, keep dialog open for next scan
"""
import os
import sys
import time

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QHBoxLayout, QPushButton,
    QFrame, QLineEdit,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QImage, QPixmap
from PyQt6.QtMultimedia import QSoundEffect
from PyQt6.QtCore import QUrl

ACCENT = "#E8445A"
CARD_BG = "#FFFFFF"
TEXT_PRI = "#1A1C2A"
TEXT_SEC = "#888CA0"
BORDER = "#E8EAF0"


def _beep_sound():
    """Create a QSoundEffect for the barcode beep."""
    # Use a generated beep or try to load a system sound
    effect = QSoundEffect()
    effect.setVolume(0.5)
    return effect


def _play_beep():
    """Play a simple beep sound."""
    try:
        # Try to use the system beep
        import winsound
        winsound.Beep(1000, 150)  # 1000Hz for 150ms
    except Exception:
        pass


def _log_path():
    """Where to write the debug log — next to the exe/script."""
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
        # put it at project root instead of ui/dialogs
        base = os.path.abspath(os.path.join(base, "..", ".."))
    return os.path.join(base, "scan_debug.log")


def _debug(msg):
    """Append a timestamped line to the debug log."""
    try:
        with open(_log_path(), "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")
    except Exception:
        pass


class CameraThread(QThread):
    """Background thread for capturing and processing camera frames."""
    frame_ready = pyqtSignal(QImage)
    barcode_detected = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self, camera_index=0, parent=None):
        super().__init__(parent)
        self.camera_index = camera_index
        self._running = False
        self._cap = None

    def run(self):
        try:
            self._run_impl()
        except Exception as e:
            _debug(f"THREAD FATAL: {e}")
            self.error_occurred.emit(f"Camera thread error: {e}")

    def _run_impl(self):
        # Lazy import cv2 and pyzbar inside the thread
        try:
            import cv2
            import numpy as np
            from pyzbar import pyzbar
            _debug(f"cv2={cv2.__version__}, numpy={np.__version__}, pyzbar imported OK in thread")
        except ImportError as e:
            _debug(f"IMPORT FAIL in thread: {e}")
            self.error_occurred.emit(f"Missing library: {e}")
            return

        self._running = True

        try:
            # Try multiple backends
            backends = [cv2.CAP_DSHOW, cv2.CAP_ANY]
            if hasattr(cv2, "CAP_MSMF"):
                backends.append(cv2.CAP_MSMF)

            opened_backend = None
            for backend in backends:
                try:
                    self._cap = cv2.VideoCapture(self.camera_index, backend)
                    if self._cap.isOpened():
                        ret, frame = self._cap.read()
                        if ret:
                            opened_backend = backend
                            _debug(f"Camera opened with backend {backend}, frame {frame.shape}")
                            break
                except Exception as ex:
                    _debug(f"Backend {backend} failed: {ex}")
                    if self._cap:
                        try:
                            self._cap.release()
                        except Exception:
                            pass
                        self._cap = None

            if not self._cap or not self._cap.isOpened():
                _debug("No camera could be opened")
                self.error_occurred.emit(
                    "Could not open camera. Make sure your webcam is connected "
                    "and not in use by another application."
                )
                self._running = False
                return

            # Request the highest resolution the camera supports.
            # Forcing a small resolution is a common reason barcodes
            # fail to decode — there aren't enough pixels for zbar.
            for w, h in [(1920, 1080), (1280, 720), (640, 480)]:
                self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
                self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)

            real_w = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            real_h = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            _debug(f"Capture resolution: {real_w}x{real_h}")

            frame_count = 0
            decode_calls = 0
            hits = 0
            saved_sample = False

            while self._running:
                ret, frame = self._cap.read()
                if not ret:
                    continue

                frame_count += 1

                # Save ONE sample frame so we can inspect what the camera actually sees
                if not saved_sample:
                    try:
                        sample_path = os.path.join(
                            os.path.dirname(_log_path()), "camera_sample.jpg")
                        cv2.imwrite(sample_path, frame)
                        _debug(f"Saved sample frame to {sample_path} ({frame.shape})")
                    except Exception as ex:
                        _debug(f"Failed to save sample: {ex}")
                    saved_sample = True

                # ---- Try to decode with several strategies ----
                barcodes = []
                last_error = None
                try:
                    # Strategy 1: raw color frame
                    barcodes = pyzbar.decode(frame)
                    decode_calls += 1
                    if not barcodes:
                        # Strategy 2: grayscale
                        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                        barcodes = pyzbar.decode(gray)
                        decode_calls += 1
                    if not barcodes:
                        # Strategy 3: grayscale + upscale x3 + SHARPEN (unsharp mask)
                        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                        # Upscale x3 with cubic interpolation
                        big = cv2.resize(gray, None, fx=3.0, fy=3.0,
                                         interpolation=cv2.INTER_CUBIC)
                        # Unsharp mask: sharpen to counter fixed-focus laptop cam blur
                        blur = cv2.GaussianBlur(big, (0, 0), 1.0)
                        sharp = cv2.addWeighted(big, 1.5, blur, -0.5, 0)
                        barcodes = pyzbar.decode(sharp)
                        decode_calls += 1
                    if not barcodes:
                        # Strategy 4: Otsu threshold (max contrast) on sharpened upscaled
                        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                        big = cv2.resize(gray, None, fx=3.0, fy=3.0,
                                         interpolation=cv2.INTER_CUBIC)
                        blur = cv2.GaussianBlur(big, (0, 0), 1.0)
                        sharp = cv2.addWeighted(big, 1.5, blur, -0.5, 0)
                        _, thresh = cv2.threshold(
                            sharp, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                        barcodes = pyzbar.decode(thresh)
                        decode_calls += 1
                    if not barcodes:
                        # Strategy 5: adaptive threshold (better for uneven lighting)
                        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                        big = cv2.resize(gray, None, fx=3.0, fy=3.0,
                                         interpolation=cv2.INTER_CUBIC)
                        blur = cv2.GaussianBlur(big, (0, 0), 1.0)
                        sharp = cv2.addWeighted(big, 1.5, blur, -0.5, 0)
                        thresh = cv2.adaptiveThreshold(
                            sharp, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                            cv2.THRESH_BINARY, 31, 5)
                        barcodes = pyzbar.decode(thresh)
                        decode_calls += 1
                except Exception as ex:
                    last_error = repr(ex)
                    _debug(f"decode() raised: {last_error}")

                if barcodes:
                    hits += 1
                    for b in barcodes:
                        data = b.data.decode("utf-8", errors="replace")
                        _debug(f"HIT frame#{frame_count} type={b.type} data={data}")
                        if data:
                            # Draw a green box on the displayed frame for feedback
                            try:
                                # If decoded from an upscaled/thresholded image,
                                # scale rect coords back to original frame.
                                rect = b.rect
                                x, y, rw, rh = rect.left, rect.top, rect.width, rect.height
                                cv2.rectangle(frame, (x, y), (x + rw, y + rh),
                                              (0, 255, 0), 3)
                            except Exception:
                                pass
                            self.barcode_detected.emit(data)

                # Periodic status log so we know the loop is alive
                if frame_count % 60 == 0:
                    _debug(f"alive: frames={frame_count} decode_calls={decode_calls} hits={hits}")

                # Convert frame to QImage for display
                try:
                    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    h, w, ch = rgb_frame.shape
                    bytes_per_line = ch * w
                    q_img = QImage(rgb_frame.data, w, h, bytes_per_line,
                                   QImage.Format.Format_RGB888)
                    self.frame_ready.emit(q_img.copy())
                except Exception:
                    pass

        except Exception as e:
            _debug(f"RUN ERROR: {e}")
            self.error_occurred.emit(f"Camera error: {e}")
        finally:
            if self._cap:
                try:
                    self._cap.release()
                except Exception:
                    pass
            self._running = False
            _debug("thread stopped")

    def stop(self):
        self._running = False
        self.wait(2000)  # Wait up to 2 seconds


class BarcodeScannerDialog(QDialog):
    """Dialog that opens the camera and scans for barcodes.

    Args:
        parent: Parent widget
        business_id: Business ID for product lookup
        auto_accept: If True, immediately accept and close on barcode detection (cashier mode)
        continuous: If True, keep dialog open after detection for multiple scans (cashier mode)
    """

    # Signal emitted when a barcode is detected in continuous mode
    barcode_added = pyqtSignal(str)

    def __init__(self, parent=None, business_id=0, auto_accept=False, continuous=False):
        super().__init__(parent)
        self.business_id = business_id
        self.auto_accept = auto_accept
        self.continuous = continuous
        self.scanned_barcode = None
        self._camera_thread = None
        self._scanned_barcodes = []  # For continuous mode

        self.setWindowTitle("Scan Barcode")
        # In continuous mode, make dialog slightly taller for scan list
        height = 620 if continuous else 560
        self.setFixedSize(560, height)
        self.setStyleSheet(f"background:{CARD_BG};")
        self._build_ui()

    def _build_ui(self):
        lo = QVBoxLayout(self)
        lo.setContentsMargins(20, 20, 20, 20)
        lo.setSpacing(12)

        # Header
        header = QLabel("📷 Scan Barcode")
        header.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        header.setStyleSheet(f"color:{TEXT_PRI};background:transparent;")
        lo.addWidget(header)

        # Camera preview area
        self.preview_frame = QFrame()
        self.preview_frame.setFixedSize(520, 340)
        self.preview_frame.setStyleSheet(
            f"background:#1A1C2A;border:2px dashed {BORDER};border-radius:12px;"
        )
        preview_lo = QVBoxLayout(self.preview_frame)
        preview_lo.setContentsMargins(0, 0, 0, 0)
        preview_lo.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.preview_label = QLabel("Starting camera...")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setStyleSheet(f"color:{TEXT_SEC};background:transparent;font-size:14px;")
        preview_lo.addWidget(self.preview_label)

        lo.addWidget(self.preview_frame, alignment=Qt.AlignmentFlag.AlignCenter)

        # Status label
        self.status_label = QLabel(
            "Point camera at barcode. Hold ~30-50cm back — laptop cams are fixed-focus.\n"
            "Good even lighting helps. Avoid glare on shiny barcodes."
        )
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet(f"color:{TEXT_SEC};background:transparent;font-size:13px;")
        lo.addWidget(self.status_label)

        # Scanned items list (continuous mode only)
        if self.continuous:
            self.scan_count_lbl = QLabel("Scanned: 0 items")
            self.scan_count_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.scan_count_lbl.setStyleSheet(
                f"color:{TEXT_SEC};background:transparent;font-size:12px;font-weight:bold;")
            lo.addWidget(self.scan_count_lbl)

            self.scanned_list = QLabel("")
            self.scanned_list.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.scanned_list.setWordWrap(True)
            self.scanned_list.setStyleSheet(
                f"color:#1D9E75;background:#F0F7F4;border:1px solid #C8E6D9;"
                f"border-radius:8px;padding:8px;font-size:12px;min-height:60px;")
            lo.addWidget(self.scanned_list)

        # Manual entry fallback
        manual_row = QHBoxLayout()
        manual_row.setSpacing(8)
        self.manual_input = QLineEdit()
        self.manual_input.setPlaceholderText("Or type/scan barcode here manually…")
        self.manual_input.setStyleSheet(
            f"QLineEdit{{background:#F5F6FA;border:1px solid {BORDER};"
            f"border-radius:8px;padding:8px 12px;font-size:13px;color:{TEXT_PRI};}}"
        )
        self.manual_input.returnPressed.connect(self._on_manual_enter)
        manual_row.addWidget(self.manual_input)
        lo.addLayout(manual_row)

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cancel_btn.setFixedHeight(38)
        self.cancel_btn.setStyleSheet(
            f"QPushButton{{background:transparent;color:{TEXT_SEC};border:1px solid {BORDER};"
            f"border-radius:8px;padding:0 20px;font-size:13px;}}"
            f"QPushButton:hover{{border-color:#C0C4D0;color:{TEXT_PRI};}}"
        )
        self.cancel_btn.clicked.connect(self._on_cancel)

        self.use_btn = QPushButton("Use Scanned Code")
        self.use_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.use_btn.setFixedHeight(38)
        self.use_btn.setEnabled(False)
        self.use_btn.setStyleSheet(
            f"QPushButton{{background:{ACCENT};color:white;border:none;border-radius:8px;"
            f"padding:0 20px;font-size:13px;}}"
            f"QPushButton:hover{{background:#D03550;}}"
            f"QPushButton:disabled{{background:#CCCCCC;color:#999999;}}"
        )
        self.use_btn.clicked.connect(self._on_use)

        btn_row.addWidget(self.cancel_btn)
        btn_row.addStretch()
        btn_row.addWidget(self.use_btn)
        lo.addLayout(btn_row)

    def showEvent(self, event):
        """Start the camera when the dialog is shown."""
        super().showEvent(event)
        _debug("==== dialog shown, starting camera ====")
        self._start_camera()

    def closeEvent(self, event):
        """Stop the camera when the dialog is closed."""
        _debug("dialog closing")
        self._stop_camera()
        super().closeEvent(event)

    def _start_camera(self):
        """Initialize and start the camera thread."""
        if self._camera_thread is not None:
            return
        try:
            self._start_camera_impl()
        except Exception as e:
            _debug(f"START ERROR: {e}")
            self._on_error(f"Unexpected error: {e}")

    def _start_camera_impl(self):
        """Initialize and start the camera thread (implementation)."""
        try:
            import cv2
            from pyzbar import pyzbar
            _debug(f"cv2={cv2.__version__}, pyzbar import OK (dialog side)")
        except ImportError as e:
            _debug(f"IMPORT FAIL (dialog side): {e}")
            self._on_error(f"Missing library: {e}\n\nPlease install: pip install opencv-python pyzbar")
            return

        # Check if any camera is available
        camera_found = False
        test_cap = None
        try:
            backends = [cv2.CAP_DSHOW, cv2.CAP_ANY]
            if hasattr(cv2, "CAP_MSMF"):
                backends.append(cv2.CAP_MSMF)
            for backend in backends:
                try:
                    test_cap = cv2.VideoCapture(0, backend)
                    if test_cap.isOpened():
                        ret, _ = test_cap.read()
                        if ret:
                            camera_found = True
                            _debug(f"Camera probe OK with backend {backend}")
                            break
                except Exception:
                    pass
                finally:
                    if test_cap:
                        try:
                            test_cap.release()
                        except Exception:
                            pass
                    test_cap = None
        except Exception as ex:
            _debug(f"Camera probe error: {ex}")

        if not camera_found:
            _debug("No camera found in probe")
            self._on_error(
                "No camera found on this device.\n\nMake sure your webcam is "
                "connected, enabled, and not in use by another application."
            )
            return

        self._camera_thread = CameraThread()
        self._camera_thread.frame_ready.connect(self._on_frame_ready)
        self._camera_thread.barcode_detected.connect(self._on_barcode_detected)
        self._camera_thread.error_occurred.connect(self._on_error)
        self._camera_thread.start()

    def _stop_camera(self):
        """Stop and cleanup the camera thread."""
        if self._camera_thread:
            self._camera_thread.stop()
            self._camera_thread = None

    def _on_frame_ready(self, q_image):
        """Update the preview label with the new frame."""
        try:
            pixmap = QPixmap.fromImage(q_image).scaled(
                self.preview_label.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.preview_label.setPixmap(pixmap)
        except Exception:
            pass

    def _on_barcode_detected(self, barcode):
        """Handle detected barcode."""
        # Play beep sound
        _play_beep()

        if self.continuous:
            # Add to scanned list (avoid duplicates in same session)
            if barcode not in self._scanned_barcodes:
                self._scanned_barcodes.append(barcode)
                self.scan_count_lbl.setText(f"Scanned: {len(self._scanned_barcodes)} items")
                self.scanned_list.setText("\n".join(self._scanned_barcodes[-10:]))  # Show last 10
                self.scanned_barcode = barcode  # Keep latest for get_barcode()
                self.status_label.setText(f"✓ Detected: {barcode}")
                self.status_label.setStyleSheet(
                    f"color:#1D9E75;background:transparent;font-size:13px;font-weight:bold;")
                # Emit signal for parent to handle (add to cart, etc.)
                if hasattr(self, "barcode_added"):
                    self.barcode_added.emit(barcode)
                # In continuous mode, keep dialog open — do NOT accept/close
                # Add a brief pause to avoid double-scanning same item
                QTimer.singleShot(500, self._clear_status)

        elif self.auto_accept:
            # Single scan, auto-accept immediately
            self.scanned_barcode = barcode
            self.status_label.setText(f"✓ Detected: {barcode}")
            self.status_label.setStyleSheet(
                f"color:#1D9E75;background:transparent;font-size:13px;font-weight:bold;")
            self._stop_camera()
            self.accept()

        else:
            # Default: wait for user to click "Use Scanned Code"
            if self.scanned_barcode is None:
                self.scanned_barcode = barcode
                self.status_label.setText(f"✓ Detected: {barcode}")
                self.status_label.setStyleSheet(
                    f"color:#1D9E75;background:transparent;font-size:13px;font-weight:bold;")
                self.use_btn.setEnabled(True)

    def _clear_status(self):
        """Reset status label after a brief pause in continuous mode."""
        self.status_label.setText(
            "Point camera at next barcode…\nOr click Cancel when done.")
        self.status_label.setStyleSheet(
            f"color:{TEXT_SEC};background:transparent;font-size:13px;")

    def _on_error(self, error_msg):
        """Handle camera errors."""
        self.preview_label.setText("⚠ Error")
        self.preview_label.setStyleSheet(f"color:#D03550;background:transparent;font-size:14px;")
        self.status_label.setText(error_msg)
        self.status_label.setStyleSheet(f"color:#D03550;background:transparent;font-size:12px;")

    def _on_manual_enter(self):
        """Use the barcode typed into the manual field."""
        text = self.manual_input.text().strip()
        if text:
            self.scanned_barcode = text
            self.status_label.setText(f"✓ Entered: {text}")
            self.status_label.setStyleSheet(
                f"color:#1D9E75;background:transparent;font-size:13px;font-weight:bold;")
            self.use_btn.setEnabled(True)

    def _on_cancel(self):
        """Cancel and close the dialog."""
        self._stop_camera()
        self.reject()

    def _on_use(self):
        """Accept the scanned barcode."""
        self._stop_camera()
        self.accept()

    def get_barcode(self):
        """Return the scanned barcode value."""
        return self.scanned_barcode
