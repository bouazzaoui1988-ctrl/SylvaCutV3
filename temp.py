import csv
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTableWidget, QTableWidgetItem, 
                             QHeaderView, QDialog, QFormLayout, QLineEdit, 
                             QDateEdit, QMessageBox, QComboBox, QCheckBox,
                             QFileDialog, QTabWidget, QGroupBox, QTextEdit,
                             QDoubleSpinBox, QRadioButton, QButtonGroup, QSpinBox,
                             QScrollArea, QFrame, QSizePolicy)
from PyQt6.QtGui import QTextDocument, QPageSize, QPageLayout
from PyQt6.QtPrintSupport import QPrinter
from PyQt6.QtCore import Qt, QDate
from sqlalchemy.orm import sessionmaker
from models import engine, Permit, Circonscription, Commune, PermitApproval, EnumerationSubject, PermitApprovalCorrespondence

from add_permit_dialog import AddPermitDialog
from approval_item_widget import ApprovalItemWidget
from demand_detail_dialog import DemandDetailDialog

Session = sessionmaker(bind=engine)

class DemandePage(QWidget):
    def __init__(self):
        
        # Header Info
        self.header_layout = QHBoxLayout()
        self.title_label = QLabel(f"طلب رقم: {permit_id}")
        self.title_label.setStyleSheet("font-size: 18px; font-weight: bold;")
        self.status_label = QLabel("الحالة: تحميل...")
        self.header_layout.addWidget(self.title_label)
        self.header_layout.addStretch()
        self.header_layout.addWidget(self.status_label)
        self.layout.addLayout(self.header_layout)
        
        # Tabs
        self.tabs = QTabWidget()
        self.layout.addWidget(self.tabs)
        
        self.setup_overview_tab()
        self.setup_approvals_tab()
        self.setup_investigation_tab()
        self.setup_enumeration_tab()
        
        self.load_data()

    def setup_overview_tab(self):
        self.tab_overview = QWidget()
        layout = QVBoxLayout(self.tab_overview)
        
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
        self.tabs.addTab(self.tab_overview, "نظرة عامة")

    def setup_approvals_tab(self):
        self.tab_approvals = QWidget()
        layout = QVBoxLayout(self.tab_approvals)

        # Scroll Area for content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.approvals_container = QWidget()
        self.approvals_layout = QVBoxLayout(self.approvals_container)
        scroll.setWidget(self.approvals_container)
        layout.addWidget(scroll)

        # 1. Status Update Card (Start Investigation)
        self.investigation_card = QGroupBox("تحديث حالة الطلب")
        inv_layout = QVBoxLayout()
        inv_layout.addWidget(QLabel("انقر على الزر أدناه لنقل هذا الطلب إلى مرحلة التحقيق."))
        self.btn_start_investigation = QPushButton("بدء التحقيق")
        self.btn_start_investigation.clicked.connect(self.start_investigation)
        inv_layout.addWidget(self.btn_start_investigation)
        self.investigation_card.setLayout(inv_layout)
        self.approvals_layout.addWidget(self.investigation_card)

        # 2. Generate Letter Card (Placeholder)
        letter_card = QGroupBox("إنشاء رسالة إدارية")
        l_layout = QVBoxLayout()
        l_layout.addWidget(QLabel("قم بإنشاء مسودة رسالة رد تلقائيًا لمقدم الطلب."))
        btn_gen_letter = QPushButton("إنشاء رسالة (PDF)")
        # Placeholder function
        btn_gen_letter.clicked.connect(lambda: QMessageBox.information(self, "Info", "Feature coming soon"))
        l_layout.addWidget(btn_gen_letter)
        letter_card.setLayout(l_layout)
        self.approvals_layout.addWidget(letter_card)

        # 3. Add New Approval Form
        add_app_card = QGroupBox("إضافة رأي جديد")
        add_layout = QVBoxLayout()
        
        h_layout = QHBoxLayout()
        self.new_app_service = QComboBox()
        self.new_app_service.setEditable(True)
        self.new_app_service.addItems(["APC", "Service Agricole", "Travaux Publics", "Hydraulique", "Sonelgaz", "Algérie Télécom"])
        self.new_app_service.setPlaceholderText("اختر أو اكتب اسم هيئة...")
        
        self.new_app_status_group = QButtonGroup(self)
        self.rb_approve = QRadioButton("نعم (Approved)")
        self.rb_reject = QRadioButton("لا (Rejected)")
        self.new_app_status_group.addButton(self.rb_approve)
        self.new_app_status_group.addButton(self.rb_reject)
        
        h_layout.addWidget(QLabel("الهيئة:"))
        h_layout.addWidget(self.new_app_service)
        h_layout.addWidget(self.rb_approve)
        h_layout.addWidget(self.rb_reject)
        
        btn_add_app = QPushButton("إضافة الرأي")
        btn_add_app.clicked.connect(self.add_new_approval_ui)
        
        add_layout.addLayout(h_layout)
        add_layout.addWidget(btn_add_app)
        add_app_card.setLayout(add_layout)
        self.approvals_layout.addWidget(add_app_card)

        layout.addWidget(QLabel("------------------------------------------------"))

        # 4. List of Approvals
        self.approvals_list_layout = QVBoxLayout()
        self.approvals_layout.addLayout(self.approvals_list_layout)
        
        self.approvals_layout.addStretch()
        
        # Save Button (Fixed at bottom of tab, outside scroll if desired, but inside layout here)
        btn_save = QPushButton("حفظ كل الموافقات")
        btn_save.setStyleSheet("background-color: #0d6efd; color: white; font-weight: bold; padding: 10px;")
        btn_save.clicked.connect(self.save_approvals)
        layout.addWidget(btn_save)
        
        self.tabs.addTab(self.tab_approvals, "الآراء")
        self.approval_widgets = []

    def add_new_approval_ui(self):
        service = self.new_app_service.currentText()
        if not service or not self.new_app_status_group.checkedButton():
            QMessageBox.warning(self, "تنبيه", "الرجاء اختيار الهيئة والرأي.")
            return
        status = "Approved" if self.rb_approve.isChecked() else "Rejected"
        self.add_approval_widget({'service_name': service, 'status': status, 'direct_approval': False, 'correspondences': []})

    def add_approval_widget(self, data):
        widget = ApprovalItemWidget(data)
        widget.btn_delete.clicked.connect(lambda: self.remove_approval_widget(widget))
        self.approvals_list_layout.addWidget(widget)
        self.approval_widgets.append(widget)

    def remove_approval_widget(self, widget):
        self.approvals_list_layout.removeWidget(widget)
        if widget in self.approval_widgets:
            self.approval_widgets.remove(widget)
        widget.deleteLater()

    def setup_investigation_tab(self):
        self.tab_investigation = QWidget()
        layout = QVBoxLayout(self.tab_investigation)
        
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
        
        self.tabs.addTab(self.tab_investigation, "التحقيق")

    def setup_enumeration_tab(self):
        self.tab_enumeration = QWidget()
        layout = QVBoxLayout(self.tab_enumeration)
        
        # --- Details Form ---
        
        form_layout = QFormLayout()
        self.enum_date = QDateEdit(QDate.currentDate())
        self.enum_date.setCalendarPopup(True)
        self.enum_number = QLineEdit()
        
        self.enum_address = QTextEdit()
        self.enum_address.setMaximumHeight(50)
        self.enum_duration = QLineEdit()
        self.enum_constat = QTextEdit()
        self.enum_constat.setMaximumHeight(80)
        self.enum_agents = QTextEdit()
        self.enum_agents.setMaximumHeight(50)
        
        form_layout.addRow("تاريخ المعاينة:", self.enum_date)
        form_layout.addRow("رقم المحضر:", self.enum_number)
        form_layout.addRow("العنوان:", self.enum_address)
        form_layout.addRow("مدة التدخل:", self.enum_duration)
        form_layout.addRow("محضر المعاينة:", self.enum_constat)
        form_layout.addRow("الأعوان الحاضرون:", self.enum_agents)
        
        layout.addLayout(form_layout)

        # --- Subjects Table ---
        layout.addWidget(QLabel("جدول التعداد:"))
        self.subjects_table = QTableWidget()
        self.subjects_table.setColumnCount(10)
        self.subjects_table.setHorizontalHeaderLabels([
            "الصنف", "القطر (سم)", "الارتفاع (م)", "العدد", 
            "خشب عمل (م³)", "خشب صناعي (م³)", "خشب تدفئة", "أعمدة", "أعمدة ص", ""
        ])
        self.subjects_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.subjects_table.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout.addWidget(self.subjects_table)

        # --- Add Subject Controls ---
        add_layout = QHBoxLayout()
        self.sub_species = QLineEdit(); self.sub_species.setPlaceholderText("الصنف")
        self.sub_diameter = QDoubleSpinBox(); self.sub_diameter.setPrefix("Ø "); self.sub_diameter.setMaximum(200)
        self.sub_height = QDoubleSpinBox(); self.sub_height.setPrefix("H "); self.sub_height.setMaximum(100)
        self.sub_count = QSpinBox(); self.sub_count.setPrefix("N "); self.sub_count.setMaximum(10000)
        
        btn_add_sub = QPushButton("إضافة")
        btn_add_sub.clicked.connect(self.add_subject_row)
        
        add_layout.addWidget(self.sub_species)
        add_layout.addWidget(self.sub_diameter)
        add_layout.addWidget(self.sub_height)
        add_layout.addWidget(self.sub_count)
        add_layout.addWidget(btn_add_sub)
        layout.addLayout(add_layout)
        
        # --- Actions ---
        action_layout = QHBoxLayout()
        btn_save = QPushButton("حفظ المعاينة")
        btn_save.clicked.connect(self.save_enumeration)
        
        btn_print_denombrement = QPushButton("طباعة محضر التعداد (PDF)")
        btn_print_denombrement.setStyleSheet("background-color: #6c757d; color: white;")
        btn_print_denombrement.clicked.connect(self.print_pv_denombrement)

        btn_print_reconnaissance = QPushButton("طباعة محضر المعاينة (PDF)")
        btn_print_reconnaissance.setStyleSheet("background-color: #6c757d; color: white;")
        btn_print_reconnaissance.clicked.connect(self.print_pv_reconnaissance)
        
        action_layout.addWidget(btn_save)
        action_layout.addWidget(btn_print_denombrement)
        action_layout.addWidget(btn_print_reconnaissance)
        layout.addLayout(action_layout)
        
        layout.addStretch()
        
        self.tabs.addTab(self.tab_enumeration, "المعاينة")

    def add_subject_row(self, subject_data=None):
        row = self.subjects_table.rowCount()
        self.subjects_table.insertRow(row)
        
        # Data extraction
        if subject_data:
            species = subject_data.species
            dia = subject_data.diameter
            h = subject_data.height
            count = subject_data.count
            v_bo = subject_data.vol_bo
            v_bi = subject_data.vol_bi
            v_bc = subject_data.vol_bc
            perches = subject_data.perches
            perchettes = subject_data.perchettes
        else:
            species = self.sub_species.text()
            dia = self.sub_diameter.value()
            h = self.sub_height.value()
            count = self.sub_count.value()
            # Simple auto-calc logic (simplified from React)
            radius = (dia / 100) / 2
            vol_total = 3.14159 * (radius ** 2) * h * count
            v_bo = round(vol_total, 4) if dia > 20 else 0
            v_bi = round(vol_total, 4) if 0 < dia <= 20 else 0
            v_bc = 0
            perches = 0
            perchettes = 0

        self.subjects_table.setItem(row, 0, QTableWidgetItem(species))
        self.subjects_table.setItem(row, 1, QTableWidgetItem(str(dia)))
        self.subjects_table.setItem(row, 2, QTableWidgetItem(str(h)))
        self.subjects_table.setItem(row, 3, QTableWidgetItem(str(count)))
        self.subjects_table.setItem(row, 4, QTableWidgetItem(str(v_bo)))
        self.subjects_table.setItem(row, 5, QTableWidgetItem(str(v_bi)))
        self.subjects_table.setItem(row, 6, QTableWidgetItem(str(v_bc)))
        self.subjects_table.setItem(row, 7, QTableWidgetItem(str(perches)))
        self.subjects_table.setItem(row, 8, QTableWidgetItem(str(perchettes)))
        
        btn_del = QPushButton("X")
        btn_del.setStyleSheet("color: red; font-weight: bold;")
        btn_del.clicked.connect(lambda: self.subjects_table.removeRow(row))
        self.subjects_table.setCellWidget(row, 9, btn_del)

    def load_data(self):
        session = Session()
        try:
            permit = session.query(Permit).get(self.permit_id)
            if not permit: return
            
            # Header
            self.status_label.setText(f"الحالة: {permit.status}")
            
            # Overview
            self.ov_applicant.setText(permit.applicant_name)
            self.ov_circonscription.setText(permit.circonscription)
            self.ov_commune.setText(permit.commune)
            self.ov_subject.setText(permit.subject_type)
            self.ov_date.setText(str(permit.submission_date))
            
            # Show/Hide Start Investigation button
            if permit.status == 'Pending':
                self.investigation_card.setVisible(True)
            else:
                self.investigation_card.setVisible(False)

            # Approvals
            # Clear existing widgets
            for w in self.approval_widgets:
                self.approvals_list_layout.removeWidget(w)
                w.deleteLater()
            self.approval_widgets = []

            for app in permit.approvals:
                # Prepare data dict
                corrs = []
                for c in app.correspondences:
                    corrs.append({
                        'number': c.number,
                        'date': c.date,
                        'signer_function': c.signer_function
                    })
                
                data = {
                    'id': app.id,
                    'service_name': app.service_name,
                    'status': app.status,
                    'direct_approval': app.direct_approval,
                    'correspondences': corrs
                }
                self.add_approval_widget(data)
            
            # Investigation
            if permit.investigation_outcome == "Positive":
                self.inv_positive.setChecked(True)
            elif permit.investigation_outcome == "Negative":
                self.inv_negative.setChecked(True)
            self.inv_reason.setText(permit.investigation_reason or "")
            
            # Enumeration
            if permit.enumeration_date:
                self.enum_date.setDate(permit.enumeration_date)
            self.enum_number.setText(permit.enumeration_number or "")
            self.enum_address.setText(permit.address or "")
            self.enum_duration.setText(permit.intervention_duration or "")
            self.enum_constat.setText(permit.constat or "")
            self.enum_agents.setText(permit.present_agents or "")
            
            self.subjects_table.setRowCount(0)
            for sub in permit.subjects:
                self.add_subject_row(sub)
            
        finally:
            session.close()

    def start_investigation(self):
        session = Session()
        try:
            permit = session.query(Permit).get(self.permit_id)
            permit.status = "Investigation"
            session.commit()
            QMessageBox.information(self, "نجاح", "تم تحديث حالة الطلب إلى 'قيد التحقيق'.")
            self.load_data()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل التحديث: {e}")
        finally:
            session.close()

    def save_approvals(self):
        session = Session()
        try:
            permit = session.query(Permit).get(self.permit_id)
            
            # Get IDs of approvals currently in UI
            ui_approval_ids = [w.get_data().get('id') for w in self.approval_widgets if w.get_data().get('id')]
            
            # Delete approvals removed from UI
            for app in permit.approvals:
                if app.id not in ui_approval_ids:
                    session.delete(app)
            
            # Update or Create
            for w in self.approval_widgets:
                data = w.get_data()
                if data.get('id'):
                    app = session.query(PermitApproval).get(data['id'])
                    app.status = data['status']
                    app.direct_approval = data['direct_approval']
                    # Update correspondences: delete all and re-add
                    for c in app.correspondences:
                        session.delete(c)
                else:
                    app = PermitApproval(permit_id=self.permit_id, service_name=data['service_name'], status=data['status'], direct_approval=data['direct_approval'])
                    session.add(app)
                    session.flush() # get ID
                
                # Add correspondences
                for c_data in data['correspondences']:
                    new_c = PermitApprovalCorrespondence(approval_id=app.id, number=c_data['number'], date=c_data['date'], signer_function=c_data['signer_function'])
                    session.add(new_c)

            # Check overall status logic (optional, based on previous logic)
            all_approved = all(w.get_data()['status'] == 'Approved' for w in self.approval_widgets)
            any_rejected = any(w.get_data()['status'] == 'Rejected' for w in self.approval_widgets)
            
            if any_rejected:
                permit.status = "Rejected"
                QMessageBox.warning(self, "تم الرفض", "تم رفض الطلب بناءً على آراء المصالح.")
            elif all_approved:
                permit.status = "Investigation"
                QMessageBox.information(self, "مرحلة التحقيق", "تمت الموافقة من جميع المصالح. الانتقال إلى مرحلة التحقيق.")

            session.commit()
            QMessageBox.information(self, "نجاح", "تم حفظ الموافقات بنجاح.")
            self.load_data()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل الحفظ: {e}")
        finally:
            session.close()

    def save_investigation(self):
        session = Session()
        try:
            permit = session.query(Permit).get(self.permit_id)
            
            if self.inv_positive.isChecked():
                permit.investigation_outcome = "Positive"
                permit.status = "Enumeration"
                permit.investigation_reason = "" # Clear reason if positive
                QMessageBox.information(self, "مرحلة المعاينة", "نتيجة إيجابية. الانتقال إلى مرحلة المعاينة والتعداد.")
            elif self.inv_negative.isChecked():
                reason = self.inv_reason.toPlainText().strip()
                if not reason:
                    QMessageBox.warning(self, "تنبيه", "سبب الرفض مطلوب عندما تكون النتيجة سلبية.")
                    return
                permit.investigation_outcome = "Negative"
                permit.status = "Rejected"
                permit.investigation_reason = reason
                QMessageBox.information(self, "تم الرفض", "نتيجة سلبية. تم رفض الطلب.")
            
            session.commit()
            self.load_data()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل الحفظ: {e}")
        finally:
            session.close()

    def save_enumeration(self):
        session = Session()
        try:
            permit = session.query(Permit).get(self.permit_id)
            permit.enumeration_date = self.enum_date.date().toPyDate()
            permit.enumeration_number = self.enum_number.text()
            permit.address = self.enum_address.toPlainText()
            permit.intervention_duration = self.enum_duration.text()
            permit.constat = self.enum_constat.toPlainText()
            permit.present_agents = self.enum_agents.toPlainText()
            
            # Clear existing subjects and re-add
            for sub in permit.subjects:
                session.delete(sub)
            
            for row in range(self.subjects_table.rowCount()):
                new_sub = EnumerationSubject(
                    permit=permit,
                    species=self.subjects_table.item(row, 0).text(),
                    diameter=float(self.subjects_table.item(row, 1).text()),
                    height=float(self.subjects_table.item(row, 2).text()),
                    count=int(self.subjects_table.item(row, 3).text()),
                    vol_bo=float(self.subjects_table.item(row, 4).text()),
                    vol_bi=float(self.subjects_table.item(row, 5).text()),
                    vol_bc=float(self.subjects_table.item(row, 6).text()),
                    perches=int(self.subjects_table.item(row, 7).text()),
                    perchettes=int(self.subjects_table.item(row, 8).text())
                )
                session.add(new_sub)
            
            permit.status = "AwaitingDecision"
            
            session.commit()
            QMessageBox.information(self, "نجاح", "تم حفظ المعاينة. انتقل الطلب إلى مرحلة انتظار القرار.")
            self.load_data()
            if self.parent():
                self.parent().load_data()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل الحفظ: {e}")
        finally:
            session.close()

    def print_pv_denombrement(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "حفظ PDF", f"PV_Denombrement_{self.permit_id}.pdf", "PDF Files (*.pdf)")
        if not file_path:
            return

        # Gather Data
        subjects_html = ""
        total_count = 0
        total_vbo = 0.0
        total_vbi = 0.0
        
        for row in range(self.subjects_table.rowCount()):
            species = self.subjects_table.item(row, 0).text()
            dia = self.subjects_table.item(row, 1).text()
            h = self.subjects_table.item(row, 2).text()
            cnt = int(self.subjects_table.item(row, 3).text())
            vbo = float(self.subjects_table.item(row, 4).text())
            vbi = float(self.subjects_table.item(row, 5).text())
            
            total_count += cnt
            total_vbo += vbo
            total_vbi += vbi
            
            subjects_html += f"""
            <tr>
                <td>{row + 1}</td>
                <td>{species}</td>
                <td>{dia}</td>
                <td>{h}</td>
                <td>{cnt}</td>
                <td>{vbo}</td>
                <td>{vbi}</td>
                <td>0</td>
                <td>0</td>
                <td>0</td>
            </tr>
            """

        html_content = f"""
        <html dir="rtl">
        <head>
            <style>
                body {{ font-family: 'Arial'; font-size: 12pt; }}
                table {{ width: 100%; border-collapse: collapse; }}
                td, th {{ padding: 5px; }}
                .bordered td, .bordered th {{ border: 1px solid black; text-align: center; }}
                .header {{ text-align: center; font-weight: bold; }}
            </style>
        </head>
        <body>
            <table style="width: 100%">
                <tr>
                    <!-- Main Content (Right in RTL) -->
                    <td style="width: 80%; vertical-align: top;">
                        <div class="header">
                            الجمهورية الجزائرية الديمقراطية الشعبية<br>
                            وزارة الفلاحة و التنمية الريفية<br>
                            ادارة الغابات
                        </div>
                        <br>
                        <div style="text-align: center;">بلدية: {self.ov_commune.text()}</div>
                        <br>
                        <div>
                            في {self.enum_date.text()} نحن، {self.enum_agents.toPlainText()}، قمنا بالتنقل إلى {self.enum_address.toPlainText()} بـ {self.ov_commune.text()} حيث تم معاينة {self.enum_constat.toPlainText()}.
                        </div>
                        <br>
                        <div>تم التعداد في الجدول التالي:</div>
                        <br>
                        <table class="bordered">
                            <tr style="background-color: #f2f2f2;">
                                <th>رقم</th>
                                <th>الصنف</th>
                                <th>القطر</th>
                                <th>الارتفاع</th>
                                <th>العدد</th>
                                <th>خشب عمل</th>
                                <th>خشب صناعي</th>
                                <th>خشب تدفئة</th>
                                <th>أعمدة</th>
                                <th>أعمدة ص</th>
                            </tr>
                            {subjects_html}
                            <tr style="font-weight: bold;">
                                <td colspan="4">المجموع</td>
                                <td>{total_count}</td>
                                <td>{total_vbo}</td>
                                <td>{total_vbi}</td>
                                <td>0</td>
                                <td>0</td>
                                <td>0</td>
                            </tr>
                        </table>
                        <br><br>
                        <div style="text-align: center;">
                            حرر بـ {self.ov_circonscription.text()} في {QDate.currentDate().toString("dd/MM/yyyy")}
                        </div>
                    </td>
                    
                    <!-- Sidebar (Left in RTL) -->
                    <td style="width: 20%; vertical-align: top; border-right: 1px solid black; text-align: center;">
                        <div>محافظة الغابات</div>
                        <div>سيدي بلعباس</div>
                        <div>مقاطعة الغابات</div>
                        <div>{self.ov_circonscription.text()}</div>
                        <br><br>
                        <div style="font-size: 16pt; font-weight: bold;">محضر التعداد</div>
                        <br>
                        <div>رقم محضر المعاينة:<br>{self.enum_number.text()}</div>
                        <br>
                        <div>تاريخ المعاينة:<br>{self.enum_date.text()}</div>
                    </td>
                </tr>
            </table>
        </body>
        </html>
        """

        document = QTextDocument()
        document.setHtml(html_content)
        
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        printer.setOutputFileName(file_path)
        printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        
        document.print(printer)
        QMessageBox.information(self, "نجاح", "تم حفظ ملف PDF بنجاح.")

    def print_pv_reconnaissance(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "حفظ PDF", f"PV_Reconnaissance_{self.permit_id}.pdf", "PDF Files (*.pdf)")
        if not file_path:
            return

        # Gather Data
        # Approvals logic
        approvals_html = "<ul>"
        session = Session()
        try:
            permit = session.query(Permit).get(self.permit_id)
            if permit:
                for approval in permit.approvals:
                    if approval.status == "Approved":
                        approvals_html += f"<li>- {approval.service_name}: موافقة</li>"
        finally:
            session.close()
        approvals_html += "</ul>"

        # Date formatting
        pv_date_str = self.enum_date.date().toString("dd/MM/yyyy")
        submission_date_str = self.ov_date.text() # Assuming format matches or is acceptable string

        html_content = f"""
        <html dir="rtl">
        <head>
            <style>
                body {{ font-family: 'Arial'; font-size: 12pt; }}
                table {{ width: 100%; border-collapse: collapse; }}
                td, th {{ padding: 5px; }}
                .header {{ text-align: center; font-weight: bold; }}
            </style>
        </head>
        <body>
            <table style="width: 100%">
                <tr>
                    <!-- Main Content (Right in RTL) -->
                    <td style="width: 80%; vertical-align: top; padding: 10px;">
                        <div class="header">
                            الجمهورية الجزائرية الديمقراطية الشعبية<br>
                            République Algérienne démocratique et populaire<br>
                            وزارة الفلاحة و التنمية الريفية<br>
                            ادارة الغابات<br>
                            Administration des Forêts<br>
                            بلدية : {self.ov_commune.text()}<br>
                            Procès-verbal de reconnaissance<br>
                            (de bois particulier à exploiter)
                        </div>
                        <br><br>
                        <div style="line-height: 1.8;">
                            <div>
                                تبعا للإرسال رقم {permit.dispatch_number or '.....'} بتاريخ {submission_date_str} الخاص بالسيد {self.ov_applicant.text()} المتعلق ب {self.ov_subject.text()}.
                            </div>
                            <br>
                            <div>
                                وبعد أخذ رأي المصالح المعنية:
                                {approvals_html}
                            </div>
                            <br>
                            <div>
                                في {pv_date_str} نحن {self.enum_agents.toPlainText()}، قمنا بالتنقل إلى {self.enum_address.toPlainText()} بـ {self.ov_commune.text()} حيث تم معاينة {self.enum_constat.toPlainText()}.
                            </div>
                        </div>
                        <br><br><br>
                        <div style="text-align: center;">
                            حرر بـ {self.ov_circonscription.text()} في {QDate.currentDate().toString("dd/MM/yyyy")}
                        </div>
                    </td>
                    
                    <!-- Sidebar (Left in RTL) -->
                    <td style="width: 20%; vertical-align: top; border-right: 1px solid black; padding: 10px; text-align: center;">
                        <div>محافظة الغابات</div>
                        <div>سيدي بلعباس</div>
                        <div>مقاطعة الغابات</div>
                        <div>{self.ov_circonscription.text()}</div>
                        <div style="font-size: 10pt; margin-top: 10px;">Circonscription des<br>Forêts de {permit.circonscription}</div>
                        <br><br>
                        <div style="font-size: 14pt; font-weight: bold;">محضر المعاينة</div>
                        <div style="font-size: 10pt; margin-top: 10px;">Procès-verbal de reconnaissance</div>
                        <br>
                        <div>رقم محضر المعاينة:<br>{self.enum_number.text()}</div>
                        <br>
                        <div>تاريخ المعاينة:<br>{self.enum_date.text()}</div>
                    </td>
                </tr>
            </table>
        </body>
        </html>
        """

        document = QTextDocument()
        document.setHtml(html_content)
        
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        printer.setOutputFileName(file_path)
        printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        
        document.print(printer)
        QMessageBox.information(self, "نجاح", "تم حفظ ملف PDF بنجاح.")

class DemandePage(QWidget):
