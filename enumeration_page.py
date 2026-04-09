import os
from PyQt6.QtWidgets import (QWidget, QLabel, QVBoxLayout, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QPushButton, 
                             QHBoxLayout, QFrame, QLineEdit, QComboBox, QMessageBox, QDateEdit, QProgressDialog)
from PyQt6.QtCore import Qt, QTimer, QDate, QLocale, QUrl, QMarginsF
from PyQt6.QtGui import QTextDocument, QPageSize, QDesktopServices, QPageLayout
from PyQt6.QtPrintSupport import QPrinter
from sqlalchemy.orm import sessionmaker
from models import engine, Permit, Commune
from demand_detail_dialog import DemandDetailDialog

Session = sessionmaker(bind=engine)

class EnumerationPage(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        QTimer.singleShot(100, self.load_data)

    def showEvent(self, event):
        super().showEvent(event)
        self.load_data()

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
        title = QLabel("إدارة محاضر التعداد والمعاينة")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #0f172a; border: none;")
        desc = QLabel("قائمة جميع الطلبات والوصول لبيانات التعداد والمعاينة الخاصة بها.")
        desc.setStyleSheet("font-size: 14px; color: #64748b; border: none;")
        title_container.addWidget(title)
        title_container.addWidget(desc)
        header_layout.addLayout(title_container)
        header_layout.addStretch()

        self.total_count_label = QLabel("إجمالي النتائج: 0")
        self.total_count_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #0f172a; border: none;")
        header_layout.addWidget(self.total_count_label)

        card_layout.addLayout(header_layout)
        card_layout.addSpacing(20)

        # Filters
        filter_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("بحث باسم مقدم الطلب...")
        self.search_input.textChanged.connect(self.load_data)
        
        self.status_filter = QComboBox()
        self.status_filter.addItem("الكل", None)
        self.status_filter.addItem("في الانتظار", "Pending")
        self.status_filter.addItem("قيد التحقيق", "Investigation")
        self.status_filter.addItem("مرحلة التعداد", "Enumeration")
        self.status_filter.addItem("انتظار القرار", "AwaitingDecision")
        self.status_filter.addItem("مقبول (مرخص)", "Authorized")
        self.status_filter.addItem("مرفوض", "Rejected")
        self.status_filter.currentIndexChanged.connect(self.load_data)
        
        self.commune_filter = QComboBox()
        self.commune_filter.addItem("كل البلديات", None)
        self.commune_filter.currentIndexChanged.connect(self.load_data)
        self.load_communes_filter()
        
        self.date_from = QDateEdit(QDate(QDate.currentDate().year(), 1, 1))
        self.date_from.setCalendarPopup(True)
        self.date_from.dateChanged.connect(self.load_data)
        
        self.date_to = QDateEdit(QDate.currentDate())
        self.date_to.setCalendarPopup(True)
        self.date_to.dateChanged.connect(self.load_data)
        
        filter_layout.addWidget(self.search_input)
        filter_layout.addWidget(QLabel("الحالة:"))
        filter_layout.addWidget(self.status_filter)
        filter_layout.addWidget(QLabel("البلدية:"))
        filter_layout.addWidget(self.commune_filter)
        filter_layout.addWidget(QLabel("من:"))
        filter_layout.addWidget(self.date_from)
        filter_layout.addWidget(QLabel("إلى:"))
        filter_layout.addWidget(self.date_to)
        
        card_layout.addLayout(filter_layout)
        
        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["ID", "مقدم الطلب", "البلدية", "رقم المحضر", "الحالة", "إجراءات"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        
        card_layout.addWidget(self.table)
        layout.addWidget(self.card)

    def load_communes_filter(self):
        session = Session()
        try:
            communes = session.query(Commune).all()
            for c in sorted(communes, key=lambda x: x.name_ar or ""):
                name = c.name_ar if c.name_ar else c.name
                self.commune_filter.addItem(name, name)
        finally:
            session.close()

    def load_data(self):
        self.table.setRowCount(0)
        session = Session()
        try:
            query = session.query(Permit)
            
            search_text = self.search_input.text().strip()
            if search_text:
                query = query.filter(Permit.applicant_name.ilike(f"%{search_text}%"))
            
            status_val = self.status_filter.currentData()
            if status_val:
                query = query.filter(Permit.status == status_val)
            
            commune_val = self.commune_filter.currentData()
            if commune_val:
                query = query.filter(Permit.commune == commune_val)
            
            # Apply Date Filter
            query = query.filter(
                Permit.submission_date >= self.date_from.date().toPyDate(),
                Permit.submission_date <= self.date_to.date().toPyDate()
            )
            
            permits = query.order_by(Permit.id.desc()).all()
            self.table.setRowCount(len(permits))
            self.total_count_label.setText(f"إجمالي النتائج: {len(permits)}")
            
            for row, permit in enumerate(permits):
                self.table.setItem(row, 0, QTableWidgetItem(str(permit.id)))
                self.table.setItem(row, 1, QTableWidgetItem(permit.applicant_name))
                self.table.setItem(row, 2, QTableWidgetItem(permit.commune or ""))
                self.table.setItem(row, 3, QTableWidgetItem(permit.enumeration_number or ""))

                # Status Selector
                cb_status = QComboBox()
                status_map = {
                    "Pending": "في الانتظار",
                    "Investigation": "تحقيق",
                    "Enumeration": "تعداد",
                    "AwaitingDecision": "انتظار القرار",
                    "Authorized": "مرخص",
                    "Rejected": "مرفوض",
                    "Investigation": "تحقيق"
                }
                for internal, display in status_map.items():
                    cb_status.addItem(display, internal)
                
                cb_status.setCurrentText(status_map.get(permit.status, permit.status))
                cb_status.currentTextChanged.connect(lambda text, pid=permit.id: self.update_status(pid, text))
                self.table.setCellWidget(row, 4, cb_status)
                
                # Actions Container
                actions_container = QWidget()
                actions_layout = QHBoxLayout(actions_container)
                actions_layout.setContentsMargins(0, 0, 0, 0)
                actions_layout.setSpacing(5)

                btn_print_enum = QPushButton("📊")
                btn_print_enum.setToolTip("طباعة محضر التعداد")
                btn_print_enum.setFixedWidth(30)
                btn_print_enum.clicked.connect(lambda checked, pid=permit.id: self.print_pv_denombrement(pid))
                
                btn_print_constat = QPushButton("🔍")
                btn_print_constat.setToolTip("طباعة محضر المعاينة")
                btn_print_constat.setFixedWidth(30)
                btn_print_constat.clicked.connect(lambda checked, pid=permit.id: self.print_pv_reconnaissance(pid))

                btn_open = QPushButton("➜")
                btn_open.setToolTip("فتح التفاصيل")
                btn_open.setFixedWidth(30)
                btn_open.clicked.connect(lambda checked, pid=permit.id: self.open_enumeration(pid))
                
                btn_open.setStyleSheet("""
                    QPushButton {
                        background-color: #f1f5f9;
                        color: #0f172a;
                        padding: 5px 10px;
                        border-radius: 4px;
                    }
                    QPushButton:hover {
                        background-color: #e2e8f0;
                    }
                """)
                
                actions_layout.addWidget(btn_print_enum)
                actions_layout.addWidget(btn_print_constat)
                actions_layout.addWidget(btn_open)
                
                self.table.setCellWidget(row, 5, actions_container)
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في تحميل بيانات التعداد: {str(e)}")
        finally:
            session.close()

    def update_status(self, permit_id, display_status):
        status_map_rev = {
            "في الانتظار": "Pending",
            "تحقيق": "Investigation",
            "تعداد": "Enumeration",
            "انتظار القرار": "AwaitingDecision",
            "مرخص": "Authorized",
            "مرفوض": "Rejected"
        }
        internal_status = status_map_rev.get(display_status)
        if not internal_status: return

        session = Session()
        try:
            permit = session.query(Permit).get(permit_id)
            if permit and permit.status != internal_status:
                permit.status = internal_status
                session.commit()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل تحديث الحالة: {e}")
        finally:
            session.close()

    def open_enumeration(self, permit_id):
        dialog = DemandDetailDialog(permit_id, self)
        # Direct shortcut to the Enumeration Tab (index 3)
        dialog.tabs.setCurrentIndex(3)
        if dialog.exec():
            self.load_data()

    def print_pv_denombrement(self, permit_id):
        # Implementation similar to tab_enumeration logic
        session = Session()
        try:
            permit = session.query(Permit).get(permit_id)
            if not permit or not permit.enumeration_number:
                QMessageBox.warning(self, "تنبيه", "بيانات التعداد غير مكتملة.")
                return
            
            from tab_enumeration import EnumerationTab
            # We can instantiate a dummy tab to use its printing logic if needed, 
            # but for reliability we call it on the dialog
            dialog = DemandDetailDialog(permit_id, self)
            dialog.enumeration_tab.print_pv_denombrement()
        finally:
            session.close()

    def print_pv_reconnaissance(self, permit_id):
        session = Session()
        try:
            permit = session.query(Permit).get(permit_id)
            if not permit or not permit.enumeration_number:
                QMessageBox.warning(self, "تنبيه", "بيانات المعاينة غير مكتملة.")
                return
            
            dialog = DemandDetailDialog(permit_id, self)
            dialog.enumeration_tab.print_pv_reconnaissance()
        finally:
            session.close()