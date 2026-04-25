from PyQt6.QtWidgets import (QWidget, QLabel, QVBoxLayout, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QPushButton, 
                             QHBoxLayout, QMessageBox, QFrame, QDialog, QComboBox,
                             QLineEdit, QDateEdit, QDoubleSpinBox, QGroupBox, QFormLayout)
from PyQt6.QtCore import Qt, QTimer, QDate, QSize
from PyQt6.QtGui import QIcon
import os
import sys
from sqlalchemy.orm import sessionmaker
from sqlalchemy import extract
from models import engine, Permit, Commune
from autorisation_detail_dialog import AutorisationDetailDialog

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

Session = sessionmaker(bind=engine)

class AddDecisionDialog(QDialog):
    def __init__(self, parent=None, permit_id=None):
        super().__init__(parent)
        self.permit_id = permit_id
        self.setWindowTitle("تعديل مقرر" if permit_id else "إضافة مقرر جديد")
        self.resize(500, 550)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        
        self.selected_permit = None
        self.permits_map = {}
        
        layout = QVBoxLayout(self)
        
        # Permit Selection
        layout.addWidget(QLabel("اختر رقم محضر التعداد:"))
        self.combo = QComboBox()
        self.combo.currentIndexChanged.connect(self.on_permit_selected)
        layout.addWidget(self.combo)
        
        # Summary Card (for existing permits)
        self.summary_group = QGroupBox("ملخص الطلب")
        summary_layout = QFormLayout()
        self.lbl_applicant = QLabel("-")
        self.lbl_subject = QLabel("-")
        self.lbl_economic = QLabel("-")
        summary_layout.addRow("مقدم الطلب:", self.lbl_applicant)
        summary_layout.addRow("الموضوع:", self.lbl_subject)
        summary_layout.addRow("قيمة اقتصادية:", self.lbl_economic)
        self.summary_group.setLayout(summary_layout)
        layout.addWidget(self.summary_group)

        # Manual Entry Group (when no permit is selected)
        self.manual_group = QGroupBox("معلومات مقدم الطلب (إدخال يدوي)")
        manual_layout = QFormLayout()
        self.input_manual_applicant = QLineEdit()
        self.input_manual_commune = QComboBox()
        self.input_manual_enum_number = QLineEdit()
        manual_layout.addRow("اسم المتقدم:", self.input_manual_applicant)
        manual_layout.addRow("البلدية:", self.input_manual_commune)
        manual_layout.addRow("رقم محضر التعداد:", self.input_manual_enum_number)
        self.manual_group.setLayout(manual_layout)
        layout.addWidget(self.manual_group)
        self.manual_group.hide()
        
        # Form Fields
        form_layout = QFormLayout()
        
        self.input_number = QLineEdit()
        self.input_number.setPlaceholderText("مثال: 123")
        
        # Number layout with year suffix
        num_widget = QWidget()
        num_layout = QHBoxLayout(num_widget)
        num_layout.setContentsMargins(0,0,0,0)
        self.lbl_year = QLabel(f"/{QDate.currentDate().year()}")
        num_layout.addWidget(self.input_number)
        num_layout.addWidget(self.lbl_year)
        
        self.input_date = QDateEdit(QDate.currentDate())
        self.input_date.setCalendarPopup(True)
        self.input_date.dateChanged.connect(self.update_year_label)
        
        self.input_amount = QDoubleSpinBox()
        self.input_amount.setMaximum(1000000000)
        self.input_amount.setSuffix(" د.ج")
        self.input_amount.setEnabled(False)
        
        form_layout.addRow("رقم المقرر:", num_widget)
        form_layout.addRow("تاريخ المقرر:", self.input_date)
        form_layout.addRow("المبلغ:", self.input_amount)
        
        layout.addLayout(form_layout)
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_save = QPushButton("حفظ المقرر")
        logo_path = resource_path(os.path.join("assets", "logo.png"))
        if os.path.exists(logo_path):
            btn_save.setIcon(QIcon(logo_path))
            btn_save.setIconSize(QSize(20, 20))
        btn_save.clicked.connect(self.save)
        btn_cancel = QPushButton("إلغاء")
        if os.path.exists(logo_path):
            btn_cancel.setIcon(QIcon(logo_path))
            btn_cancel.setIconSize(QSize(20, 20))
        btn_cancel.clicked.connect(self.reject)
        
        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)
        
        self.load_permits()
        
    def update_year_label(self, qdate):
        self.lbl_year.setText(f"/{qdate.year()}")

    def load_permits(self):
        self.combo.clear()
        self.permits_map = {}
        session = Session()
        try:
            if self.permit_id:
                permits = session.query(Permit).filter(Permit.id == self.permit_id).all()
            else:
                permits = session.query(Permit).filter(Permit.status == "AwaitingDecision").all()

            self.combo.addItem("اختر رقم محضر التعداد...", None)
            for p in permits:
                label = f"{p.enumeration_number} ({p.applicant_name})"
                self.combo.addItem(label, p.id)
                
                # Check economic value
                has_eco = any((s.vol_bo or 0) > 0 or (s.vol_bi or 0) > 0 or (s.vol_bc or 0) > 0 for s in p.subjects)
                
                self.permits_map[p.id] = {
                    'applicant': p.applicant_name,
                    'subject': p.subject_type,
                    'has_eco': has_eco
                }
            
            if self.permit_id:
                index = self.combo.findData(self.permit_id)
                if index >= 0:
                    self.combo.setCurrentIndex(index)
                    self.combo.setEnabled(False)
                    
                    permit = permits[0]
                    if permit.decision_number:
                        parts = permit.decision_number.split('/')
                        self.input_number.setText(parts[0])
                        if len(parts) > 1:
                            self.lbl_year.setText(f"/{parts[1]}")
                    if permit.decision_date:
                        self.input_date.setDate(permit.decision_date)
                    if permit.amount:
                        self.input_amount.setValue(permit.amount)
            
            # Load all communes for manual entry
            communes = session.query(Commune).all()
            for c in communes:
                self.input_manual_commune.addItem(c.name_ar or c.name, c.name_ar or c.name)
        finally:
            session.close()

    def on_permit_selected(self, index):
        permit_id = self.combo.currentData()
        if permit_id and permit_id in self.permits_map:
            data = self.permits_map[permit_id]
            self.lbl_applicant.setText(data['applicant'])
            self.lbl_subject.setText(data['subject'])
            
            if data['has_eco']:
                self.lbl_economic.setText("نعم")
                self.lbl_economic.setStyleSheet("color: green; font-weight: bold;")
                self.input_amount.setEnabled(True)
            else:
                self.lbl_economic.setText("لا")
                self.lbl_economic.setStyleSheet("color: red; font-weight: bold;")
                self.input_amount.setEnabled(False)
                self.input_amount.setValue(0)
            
            self.summary_group.show()
            self.manual_group.hide()
        else:
            self.lbl_applicant.setText("-")
            self.lbl_subject.setText("-")
            self.lbl_economic.setText("-")
            self.input_amount.setEnabled(True) # Enable by default for manual entry
            
            self.summary_group.hide()
            if not self.permit_id: # Only show manual entry if we aren't in "edit mode" for a specific permit
                self.manual_group.show()

    def save(self):
        permit_id = self.combo.currentData()
        
        # If no permit selected, we need at least a name for the new manual record
        if not permit_id:
            if not self.input_manual_applicant.text().strip():
                QMessageBox.warning(self, "تنبيه", "يرجى اختيار طلب أو إدخال اسم المتقدم يدوياً.")
                return
            if not self.input_manual_commune.currentText():
                QMessageBox.warning(self, "تنبيه", "يرجى اختيار البلدية.")
                return
            
        if not self.input_number.text().strip():
            QMessageBox.warning(self, "تنبيه", "يرجى إدخال رقم المقرر.")
            return

        session = Session()
        try:
            if permit_id:
                permit = session.query(Permit).get(permit_id)
            else:
                # Create a new permit record since no existing demand was linked
                permit = Permit(
                    applicant_name=self.input_manual_applicant.text().strip(),
                    commune=self.input_manual_commune.currentText(),
                    enumeration_number=self.input_manual_enum_number.text().strip(),
                    status="Authorized"
                )
                session.add(permit)

            if permit:
                permit.decision_number = f"{self.input_number.text().strip()}{self.lbl_year.text()}"
                permit.decision_date = self.input_date.date().toPyDate()
                permit.amount = self.input_amount.value() if self.input_amount.isEnabled() else 0.0
                permit.status = "Authorized"
                session.commit()
                QMessageBox.information(self, "نجاح", "تم إنشاء المقرر وحفظه بنجاح.")
                self.accept()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))
        finally:
            session.close()

