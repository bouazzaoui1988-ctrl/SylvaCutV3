from PyQt6.QtWidgets import QDialog, QVBoxLayout, QGridLayout, QLabel, QLineEdit, QDateEdit, QCheckBox, QComboBox, QHBoxLayout, QPushButton, QMessageBox
from PyQt6.QtCore import Qt, QDate
from sqlalchemy.orm import sessionmaker
from models import engine, Permit, Circonscription, Commune, PermitApproval

Session = sessionmaker(bind=engine)

class AddPermitDialog(QDialog):
    def __init__(self, parent=None, permit_id=None):
        super().__init__(parent)
        self.permit_id = permit_id
        self.setWindowTitle("تعديل طلب" if permit_id else "طلب قطع أشجار جديد")
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.resize(700, 300)

        layout = QVBoxLayout(self)

        self.applicant_input = QLineEdit()
        self.dispatch_number_input = QLineEdit()
        self.n_tel_input = QLineEdit()
        self.n_tel_input.setInputMask("9999 99 99 99")
        self.n_tel_input.setPlaceholderText("0XXX XX XX XX")
        
        self.submission_date_input = QDateEdit(QDate.currentDate())
        self.submission_date_input.setCalendarPopup(True)
        
        self.is_institution_input = QCheckBox("هل مقدم الطلب مؤسسة؟")
        
        self.circonscription_input = QComboBox()
        self.load_circonscriptions()
        self.circonscription_input.currentTextChanged.connect(self.update_communes)
        
        self.commune_input = QComboBox()
        self.update_communes(self.circonscription_input.currentText())
        
        self.subject_type_input = QLineEdit()

        grid_layout = QGridLayout()
        grid_layout.setSpacing(15)

        # Row 0
        grid_layout.addWidget(QLabel("اسم المتقدم:"), 0, 0); grid_layout.addWidget(self.applicant_input, 0, 1)
        grid_layout.addWidget(QLabel("رقم الارسال:"), 0, 2); grid_layout.addWidget(self.dispatch_number_input, 0, 3)
        
        # Row 1
        grid_layout.addWidget(QLabel("رقم الهاتف:"), 1, 0); grid_layout.addWidget(self.n_tel_input, 1, 1)
        grid_layout.addWidget(QLabel("تاريخ الطلب:"), 1, 2); grid_layout.addWidget(self.submission_date_input, 1, 3)
        
        # Row 2
        grid_layout.addWidget(QLabel("المقاطعة:"), 2, 0); grid_layout.addWidget(self.circonscription_input, 2, 1)
        grid_layout.addWidget(QLabel("البلدية:"), 2, 2); grid_layout.addWidget(self.commune_input, 2, 3)
        
        # Row 3
        grid_layout.addWidget(QLabel("الموضوع:"), 3, 0); grid_layout.addWidget(self.subject_type_input, 3, 1)
        grid_layout.addWidget(self.is_institution_input, 3, 2, 1, 2)

        layout.addLayout(grid_layout)

        btn_layout = QHBoxLayout()
        save_btn = QPushButton("حفظ")
        save_btn.clicked.connect(self.save_permit)
        cancel_btn = QPushButton("إلغاء")
        cancel_btn.clicked.connect(self.reject)

        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

        if self.permit_id:
            self.load_permit_data()

    def load_circonscriptions(self):
        session = Session()
        try:
            circonscriptions = session.query(Circonscription).all()
            self.circonscription_input.addItems([c.name for c in circonscriptions])
        except Exception as e:
            print(f"Error loading circonscriptions: {e}")
        finally:
            session.close()

    def update_communes(self, circonscription_name):
        self.commune_input.clear()
        if not circonscription_name:
            return
        session = Session()
        try:
            communes = session.query(Commune).join(Circonscription).filter(Circonscription.name == circonscription_name).all()
            self.commune_input.addItems([c.name_ar if c.name_ar else c.name for c in communes])
        except Exception as e:
            print(f"Error loading communes: {e}")
        finally:
            session.close()

    def load_permit_data(self):
        session = Session()
        try:
            permit = session.query(Permit).get(self.permit_id)
            if permit:
                self.applicant_input.setText(permit.applicant_name)
                self.dispatch_number_input.setText(permit.dispatch_number)
                self.n_tel_input.setText(permit.n_tel)
                self.submission_date_input.setDate(permit.submission_date)
                self.is_institution_input.setChecked(permit.is_institution)
                self.circonscription_input.setCurrentText(permit.circonscription)
                self.commune_input.setCurrentText(permit.commune)
                self.subject_type_input.setText(permit.subject_type)
        finally:
            session.close()

    def save_permit(self):
        if not self.applicant_input.text().strip():
            QMessageBox.warning(self, "تنبيه", "يرجى إدخال اسم المتقدم.")
            return

        if not self.n_tel_input.hasAcceptableInput():
            QMessageBox.warning(self, "تنبيه", "يرجى إدخال رقم الهاتف بشكل صحيح وكامل.")
            return

        session = Session()
        try:
            if self.permit_id:
                permit = session.query(Permit).get(self.permit_id)
                if permit:
                    permit.applicant_name = self.applicant_input.text()
                    permit.dispatch_number = self.dispatch_number_input.text()
                    permit.n_tel = self.n_tel_input.text()
                    permit.submission_date = self.submission_date_input.date().toPyDate()
                    permit.is_institution = self.is_institution_input.isChecked()
                    permit.circonscription = self.circonscription_input.currentText()
                    permit.commune = self.commune_input.currentText()
                    permit.subject_type = self.subject_type_input.text()
            else:
                new_permit = Permit(
                    applicant_name=self.applicant_input.text(),
                    dispatch_number=self.dispatch_number_input.text(),
                    n_tel=self.n_tel_input.text(),
                    submission_date=self.submission_date_input.date().toPyDate(),
                    is_institution=self.is_institution_input.isChecked(),
                    circonscription=self.circonscription_input.currentText(),
                    commune=self.commune_input.currentText(),
                    subject_type=self.subject_type_input.text(),
                    status="Pending"
                )
                session.add(new_permit)
                session.flush() # Get ID
                
                # Add default approvals
                default_services = ["APC", "Service Agricole", "Travaux Publics"]
                for service in default_services:
                    approval = PermitApproval(permit_id=new_permit.id, service_name=service, status="Pending")
                    session.add(approval)
            
            session.commit()
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"حدث خطأ أثناء الحفظ: {e}")
        finally:
            session.close()
