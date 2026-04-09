from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QScrollArea, QGroupBox, QLabel, 
                             QPushButton, QHBoxLayout, QComboBox, QButtonGroup, 
                             QRadioButton, QMessageBox, QTableWidget, QTableWidgetItem,
                             QHeaderView, QDialog, QDialogButtonBox, QAbstractItemView, QStyle)
from PyQt6.QtCore import Qt
from sqlalchemy.orm import sessionmaker
from models import engine, Permit, PermitApproval, PermitApprovalCorrespondence
from approval_item_widget import ApprovalItemWidget

Session = sessionmaker(bind=engine)

class ApprovalDialog(QDialog):
    def __init__(self, data, parent=None):
        super().__init__(parent)
        self.setWindowTitle("تعديل الرأي")
        self.resize(600, 400)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        
        layout = QVBoxLayout(self)
        self.widget = ApprovalItemWidget(data)
        self.widget.btn_delete.hide() # Hide delete button as it's handled by table
        layout.addWidget(self.widget)
        
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_data(self):
        return self.widget.get_data()

class ApprovalsTab(QWidget):
    def __init__(self, permit_id, refresh_callback):
        super().__init__()
        self.permit_id = permit_id
        self.refresh_callback = refresh_callback
        self.approvals_data = []
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # 1. Status Update Card (Start Investigation)
        self.investigation_card = QGroupBox("تحديث حالة الطلب")
        inv_layout = QVBoxLayout()
        inv_layout.addWidget(QLabel("انقر على الزر أدناه لنقل هذا الطلب إلى مرحلة التحقيق."))
        self.btn_start_investigation = QPushButton("بدء التحقيق")
        self.btn_start_investigation.clicked.connect(self.start_investigation)
        inv_layout.addWidget(self.btn_start_investigation)
        self.investigation_card.setLayout(inv_layout)
        layout.addWidget(self.investigation_card)

        # 2. Generate Letter Card (Placeholder)
        letter_card = QGroupBox("إنشاء رسالة إدارية")
        l_layout = QVBoxLayout()
        l_layout.addWidget(QLabel("قم بإنشاء مسودة رسالة رد تلقائيًا لمقدم الطلب."))
        btn_gen_letter = QPushButton("إنشاء رسالة (PDF)")
        btn_gen_letter.clicked.connect(lambda: QMessageBox.information(self, "Info", "Feature coming soon"))
        l_layout.addWidget(btn_gen_letter)
        letter_card.setLayout(l_layout)
        layout.addWidget(letter_card)

        # 3. Add New Approval Form
        add_app_card = QGroupBox("إضافة رأي جديد")
        add_layout = QVBoxLayout()
        
        h_layout = QHBoxLayout()
        self.new_app_service = QComboBox()
        self.new_app_service.setEditable(True)
        self.new_app_service.addItems(["المجلس الشعبي البلدي", "رئيس الدائرة", "القسم الفرعي الفلاحي", "الأشغال العمومية", "الموارد المائية", "سونلغاز", "اتصالات الجزائر"])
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
        layout.addWidget(add_app_card)

        layout.addWidget(QLabel("قائمة الآراء المسجلة:"))

        # 4. Table of Approvals
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["الهيئة", "الرأي", "موافقة مباشرة", "المراسلات", "إجراءات"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        layout.addWidget(self.table)
        
        # Save Button
        btn_save = QPushButton("حفظ كل الموافقات")
        btn_save.setStyleSheet("background-color: #0d6efd; color: white; font-weight: bold; padding: 10px;")
        btn_save.clicked.connect(self.save_approvals)
        layout.addWidget(btn_save)

    def update_data(self, permit):
        if not permit: return
        
        if permit.status == 'Pending':
            self.investigation_card.setVisible(True)
        else:
            self.investigation_card.setVisible(False)

        self.approvals_data = []

        for app in permit.approvals:
            corrs = [{'id': c.id, 'number': c.number, 'date': c.date, 'signer_function': c.signer_function} for c in app.correspondences]
            data = {'id': app.id, 'service_name': app.service_name, 'status': app.status, 'direct_approval': app.direct_approval, 'correspondences': corrs}
            self.approvals_data.append(data)
        
        self.refresh_table()

    def refresh_table(self):
        self.table.setRowCount(0)
        for i, data in enumerate(self.approvals_data):
            self.table.insertRow(i)
            self.table.setItem(i, 0, QTableWidgetItem(data['service_name']))
            
            status_item = QTableWidgetItem(data['status'])
            if data['status'] == 'Approved':
                status_item.setForeground(Qt.GlobalColor.green)
            elif data['status'] == 'Rejected':
                status_item.setForeground(Qt.GlobalColor.red)
            self.table.setItem(i, 1, status_item)
            
            direct_str = "نعم" if data['direct_approval'] else "لا"
            self.table.setItem(i, 2, QTableWidgetItem(direct_str))
            
            corr_count = len(data['correspondences'])
            corr_item = QTableWidgetItem(f"{corr_count} مراسلات")
            if corr_count > 0:
                corr_item.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_FileIcon))
            self.table.setItem(i, 3, corr_item)
            
            # Actions
            actions_widget = QWidget()
            h_box = QHBoxLayout(actions_widget)
            h_box.setContentsMargins(2, 2, 2, 2)
            
            btn_edit = QPushButton("تعديل")
            btn_edit.clicked.connect(lambda checked, idx=i: self.edit_approval(idx))
            
            btn_del = QPushButton("حذف")
            btn_del.setStyleSheet("color: red;")
            btn_del.clicked.connect(lambda checked, idx=i: self.delete_approval(idx))
            
            h_box.addWidget(btn_edit)
            h_box.addWidget(btn_del)
            self.table.setCellWidget(i, 4, actions_widget)

    def add_new_approval_ui(self):
        service = self.new_app_service.currentText()
        if not service or not self.new_app_status_group.checkedButton():
            QMessageBox.warning(self, "تنبيه", "الرجاء اختيار الهيئة والرأي.")
            return
        status = "Approved" if self.rb_approve.isChecked() else "Rejected"
        
        new_data = {'service_name': service, 'status': status, 'direct_approval': False, 'correspondences': []}
        self.approvals_data.append(new_data)
        self.refresh_table()
        
        # Reset form
        self.new_app_service.setCurrentIndex(-1)
        self.new_app_status_group.setExclusive(False)
        self.rb_approve.setChecked(False)
        self.rb_reject.setChecked(False)
        self.new_app_status_group.setExclusive(True)

    def edit_approval(self, index):
        data = self.approvals_data[index]
        dialog = ApprovalDialog(data, self)
        if dialog.exec():
            updated_data = dialog.get_data()
            self.approvals_data[index] = updated_data
            self.refresh_table()

    def delete_approval(self, index):
        if QMessageBox.question(self, "تأكيد", "هل أنت متأكد من حذف هذا الرأي؟", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            del self.approvals_data[index]
            self.refresh_table()

    def start_investigation(self):
        with Session() as session:
            permit = session.query(Permit).get(self.permit_id)
            permit.status = "Investigation"
            session.commit()
            QMessageBox.information(self, "نجاح", "تم تحديث حالة الطلب إلى 'قيد التحقيق'.")
        self.refresh_callback()

    def save_approvals(self):
        with Session() as session:
            permit = session.query(Permit).get(self.permit_id)
            ui_approval_ids = [d.get('id') for d in self.approvals_data if d.get('id')]
            
            for app in permit.approvals:
                if app.id not in ui_approval_ids: session.delete(app)
            
            for data in self.approvals_data:
                if data.get('id'):
                    app = session.query(PermitApproval).get(data['id'])
                    app.status = data['status']
                    app.direct_approval = data['direct_approval']
                    
                    # Optimize correspondences: Update existing, add new, delete removed
                    existing_corrs = {c.id: c for c in app.correspondences}
                    processed_ids = set()

                    for c_data in data['correspondences']:
                        c_id = c_data.get('id')
                        if c_id and c_id in existing_corrs:
                            # Update existing
                            corr = existing_corrs[c_id]
                            corr.number = c_data['number']
                            corr.date = c_data['date']
                            corr.signer_function = c_data['signer_function']
                            processed_ids.add(c_id)
                        else:
                            # Add new
                            new_c = PermitApprovalCorrespondence(approval_id=app.id, number=c_data['number'], date=c_data['date'], signer_function=c_data['signer_function'])
                            session.add(new_c)
                    
                    # Delete removed
                    for c_id, corr in existing_corrs.items():
                        if c_id not in processed_ids:
                            session.delete(corr)
                else:
                    app = PermitApproval(permit_id=self.permit_id, service_name=data['service_name'], status=data['status'], direct_approval=data['direct_approval'])
                    session.add(app)
                    session.flush()
                    
                    for c_data in data['correspondences']:
                        new_c = PermitApprovalCorrespondence(approval_id=app.id, number=c_data['number'], date=c_data['date'], signer_function=c_data['signer_function'])
                        session.add(new_c)
            
            session.commit()
            QMessageBox.information(self, "نجاح", "تم حفظ الموافقات بنجاح.")
        self.refresh_callback()