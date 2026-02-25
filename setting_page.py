import json
import os
import sys
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QCheckBox, QLabel, 
                             QPushButton, QHBoxLayout, QApplication, QMessageBox)
from PyQt6.QtCore import Qt
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker
from models import (engine, Permit, PermitApproval, PermitApprovalCorrespondence, 
                   Circonscription, Commune, EnumerationSubject, Payment, 
                   ExecutionPermit, FicheNavette, VolumeExploite)

MODERN_DARK_STYLE = """
QWidget {
    background-color: #121212;
    color: #e0e0e0;
    font-family: 'Segoe UI', sans-serif;
    font-size: 14px;
}
QMainWindow {
    background-color: #121212;
}
QListWidget {
    background-color: #1e1e1e;
    border: none;
    outline: none;
}
QListWidget::item {
    color: #b0b0b0;
    padding: 15px;
    border-left: 3px solid transparent;
}
QListWidget::item:selected {
    background-color: #2c2c2c;
    color: #00e5ff;
    border-left: 3px solid #00e5ff;
}
QListWidget::item:hover {
    background-color: #252525;
}
QPushButton {
    background-color: #00e5ff;
    color: #000000;
    border-radius: 5px;
    padding: 8px 15px;
    font-weight: bold;
    border: none;
}
QPushButton:hover {
    background-color: #6effff;
}
QPushButton:pressed {
    background-color: #00b2cc;
}
QLineEdit, QDateEdit, QComboBox, QSpinBox {
    background-color: #2c2c2c;
    border: 1px solid #3e3e3e;
    border-radius: 4px;
    color: #ffffff;
    padding: 5px;
}
QLineEdit:focus, QDateEdit:focus, QComboBox:focus {
    border: 1px solid #00e5ff;
}
QTableWidget {
    background-color: #1e1e1e;
    gridline-color: #333333;
    border: none;
    selection-background-color: #00e5ff;
    selection-color: #000000;
}
QHeaderView::section {
    background-color: #2c2c2c;
    color: #ffffff;
    padding: 8px;
    border: none;
}
/* Sidebar Dark Theme */
QWidget#sidebar_container {
    background-color: #1e1e1e;
    border-left: 1px solid #333;
}
QLabel#sidebar_logo, QPushButton#sidebar_toggle {
    color: #e0e0e0;
    background: transparent;
    border: none;
}
QListWidget#sidebar_list {
    background-color: transparent;
}
QListWidget#sidebar_list::item {
    color: #b0b0b0;
}
QListWidget#sidebar_list::item:selected {
    background-color: #2c2c2c;
    color: #00e5ff;
    border-right: 4px solid #00e5ff;
}
"""

MODERN_LIGHT_STYLE = """
QWidget {
    background-color: #f5f7fa;
    color: #333333;
    font-family: 'Segoe UI', sans-serif;
    font-size: 14px;
}
QListWidget {
    background-color: #ffffff;
    border: none;
    border-right: 1px solid #e0e0e0;
    outline: none;
}
QListWidget::item {
    color: #555555;
    padding: 15px;
    border-left: 3px solid transparent;
}
QListWidget::item:selected {
    background-color: #e3f2fd;
    color: #1976d2;
    border-left: 3px solid #1976d2;
}
QPushButton {
    background-color: #1976d2;
    color: #ffffff;
    border-radius: 5px;
    padding: 8px 15px;
    font-weight: bold;
    border: none;
}
QPushButton:hover {
    background-color: #42a5f5;
}
QLineEdit, QDateEdit, QComboBox, QSpinBox {
    background-color: #ffffff;
    border: 1px solid #cccccc;
    border-radius: 4px;
    color: #333333;
    padding: 5px;
}
QTableWidget {
    background-color: #ffffff;
    gridline-color: #e0e0e0;
    border: 1px solid #e0e0e0;
}
QHeaderView::section {
    background-color: #f5f5f5;
    color: #333333;
    padding: 8px;
    border: none;
}
/* Sidebar Light Theme */
QWidget#sidebar_container {
    background-color: #ffffff;
    border-left: 1px solid #e0e0e0;
}
QLabel#sidebar_logo, QPushButton#sidebar_toggle {
    color: #333333;
    background: transparent;
    border: none;
}
QListWidget#sidebar_list {
    background-color: transparent;
}
QListWidget#sidebar_list::item {
    color: #555555;
}
QListWidget#sidebar_list::item:selected {
    background-color: #e3f2fd;
    color: #1976d2;
    border-right: 4px solid #1976d2;
}
"""

