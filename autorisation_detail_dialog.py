from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
                             QTabWidget, QWidget, QFormLayout, QLineEdit, QDateEdit, 
                             QMessageBox, QGroupBox, QDoubleSpinBox, QTextEdit)
from PyQt6.QtCore import Qt, QDate
from sqlalchemy.orm import sessionmaker
from models import engine, Permit
from tab_payment import PaymentTab
from tab_execution import ExecutionTab
from tab_timber import TimberTab

Session = sessionmaker(bind=engine)

class AutorisationDetailDialog(QDialog):
    def __init__(self, permit_id, parent=None):
        super().__init__(parent)
        self.permit_id = permit_id
        self.setWindowTitle("تفاصيل المقرر")
        self.resize(700, 500)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        
        self.init_ui()
        self.load_data()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Header
        header_layout = QHBoxLayout()
        
        self.lbl_title = QLabel("مقرر رقم: ...")
        self.lbl_title.setStyleSheet("font-size: 18px; font-weight: bold;")
        
        self.lbl_date = QLabel("تاريخ: ...")
        self.lbl_date.setStyleSheet("color: gray;")
        
        header_info = QVBoxLayout()
        header_info.addWidget(self.lbl_title)
        header_info.addWidget(self.lbl_date)
        
        header_layout.addLayout(header_info)
        header_layout.addStretch()
        
        btn_delete = QPushButton("حذف المقرر")
        btn_delete.setStyleSheet("background-color: #dc3545; color: white; border-radius: 4px; padding: 5px 10px;")
        btn_delete.clicked.connect(self.delete_autorisation)
        header_layout.addWidget(btn_delete)
        
        layout.addLayout(header_layout)
        layout.addSpacing(10)
        
        # Tabs
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        
        # 1. Details Tab
        self.tab_details = QWidget()
        self.setup_details_tab()
        self.tabs.addTab(self.tab_details, "تفاصيل المقرر")
        
        # 2. Payment Tab
        self.tab_payment = QWidget()
        self.setup_payment_tab()
        self.tabs.addTab(self.tab_payment, "الدفع")
        
        # 3. Execution Tab
        self.tab_execution = QWidget()
        self.setup_execution_tab()
        self.tabs.addTab(self.tab_execution, "الاستغلال")
        
        # 4. Timbertrack Tab
        self.tab_timber = QWidget()
        self.setup_timber_tab()
        self.tabs.addTab(self.tab_timber, "تتبع الخشب")

    def setup_details_tab(self):
        layout = QVBoxLayout(self.tab_details)
        
        group = QGroupBox("معلومات عامة")
        form = QFormLayout()
        
        self.det_number = QLineEdit(); self.det_number.setReadOnly(True)
        self.det_date = QLineEdit(); self.det_date.setReadOnly(True)
        self.det_applicant = QLineEdit(); self.det_applicant.setReadOnly(True)
        self.det_enum_ref = QLineEdit(); self.det_enum_ref.setReadOnly(True)
        self.det_amount = QLineEdit(); self.det_amount.setReadOnly(True)
        
        form.addRow("رقم المقرر:", self.det_number)
        form.addRow("تاريخ المقرر:", self.det_date)
        form.addRow("مقدم الطلب:", self.det_applicant)
        form.addRow("رقم محضر التعداد:", self.det_enum_ref)
        form.addRow("المبلغ (د.ج):", self.det_amount)
        
        group.setLayout(form)
        layout.addWidget(group)
        layout.addStretch()

    def setup_payment_tab(self):
        layout = QVBoxLayout(self.tab_payment)
        self.payment_tab_widget = PaymentTab(self.permit_id)
        layout.addWidget(self.payment_tab_widget)

    def setup_execution_tab(self):
        layout = QVBoxLayout(self.tab_execution)
        self.execution_tab_widget = ExecutionTab(self.permit_id)
        layout.addWidget(self.execution_tab_widget)

    def setup_timber_tab(self):
        layout = QVBoxLayout(self.tab_timber)
        self.timber_tab_widget = TimberTab(self.permit_id)
        layout.addWidget(self.timber_tab_widget)

    def load_data(self):
        session = Session()
        try:
            permit = session.query(Permit).get(self.permit_id)
            if not permit:
                self.close()
                return
            
            # Header
            self.lbl_title.setText(f"مقرر رقم: {permit.decision_number}")
            self.lbl_date.setText(f"تاريخ: {permit.decision_date}")
            
            # Details
            self.det_number.setText(permit.decision_number)
            self.det_date.setText(str(permit.decision_date))
            self.det_applicant.setText(permit.applicant_name)
            self.det_enum_ref.setText(permit.enumeration_number)
            self.det_amount.setText(f"{permit.amount:,.2f}")
            
        finally:
            session.close()

    def delete_autorisation(self):
        msg = QMessageBox()
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setWindowTitle("تأكيد الحذف")
        msg.setText("هل أنت متأكد تمامًا؟")
        msg.setInformativeText("سيؤدي هذا إلى حذف المقرر وإعادة حالة الطلب إلى 'انتظار القرار'.")
        msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel)
        msg.setDefaultButton(QMessageBox.StandardButton.Cancel)
        
        if msg.exec() == QMessageBox.StandardButton.Yes:
            session = Session()
            try:
                permit = session.query(Permit).get(self.permit_id)
                # Reset fields
                permit.status = "AwaitingDecision"
                permit.decision_number = None
                permit.decision_date = None
                permit.amount = 0.0
                permit.payment_date = None
                permit.receipt_number = None
                permit.execution_start_date = None
                permit.execution_end_date = None
                
                session.commit()
                QMessageBox.information(self, "نجاح", "تم حذف المقرر بنجاح.")
                self.accept() # Close dialog
            except Exception as e:
                QMessageBox.critical(self, "خطأ", str(e))
            finally:
                session.close()
