from PyQt6.QtWidgets import QWidget, QVBoxLayout, QFormLayout, QLineEdit

class OverviewTab(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        
        self.ov_applicant = QLineEdit(); self.ov_applicant.setReadOnly(True)
        self.ov_circonscription = QLineEdit(); self.ov_circonscription.setReadOnly(True)
        self.ov_commune = QLineEdit(); self.ov_commune.setReadOnly(True)
        self.ov_subject = QLineEdit(); self.ov_subject.setReadOnly(True)
        self.ov_date = QLineEdit(); self.ov_date.setReadOnly(True)
        
        form_layout.addRow("مقدم الطلب:", self.ov_applicant)
        form_layout.addRow("المقاطعة:", self.ov_circonscription)
        form_layout.addRow("البلدية:", self.ov_commune)
        form_layout.addRow("الموضوع:", self.ov_subject)
        form_layout.addRow("تاريخ الطلب:", self.ov_date)
        
        layout.addLayout(form_layout)
        layout.addStretch()

    def update_data(self, permit):
        if not permit: return
        self.ov_applicant.setText(permit.applicant_name)
        self.ov_circonscription.setText(permit.circonscription)
        self.ov_commune.setText(permit.commune)
        self.ov_subject.setText(permit.subject_type)
        self.ov_date.setText(str(permit.submission_date))