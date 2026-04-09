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
from PyQt6.QtCore import Qt, QDate, QTimer
from sqlalchemy.orm import sessionmaker
from models import engine, Permit, Circonscription, Commune, PermitApproval, EnumerationSubject, PermitApprovalCorrespondence

from add_permit_dialog import AddPermitDialog
from approval_item_widget import ApprovalItemWidget
from demand_detail_dialog import DemandDetailDialog

Session = sessionmaker(bind=engine)

class DemandePage(QWidget):
    def __init__(self):
        super().__init__()
        self.current_page = 1
        self.page_size = 15
        self.total_pages = 1
        self.init_ui()
        # Defer data loading to allow UI to show up immediately
        QTimer.singleShot(100, self.load_data)

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Title
        title = QLabel("إدارة الطلبات (Demandes)")
        title.setStyleSheet("font-size: 20px; font-weight: bold; margin-bottom: 20px;")
        layout.addWidget(title)

        # Controls
        controls_layout = QHBoxLayout()
        
        # Search Bar
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("بحث باسم مقدم الطلب...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.on_search_change)
        controls_layout.addWidget(self.search_input)

        # Filter
        self.filter_combo = QComboBox()
        self.filter_combo.addItem("جميع الطلبات", "")
        self.filter_combo.addItem("في الانتظار", "Pending")
        self.filter_combo.addItem("قيد التحقيق", "Investigation")
        self.filter_combo.addItem("مرحلة التعداد", "Enumeration")
        self.filter_combo.addItem("انتظار القرار", "AwaitingDecision")
        self.filter_combo.addItem("مقبول (مرخص)", "Authorized")
        self.filter_combo.addItem("مرفوض", "Rejected")
        self.filter_combo.currentTextChanged.connect(self.on_filter_change)
        controls_layout.addWidget(QLabel("تصفية:"))
        controls_layout.addWidget(self.filter_combo)
        
        # Add Button
        add_btn = QPushButton("إضافة طلب جديد")
        add_btn.clicked.connect(self.open_add_dialog)
        controls_layout.addWidget(add_btn)
        
        # Export Button
        export_btn = QPushButton("تصدير CSV")
        export_btn.clicked.connect(self.export_csv)
        controls_layout.addWidget(export_btn)
        
        # Refresh Button
        refresh_btn = QPushButton("تحديث")
        refresh_btn.clicked.connect(self.load_data)
        controls_layout.addWidget(refresh_btn)
        
        controls_layout.addStretch()
        layout.addLayout(controls_layout)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels(["ID", "مقدم الطلب", "رقم الهاتف", "المقاطعة", "البلدية", "نوع الموضوع", "تاريخ التقديم", "الحالة", "إجراءات"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSortingEnabled(True)
        self.table.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout.addWidget(self.table)
        
        # Pagination Controls
        pagination_layout = QHBoxLayout()
        self.prev_btn = QPushButton("السابق")
        self.prev_btn.clicked.connect(self.prev_page)
        self.next_btn = QPushButton("التالي")
        self.next_btn.clicked.connect(self.next_page)
        self.page_label = QLabel("صفحة 1 من 1")
        
        pagination_layout.addStretch()
        pagination_layout.addWidget(self.prev_btn)
        pagination_layout.addWidget(self.page_label)
        pagination_layout.addWidget(self.next_btn)
        pagination_layout.addStretch()
        
        layout.addLayout(pagination_layout)

    def on_filter_change(self):
        self.current_page = 1
        self.load_data()

    def open_add_dialog(self):
        dialog = AddPermitDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_data()

    def export_csv(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "حفظ ملف CSV", "", "CSV Files (*.csv)")
        if not file_path:
            return
            
        session = Session()
        try:
            permits = session.query(Permit).all()
            with open(file_path, 'w', newline='', encoding='utf-8-sig') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(["ID", "مقدم الطلب", "رقم الهاتف", "المقاطعة", "البلدية", "نوع الموضوع", "تاريخ التقديم", "الحالة"])
                for permit in permits:
                    writer.writerow([
                        permit.id,
                        permit.applicant_name,
                        permit.n_tel,
                        permit.circonscription,
                        permit.commune,
                        permit.subject_type,
                        permit.submission_date,
                        permit.status
                    ])
            QMessageBox.information(self, "نجاح", "تم تصدير البيانات بنجاح.")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في التصدير: {str(e)}")
        finally:
            session.close()

    def load_data(self):
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)
        session = Session()
        try:
            query = session.query(Permit)
            
            # Apply Search
            search_text = self.search_input.text().strip()
            if search_text:
                query = query.filter(Permit.applicant_name.ilike(f"%{search_text}%"))
            
            # Apply filter
            filter_value = self.filter_combo.currentData()
            if filter_value:
                query = query.filter(Permit.status == filter_value)
            
            # Pagination Logic
            total_records = query.count()
            self.total_pages = max(1, (total_records + self.page_size - 1) // self.page_size)
            
            if self.current_page > self.total_pages:
                self.current_page = self.total_pages
            
            offset = (self.current_page - 1) * self.page_size
            permits = query.order_by(Permit.id.desc()).offset(offset).limit(self.page_size).all()
            
            self.page_label.setText(f"صفحة {self.current_page} من {self.total_pages}")
            self.prev_btn.setEnabled(self.current_page > 1)
            self.next_btn.setEnabled(self.current_page < self.total_pages)
            
            self.table.setRowCount(len(permits))
            
            for row, permit in enumerate(permits):
                self.table.setItem(row, 0, QTableWidgetItem(str(permit.id)))
                self.table.setItem(row, 1, QTableWidgetItem(permit.applicant_name))
                self.table.setItem(row, 2, QTableWidgetItem(permit.n_tel or ""))
                self.table.setItem(row, 3, QTableWidgetItem(permit.circonscription))
                self.table.setItem(row, 4, QTableWidgetItem(permit.commune))
                self.table.setItem(row, 5, QTableWidgetItem(permit.subject_type))
                self.table.setItem(row, 6, QTableWidgetItem(str(permit.submission_date)))
                self.table.setItem(row, 7, QTableWidgetItem(permit.status))
                
                # Actions button
                actions_layout = QHBoxLayout()
                actions_layout.setContentsMargins(2, 2, 2, 2)
                actions_layout.setSpacing(4)
                
                view_btn = QPushButton("👁️")
                view_btn.setToolTip("عرض")
                view_btn.setFixedSize(35, 35)
                view_btn.setStyleSheet("QPushButton { background-color: #e3f2fd; border: 1px solid #2196f3; font-size: 18px; color: #1976d2; border-radius: 5px; } QPushButton:hover { background-color: #bbdefb; border: 1px solid #0d47a1; }")
                view_btn.clicked.connect(lambda checked, p=permit: self.view_permit(p.id))
                actions_layout.addWidget(view_btn)
                
                edit_btn = QPushButton("✏️")
                edit_btn.setToolTip("تعديل")
                edit_btn.setFixedSize(35, 35)
                edit_btn.setStyleSheet("QPushButton { background-color: #fff3e0; border: 1px solid #ff9800; font-size: 18px; color: #f57c00; border-radius: 5px; } QPushButton:hover { background-color: #ffe0b2; border: 1px solid #e65100; }")
                edit_btn.clicked.connect(lambda checked, p=permit: self.edit_permit(p.id))
                actions_layout.addWidget(edit_btn)

                del_btn = QPushButton("🗑️")
                del_btn.setToolTip("حذف")
                del_btn.setFixedSize(35, 35)
                del_btn.setStyleSheet("QPushButton { background-color: #ffebee; border: 1px solid #f44336; font-size: 18px; color: #d32f2f; border-radius: 5px; } QPushButton:hover { background-color: #ffcdd2; border: 1px solid #b71c1c; }")
                del_btn.clicked.connect(lambda checked, p=permit: self.delete_permit(p.id))
                actions_layout.addWidget(del_btn)

                actions_widget = QWidget()
                actions_widget.setLayout(actions_layout)
                self.table.setCellWidget(row, 8, actions_widget)
                
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في تحميل البيانات: {str(e)}")
        finally:
            session.close()
            self.table.setSortingEnabled(True)

    def view_permit(self, permit_id):
        dialog = DemandDetailDialog(permit_id, self)
        dialog.exec()

    def edit_permit(self, permit_id):
        dialog = AddPermitDialog(self, permit_id=permit_id)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_data()

    def delete_permit(self, permit_id):
        # First confirmation
        reply = QMessageBox.question(self, "تأكيد الحذف", 
                                     "هل أنت متأكد من حذف هذا الطلب؟",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, 
                                     QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            # Second confirmation (Double Check)
            reply2 = QMessageBox.warning(self, "تحذير نهائي", 
                                         "هذا الإجراء لا يمكن التراجع عنه. هل أنت متأكد تمامًا؟",
                                         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, 
                                         QMessageBox.StandardButton.No)
            
            if reply2 == QMessageBox.StandardButton.Yes:
                session = Session()
                try:
                    permit = session.query(Permit).get(permit_id)
                    if permit:
                        session.delete(permit)
                        session.commit()
                        QMessageBox.information(self, "نجاح", "تم حذف الطلب بنجاح.")
                        self.load_data()
                except Exception as e:
                    QMessageBox.critical(self, "خطأ", f"فشل الحذف: {str(e)}")
                finally:
                    session.close()

    def on_search_change(self):
        self.current_page = 1
        self.load_data()

    def prev_page(self):
        if self.current_page > 1:
            self.current_page -= 1
            self.load_data()

    def next_page(self):
        if self.current_page < self.total_pages:
            self.current_page += 1
            self.load_data()
