from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QFrame, QGridLayout)
from PyQt6.QtCore import Qt, QTimer
from sqlalchemy.orm import sessionmaker
from models import engine, Permit

Session = sessionmaker(bind=engine)

class StatCard(QFrame):
    def __init__(self, title, value, color, icon="📊"):
        super().__init__()
        self.setFrameShape(QFrame.Shape.StyledPanel)
        # Inline style for specific card colors, base style handled by theme
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {color};
                border-radius: 15px;
            }}
            QLabel {{
                background-color: transparent;
                color: white;
                border: none;
            }}
        """)
        self.setFixedHeight(120)
        layout = QVBoxLayout(self)
        
        lbl_title = QLabel(f"{icon} {title}")
        lbl_title.setStyleSheet("font-size: 16px; font-weight: bold; opacity: 0.9;")
        lbl_title.setAlignment(Qt.AlignmentFlag.AlignLeft)
        
        self.lbl_value = QLabel(str(value))
        self.lbl_value.setStyleSheet("font-size: 36px; font-weight: bold;")
        self.lbl_value.setAlignment(Qt.AlignmentFlag.AlignRight)
        
        layout.addWidget(lbl_title)
        layout.addWidget(self.lbl_value)

    def set_value(self, value):
        self.lbl_value.setText(str(value))

class DashboardPage(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        QTimer.singleShot(100, self.load_stats)

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        title = QLabel("لوحة القيادة (Dashboard)")
        title.setStyleSheet("font-size: 24px; font-weight: bold; margin-bottom: 20px;")
        layout.addWidget(title)
        
        grid = QGridLayout()
        grid.setSpacing(20)
        
        self.card_total = StatCard("إجمالي الطلبات", 0, "#3498db", "📂") # Blue
        self.card_pending = StatCard("في الانتظار", 0, "#f39c12", "⏳") # Orange
        self.card_active = StatCard("قيد المعالجة", 0, "#9b59b6", "⚙️") # Purple
        self.card_rejected = StatCard("مرفوضة", 0, "#e74c3c", "❌") # Red
        
        grid.addWidget(self.card_total, 0, 0)
        grid.addWidget(self.card_pending, 0, 1)
        grid.addWidget(self.card_active, 1, 0)
        grid.addWidget(self.card_rejected, 1, 1)
        
        layout.addLayout(grid)
        layout.addStretch()

    def load_stats(self):
        with Session() as session:
            total = session.query(Permit).count()
            pending = session.query(Permit).filter(Permit.status == 'Pending').count()
            rejected = session.query(Permit).filter(Permit.status == 'Rejected').count()
            active = total - pending - rejected
            
            self.card_total.set_value(total)
            self.card_pending.set_value(pending)
            self.card_active.set_value(active)
            self.card_rejected.set_value(rejected)