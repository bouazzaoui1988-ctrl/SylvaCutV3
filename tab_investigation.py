from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QGroupBox, QRadioButton, 
                             QButtonGroup, QLabel, QTextEdit, QPushButton, QMessageBox)
from sqlalchemy.orm import sessionmaker
from models import engine, Permit

Session = sessionmaker(bind=engine)

class InvestigationTab(QWidget):
    def __init__(self, permit_id, refresh_callback):
        super().__init__()
        self.permit_id = permit_id
        self.refresh_callback = refresh_callback
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        group = QGroupBox("تسجيل نتيجة التحقيق")
        g_layout = QVBoxLayout()
        
        self.inv_positive = QRadioButton("إيجابي (بدء المعاينة و التعداد)")
        self.inv_positive.setStyleSheet("color: green; font-weight: bold;")
        self.inv_negative = QRadioButton("سلبي (رفض الطلب)")
        self.inv_negative.setStyleSheet("color: red; font-weight: bold;")
        self.inv_group = QButtonGroup()
        self.inv_group.addButton(self.inv_positive)
        self.inv_group.addButton(self.inv_negative)
        
        g_layout.addWidget(self.inv_positive)
        g_layout.addWidget(self.inv_negative)
        
        g_layout.addWidget(QLabel("سبب الرفض (مطلوب في حالة الرفض):"))
        self.inv_reason = QTextEdit()
        self.inv_reason.setPlaceholderText("اشرح سبب رفض الطلب بعد التحقيق...")
        self.inv_reason.setMaximumHeight(100)
        g_layout.addWidget(self.inv_reason)
        
        group.setLayout(g_layout)
        layout.addWidget(group)
        
        btn_save = QPushButton("حفظ نتيجة التحقيق")
        btn_save.clicked.connect(self.save_investigation)
        layout.addWidget(btn_save)
        layout.addStretch()

    def update_data(self, permit):
        if not permit: return
        if permit.investigation_outcome == "Positive": self.inv_positive.setChecked(True)
        elif permit.investigation_outcome == "Negative": self.inv_negative.setChecked(True)
        self.inv_reason.setText(permit.investigation_reason or "")

    def save_investigation(self):
        with Session() as session:
            permit = session.query(Permit).get(self.permit_id)
            if self.inv_positive.isChecked(): permit.investigation_outcome = "Positive"; permit.status = "Enumeration"
            elif self.inv_negative.isChecked(): permit.investigation_outcome = "Negative"; permit.status = "Rejected"; permit.investigation_reason = self.inv_reason.toPlainText()
            session.commit()
        self.refresh_callback()