class SettingPage(QWidget):
    def __init__(self):
        super().__init__()
        if getattr(sys, 'frozen', False):
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))
        self.config_path = os.path.join(base_dir, 'config.json')
        self.init_ui()
        self.load_settings()
        self.check_db_connection()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Title
        title = QLabel("الإعدادات")
        title.setStyleSheet("font-size: 20px; font-weight: bold; margin-bottom: 20px;")
        layout.addWidget(title)

        # Dark Mode Toggle
        self.dark_mode_cb = QCheckBox("الوضع الليلي (Dark Mode)")
        self.dark_mode_cb.setStyleSheet("font-size: 14px; margin-bottom: 15px;")
        self.dark_mode_cb.toggled.connect(self.toggle_dark_mode)
        layout.addWidget(self.dark_mode_cb)

        # Reset Database Section
        reset_container = QWidget()
        reset_layout = QHBoxLayout(reset_container)
        reset_layout.setContentsMargins(0, 0, 0, 0)
        
        self.btn_reset = QPushButton("حذف جميع البيانات (Reset)")
        self.btn_reset.setStyleSheet("background-color: #dc3545; color: white; font-weight: bold;")
        self.btn_reset.clicked.connect(self.reset_database)
        
        reset_layout.addWidget(QLabel("إدارة البيانات:"))
        reset_layout.addWidget(self.btn_reset)
        layout.addWidget(reset_container)

        # DB Connection Status Section
        status_container = QWidget()
        status_layout = QHBoxLayout(status_container)
        status_layout.setContentsMargins(0, 0, 0, 0)
        
        self.status_label = QLabel("حالة الاتصال بقاعدة البيانات: جاري التحقق...")
        self.status_label.setStyleSheet("font-size: 14px;")
        
        self.refresh_btn = QPushButton("تحديث")
        self.refresh_btn.setFixedWidth(100)
        self.refresh_btn.clicked.connect(self.check_db_connection)
        
        status_layout.addWidget(self.status_label)
        status_layout.addWidget(self.refresh_btn)
        status_layout.addStretch()
        
        layout.addWidget(status_container)

    def load_settings(self):
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r') as f:
                    self.config = json.load(f)
            except Exception:
                self.config = {}
            
            is_dark = self.config.get('dark_mode', False)
            self.dark_mode_cb.setChecked(is_dark)
            self.apply_theme(is_dark)
        else:
            self.config = {}

    def toggle_dark_mode(self, checked):
        self.config['dark_mode'] = checked
        try:
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=4)
        except Exception as e:
            print(f"Error saving config: {e}")
        
        self.apply_theme(checked)

    def apply_theme(self, is_dark):
        app = QApplication.instance()
        if not app:
            return
            
        if is_dark:
            app.setStyleSheet(MODERN_DARK_STYLE)
        else:
            app.setStyleSheet(MODERN_LIGHT_STYLE)

    def check_db_connection(self):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            self.status_label.setText("حالة الاتصال بقاعدة البيانات: متصل ✅")
            self.status_label.setStyleSheet("font-size: 14px; color: #4CAF50; font-weight: bold;")
        except Exception as e:
            self.status_label.setText("حالة الاتصال بقاعدة البيانات: غير متصل ❌")
            self.status_label.setStyleSheet("font-size: 14px; color: #F44336; font-weight: bold;")
            print(f"DB Error: {e}")

    def reset_database(self):
        reply = QMessageBox.question(self, "تأكيد الحذف", 
                                     "هل أنت متأكد من حذف جميع البيانات؟ لا يمكن التراجع عن هذا الإجراء.",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, 
                                     QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            Session = sessionmaker(bind=engine)
            session = Session()
            try:
                # Delete in reverse order of dependencies
                session.query(VolumeExploite).delete()
                session.query(FicheNavette).delete()
                session.query(ExecutionPermit).delete()
                session.query(Payment).delete()
                session.query(EnumerationSubject).delete()
                session.query(PermitApprovalCorrespondence).delete()
                session.query(PermitApproval).delete()
                session.query(Permit).delete()
                session.query(Commune).delete()
                session.query(Circonscription).delete()
                
                session.commit()
                QMessageBox.information(self, "نجاح", "تم حذف جميع البيانات بنجاح.")
            except Exception as e:
                session.rollback()
                QMessageBox.critical(self, "خطأ", f"فشل الحذف: {str(e)}")
            finally:
                session.close()