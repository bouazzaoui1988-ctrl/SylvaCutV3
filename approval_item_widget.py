from PyQt6.QtWidgets import QGroupBox, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QCheckBox, QFrame, QLineEdit, QDateEdit, QWidget
from PyQt6.QtCore import Qt, QDate

class ApprovalItemWidget(QGroupBox):
    def __init__(self, approval_data, parent=None):
        super().__init__(parent)
        self.approval_id = approval_data.get('id')
        self.service_name = approval_data.get('service_name', '')
        self.status = approval_data.get('status', 'Pending')
        self.setTitle(f"{self.service_name}")
        
        self.layout = QVBoxLayout(self)
        
        # Header
        header_layout = QHBoxLayout()
        status_label = QLabel(f"الرأي: {self.status}")
        if self.status == 'Approved':
            status_label.setStyleSheet("color: green; font-weight: bold;")
        elif self.status == 'Rejected':
            status_label.setStyleSheet("color: red; font-weight: bold;")
        
        self.btn_delete = QPushButton("حذف")
        self.btn_delete.setStyleSheet("color: red;")
        self.btn_delete.setFixedWidth(60)
        
        header_layout.addWidget(status_label)
        header_layout.addStretch()
        header_layout.addWidget(self.btn_delete)
        self.layout.addLayout(header_layout)
        
        # Direct Approval Checkbox
        self.cb_direct = QCheckBox("موافقة مباشرة")
        self.cb_direct.setChecked(approval_data.get('direct_approval', False))
        self.cb_direct.toggled.connect(self.toggle_correspondences)
        self.layout.addWidget(self.cb_direct)
        
        # Correspondences Section
        self.correspondence_frame = QFrame()
        c_layout = QVBoxLayout(self.correspondence_frame)
        c_layout.setContentsMargins(0, 0, 0, 0)
        
        c_layout.addWidget(QLabel("المراسلات:"))
        
        # List of existing correspondences
        self.corr_list_layout = QVBoxLayout()
        c_layout.addLayout(self.corr_list_layout)
        
        # Add new correspondence inputs
        new_corr_layout = QHBoxLayout()
        self.new_corr_num = QLineEdit(); self.new_corr_num.setPlaceholderText("رقم المراسلة")
        self.new_corr_date = QDateEdit(QDate.currentDate()); self.new_corr_date.setCalendarPopup(True)
        self.new_corr_signer = QLineEdit(); self.new_corr_signer.setPlaceholderText("وظيفة الموقع")
        btn_add_corr = QPushButton("+")
        btn_add_corr.clicked.connect(self.add_correspondence_ui)
        
        new_corr_layout.addWidget(self.new_corr_num)
        new_corr_layout.addWidget(self.new_corr_date)
        new_corr_layout.addWidget(self.new_corr_signer)
        new_corr_layout.addWidget(btn_add_corr)
        c_layout.addLayout(new_corr_layout)
        
        self.layout.addWidget(self.correspondence_frame)
        
        # Load initial correspondences
        self.correspondences_data = []
        for c in approval_data.get('correspondences', []):
            self.add_correspondence_item(c)
            
        self.toggle_correspondences(self.cb_direct.isChecked())

    def toggle_correspondences(self, checked):
        self.correspondence_frame.setEnabled(not checked)

    def add_correspondence_ui(self):
        if not self.new_corr_num.text(): return
        data = {
            'number': self.new_corr_num.text(),
            'date': self.new_corr_date.date().toPyDate(),
            'signer_function': self.new_corr_signer.text()
        }
        self.add_correspondence_item(data)
        self.new_corr_num.clear()
        self.new_corr_signer.clear()

    def add_correspondence_item(self, data):
        self.correspondences_data.append(data)
        
        item_widget = QWidget()
        l = QHBoxLayout(item_widget)
        l.setContentsMargins(0, 0, 0, 0)
        
        info = f"رقم: {data['number']} | تاريخ: {data['date']} | الموقع: {data['signer_function']}"
        l.addWidget(QLabel(info))
        
        btn_del = QPushButton("x")
        btn_del.setFixedWidth(30)
        btn_del.clicked.connect(lambda: self.remove_correspondence_item(item_widget, data))
        l.addWidget(btn_del)
        
        self.corr_list_layout.addWidget(item_widget)

    def remove_correspondence_item(self, widget, data):
        if data in self.correspondences_data:
            self.correspondences_data.remove(data)
        widget.deleteLater()

    def get_data(self):
        return {
            'id': self.approval_id,
            'service_name': self.service_name,
            'status': self.status,
            'direct_approval': self.cb_direct.isChecked(),
            'correspondences': self.correspondences_data
        }
