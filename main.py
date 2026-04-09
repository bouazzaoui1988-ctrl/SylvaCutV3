import sys
import init_db
import time
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget,
                             QHBoxLayout, QListWidget, QStackedWidget,
                             QVBoxLayout, QPushButton, QLabel, QProgressBar)
from PyQt6.QtCore import Qt, QEasingCurve, QPropertyAnimation, QPoint, QParallelAnimationGroup, QThread, pyqtSignal
from setting_page import SettingPage
from demande_page import DemandePage
from decoupage_page import DecoupagePage
from enumeration_page import EnumerationPage
from autorisation_page import AutorisationPage
from dashboard_page import DashboardPage
from backup_restore_pages import BackupPage, RestorePage
from report_page import ReportPage

class SplashScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(500, 350)
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Styling
        self.setStyleSheet("""
            QWidget#SplashContainer {
                background-color: #0f172a;
                border-radius: 20px;
                border: 1px solid #334155;
            }
            QLabel {
                color: #f8fafc;
            }
            QProgressBar {
                background-color: #1e293b;
                border-radius: 5px;
                text-align: center;
                color: transparent;
            }
            QProgressBar::chunk {
                background-color: #3b82f6;
                border-radius: 5px;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.container = QWidget()
        self.container.setObjectName("SplashContainer")
        layout.addWidget(self.container)
        
        inner_layout = QVBoxLayout(self.container)
        inner_layout.setContentsMargins(40, 50, 40, 30)
        
        # Logo Area
        logo = QLabel("SylvaCut")
        logo.setStyleSheet("font-size: 48px; font-weight: bold; color: #3b82f6;")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        inner_layout.addWidget(logo)
        
        subtitle = QLabel("نظام إدارة تصاريح قطع الأشجار")
        subtitle.setStyleSheet("font-size: 18px; color: #94a3b8; margin-top: 5px;")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        inner_layout.addWidget(subtitle)
        
        inner_layout.addStretch()
        
        # Status
        self.status_label = QLabel("جاري التحميل...")
        self.status_label.setStyleSheet("font-size: 14px; color: #cbd5e1;")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        inner_layout.addWidget(self.status_label)
        
        inner_layout.addSpacing(10)
        
        # Progress Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(10)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        inner_layout.addWidget(self.progress_bar)
        
        inner_layout.addSpacing(30)
        
        # Credits
        credits = QLabel("Developed by Mr Bouazzaoui Ayyoub \n© 2026 All Rights Reserved")
        credits.setStyleSheet("font-size: 12px; color: #64748b; line-height: 1.5;")
        credits.setAlignment(Qt.AlignmentFlag.AlignCenter)
        inner_layout.addWidget(credits)

    def update_progress(self, value, message=None):
        self.progress_bar.setValue(value)
        if message:
            self.status_label.setText(message)
        QApplication.processEvents()

class SlidingStackedWidget(QStackedWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.m_direction = Qt.Orientation.Horizontal
        self.m_speed = 400
        self.m_animationtype = QEasingCurve.Type.OutCubic
        self.m_now = 0
        self.m_next = 0
        self.m_active = False
        self.m_pnow = QPoint(0, 0)

    def setDirection(self, direction):
        self.m_direction = direction

    def setSpeed(self, speed):
        self.m_speed = speed

    def setAnimation(self, animationtype):
        self.m_animationtype = animationtype

    def slideInIdx(self, idx):
        if idx > self.count() - 1:
            idx = idx % self.count()
        elif idx < 0:
            idx = (idx + self.count()) % self.count()
        self.slideInWgt(self.widget(idx))

    def slideInWgt(self, newwidget):
        if self.m_active:
            return

        self.m_active = True
        _now = self.currentIndex()
        _next = self.indexOf(newwidget)

        if _now == _next:
            self.m_active = False
            return

        offsetx, offsety = self.frameRect().width(), self.frameRect().height()
        self.widget(_next).setGeometry(self.frameRect())

        if self.m_direction == Qt.Orientation.Vertical:
            if _now < _next:
                offsetx, offsety = 0, -offsety
            else:
                offsetx, offsety = 0, offsety
        else:
            if _now < _next:
                offsetx, offsety = -offsetx, 0
            else:
                offsetx, offsety = offsetx, 0

        pnext = self.widget(_next).pos()
        pnow = self.widget(_now).pos()
        self.m_pnow = pnow

        self.widget(_next).move(pnext.x() - offsetx, pnext.y() - offsety)
        self.widget(_next).show()
        self.widget(_next).raise_()

        self.anim_group = QParallelAnimationGroup(self)

        anim_now = QPropertyAnimation(self.widget(_now), b"pos")
        anim_now.setDuration(self.m_speed)
        anim_now.setEasingCurve(self.m_animationtype)
        anim_now.setStartValue(QPoint(pnow.x(), pnow.y()))
        anim_now.setEndValue(QPoint(pnow.x() + offsetx, pnow.y() + offsety))

        anim_next = QPropertyAnimation(self.widget(_next), b"pos")
        anim_next.setDuration(self.m_speed)
        anim_next.setEasingCurve(self.m_animationtype)
        anim_next.setStartValue(QPoint(pnext.x() - offsetx, pnext.y() - offsety))
        anim_next.setEndValue(QPoint(pnext.x(), pnext.y()))

        self.anim_group.addAnimation(anim_now)
        self.anim_group.addAnimation(anim_next)
        self.anim_group.finished.connect(self.animationDoneSlot)
        self.anim_group.start()
        self.m_next = _next
        self.m_now = _now

    def animationDoneSlot(self):
        self.setCurrentIndex(self.m_next)
        self.widget(self.m_now).hide()
        self.widget(self.m_now).move(self.m_pnow)
        self.m_active = False

class InitWorker(QThread):
    progress = pyqtSignal(int, str)
    finished = pyqtSignal()

    def run(self):
        self.progress.emit(10, "جاري التحقق من قاعدة البيانات...")
        try:
            # Run database initialization
            init_db.main()
        except SystemExit:
            pass # Handle sys.exit() calls within init_db gracefully
        except Exception as e:
            print(f"Initialization Error: {e}")
            
        self.progress.emit(50, "تحميل واجهة المستخدم...")
        time.sleep(0.5) # Simulate loading time
        self.progress.emit(80, "تهيئة الصفحات...")
        self.finished.emit()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SylvaCut - إدارة تصاريح قطع الأشجار")
        # Set a sensible minimum size instead of forcing geometry
        self.setMinimumSize(1100, 700)

        # Main container widget
        main_widget = QWidget()
        self.setCentralWidget(main_widget)

        # Horizontal layout: Sidebar | Content
        layout = QHBoxLayout(main_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # --- Sidebar Container ---
        self.sidebar_container = QWidget()
        self.sidebar_container.setObjectName("sidebar_container")
        self.sidebar_container.setFixedWidth(200)
        
        sidebar_layout = QVBoxLayout(self.sidebar_container)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)

        # --- Header (Toggle + Logo) ---
        header_widget = QWidget()
        header_widget.setFixedHeight(60)
        header_layout = QHBoxLayout(header_widget)
        header_layout.setContentsMargins(10, 10, 10, 10)
        
        self.toggle_btn = QPushButton("☰")
        self.toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_btn.setObjectName("sidebar_toggle")
        self.toggle_btn.setFixedSize(30, 30)
        self.toggle_btn.clicked.connect(self.toggle_sidebar)
        
        self.logo_label = QLabel("SylvaCut")
        self.logo_label.setObjectName("sidebar_logo")
        self.logo_label.setStyleSheet("font-size: 18px; font-weight: bold; margin-right: 10px;")
        
        header_layout.addWidget(self.toggle_btn)
        header_layout.addWidget(self.logo_label)
        header_layout.addStretch()
        
        sidebar_layout.addWidget(header_widget)

        # --- Sidebar List ---
        self.sidebar = QListWidget()
        self.sidebar.setObjectName("sidebar_list")
        self.sidebar.setFrameShape(QListWidget.Shape.NoFrame)
        self.sidebar.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.sidebar.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        # Items with Emojis as Icons (RTL friendly: Icon first in string appears on Right)
        self.menu_items = [
            "📊   لوحة القيادة",
            "📄   الطلبات",
            "📝   التعداد",
            "✅   التراخيص",
            "📊   التقارير",
            "♻️   استعادة",
            "💾   نسخ احتياطي",
            "🗺️   التقسيم الإداري",
            "⚙️   الإعدادات"
        ]
        self.sidebar.addItems(self.menu_items)
        self.sidebar.currentRowChanged.connect(self.display_page)
        
        sidebar_layout.addWidget(self.sidebar)

        # Content Area (Stacked Widget)
        self.content_area = SlidingStackedWidget()
        
        # Create and add pages corresponding to sidebar items
        self.content_area.addWidget(DashboardPage())
        self.content_area.addWidget(DemandePage())
        self.content_area.addWidget(EnumerationPage())
        self.content_area.addWidget(AutorisationPage())
        self.content_area.addWidget(ReportPage())
        self.content_area.addWidget(RestorePage())
        self.content_area.addWidget(BackupPage())
        self.content_area.addWidget(DecoupagePage())
        self.content_area.addWidget(SettingPage())

        # Add widgets to layout
        layout.addWidget(self.sidebar_container)
        layout.addWidget(self.content_area)

        # Set initial selection
        self.sidebar.setCurrentRow(0)

    def toggle_sidebar(self):
        width = self.sidebar_container.width()
        
        if width > 60:
            new_width = 60
            self.logo_label.hide()
        else:
            new_width = 200
            self.logo_label.show()
        
        # Animate width
        self.anim = QPropertyAnimation(self.sidebar_container, b"minimumWidth")
        self.anim.setDuration(250)
        self.anim.setStartValue(width)
        self.anim.setEndValue(new_width)
        self.anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
        
        self.anim_max = QPropertyAnimation(self.sidebar_container, b"maximumWidth")
        self.anim_max.setDuration(250)
        self.anim_max.setStartValue(width)
        self.anim_max.setEndValue(new_width)
        self.anim_max.setEasingCurve(QEasingCurve.Type.InOutQuad)
        
        self.anim_group = QParallelAnimationGroup()
        self.anim_group.addAnimation(self.anim)
        self.anim_group.addAnimation(self.anim_max)
        self.anim_group.start()

    def display_page(self, index):
        self.content_area.slideInIdx(index)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)  # For Arabic RTL
    
    # Show Splash Screen
    splash = SplashScreen()
    splash.show()
    
    # Move initialization to a background thread to keep Splash Screen responsive
    worker = InitWorker()
    
    def on_init_finished():
        splash.update_progress(100, "اكتمل!")
        global window
        window = MainWindow()
        window.showMaximized()
        splash.close()

    worker.progress.connect(splash.update_progress)
    worker.finished.connect(on_init_finished)
    worker.start()
    
    sys.exit(app.exec())