class AutorisationPage(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        QTimer.singleShot(100, self.load_data)

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Card Container
        self.card = QFrame()
        self.card.setObjectName("Card")
        self.card.setStyleSheet("""
            QFrame#Card {
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                background-color: white; 
            }
        """)
        card_layout = QVBoxLayout(self.card)
        
        # Header
        header_layout = QHBoxLayout()
        
        title_container = QVBoxLayout()
        title = QLabel("مقررات عدم معارضة الاستغلال")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #0f172a; border: none;")
        desc = QLabel("قائمة بجميع مقررات عدم معارضة الاستغلال التي وافق عليها المحافظ.")
        desc.setStyleSheet("font-size: 14px; color: #64748b; border: none;")
        title_container.addWidget(title)
        title_container.addWidget(desc)
        
        header_layout.addLayout(title_container)
        header_layout.addStretch()
        
        add_btn = QPushButton("إضافة مقرر")
        logo_path = resource_path(os.path.join("assets", "logo.png"))
        if os.path.exists(logo_path):
            add_btn.setIcon(QIcon(logo_path))
            add_btn.setIconSize(QSize(20, 20))
        add_btn.setStyleSheet("""
            QPushButton {
                background-color: #0f172a;
                color: white;
                padding: 8px 16px;
                border-radius: 6px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #1e293b;
            }
        """)
        add_btn.clicked.connect(self.open_add_dialog)
        header_layout.addWidget(add_btn)
        
        card_layout.addLayout(header_layout)
        card_layout.addSpacing(20)

        # Filters
        filter_layout = QHBoxLayout()
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("بحث باسم مقدم الطلب...")
        self.search_input.textChanged.connect(self.load_data)
        
        self.year_filter = QComboBox()
        self.year_filter.addItem("كل السنوات", None)
        current_year = QDate.currentDate().year()
        for year in range(current_year, current_year - 10, -1):
            self.year_filter.addItem(str(year), year)
        self.year_filter.currentIndexChanged.connect(self.load_data)
        
        filter_layout.addWidget(self.search_input)
        filter_layout.addWidget(QLabel("السنة:"))
        filter_layout.addWidget(self.year_filter)
        filter_layout.addStretch()
        
        card_layout.addLayout(filter_layout)
        card_layout.addSpacing(10)
        
        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["رقم المقرر", "تاريخ المقرر", "رقم محضر التعداد", "مقدم الطلب", ""])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        
        self.table.setStyleSheet("""
            QTableWidget {
                border: none;
                background-color: transparent;
            }
            QHeaderView::section {
                background-color: transparent;
                border: none;
                border-bottom: 1px solid #e2e8f0;
                padding: 10px;
                font-weight: bold;
                color: #64748b;
            }
            QTableWidget::item {
                border-bottom: 1px solid #e2e8f0;
                padding: 10px;
                color: #0f172a;
            }
        """)
        
        card_layout.addWidget(self.table)
        layout.addWidget(self.card)

    def load_data(self):
        self.table.setRowCount(0)
        session = Session()
        try:
            # Fetch Authorized permits
            query = session.query(Permit).filter(Permit.status == "Authorized")
            
            # Apply Filters
            search_text = self.search_input.text().strip()
            if search_text:
                query = query.filter(Permit.applicant_name.ilike(f"%{search_text}%"))
            
            selected_year = self.year_filter.currentData()
            if selected_year:
                query = query.filter(extract('year', Permit.decision_date) == selected_year)
            
            permits = query.order_by(Permit.decision_date.desc()).all()
            self.table.setRowCount(len(permits))
            
            for row, permit in enumerate(permits):
                self.table.setItem(row, 0, QTableWidgetItem(permit.decision_number or ""))
                
                date_str = str(permit.decision_date) if permit.decision_date else "N/A"
                self.table.setItem(row, 1, QTableWidgetItem(date_str))
                
                self.table.setItem(row, 2, QTableWidgetItem(permit.enumeration_number or ""))
                self.table.setItem(row, 3, QTableWidgetItem(permit.applicant_name))
                
                # Action Buttons
                actions_widget = QWidget()
                actions_layout = QHBoxLayout(actions_widget)
                actions_layout.setContentsMargins(2, 2, 2, 2)

                btn_view = QPushButton("➜")
                btn_view.setFlat(True)
                btn_view.setCursor(Qt.CursorShape.PointingHandCursor)
                btn_view.setStyleSheet("color: #0f172a; font-weight: bold; font-size: 16px;")
                btn_view.clicked.connect(lambda checked, pid=permit.id: self.open_detail_dialog(pid))
                actions_layout.addWidget(btn_view)

                btn_edit = QPushButton("تعديل")
                btn_edit.clicked.connect(lambda checked, pid=permit.id: self.edit_decision(pid))
                actions_layout.addWidget(btn_edit)

                btn_del = QPushButton("حذف")
                btn_del.setStyleSheet("color: red;")
                btn_del.clicked.connect(lambda checked, pid=permit.id: self.delete_decision(pid))
                actions_layout.addWidget(btn_del)
                
                self.table.setCellWidget(row, 4, actions_widget)
                
        except Exception as e:
            print(f"Error loading authorization data: {e}")
        finally:
            session.close()

    def open_add_dialog(self):
        dialog = AddDecisionDialog(self)
        if dialog.exec():
            self.load_data()

    def edit_decision(self, permit_id):
        dialog = AddDecisionDialog(self, permit_id=permit_id)
        if dialog.exec():
            self.load_data()

    def delete_decision(self, permit_id):
        # First confirmation
        reply = QMessageBox.question(self, "تأكيد الحذف", 
                                     "هل أنت متأكد من حذف هذا المقرر؟",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, 
                                     QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            # Second confirmation
            reply2 = QMessageBox.warning(self, "تحذير نهائي", 
                                         "سيتم إعادة الطلب إلى حالة 'انتظار القرار'. هل أنت متأكد؟",
                                         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, 
                                         QMessageBox.StandardButton.No)
            
            if reply2 == QMessageBox.StandardButton.Yes:
                session = Session()
                try:
                    permit = session.query(Permit).get(permit_id)
                    if permit:
                        permit.status = "AwaitingDecision"
                        permit.decision_number = None
                        permit.decision_date = None
                        permit.amount = 0.0
                        session.commit()
                        QMessageBox.information(self, "نجاح", "تم حذف المقرر بنجاح.")
                        self.load_data()
                except Exception as e:
                    QMessageBox.critical(self, "خطأ", f"فشل الحذف: {str(e)}")
                finally:
                    session.close()

    def open_detail_dialog(self, permit_id):
        dialog = AutorisationDetailDialog(permit_id, self)
        if dialog.exec():
            self.load_data()