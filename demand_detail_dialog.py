from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTabWidget)
from PyQt6.QtCore import Qt
from sqlalchemy.orm import sessionmaker
from models import engine, Permit

from tab_overview import OverviewTab
from tab_approvals import ApprovalsTab
from tab_investigation import InvestigationTab
from tab_enumeration import EnumerationTab

Session = sessionmaker(bind=engine)

class DemandDetailDialog(QDialog):
    def __init__(self, permit_id, parent=None):
        super().__init__(parent)
        self.permit_id = permit_id
        self.setWindowTitle(f"تفاصيل الطلب #{permit_id}")
        self.resize(800, 600)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        
        self.layout = QVBoxLayout(self)
        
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
        
        self.overview_tab = OverviewTab()
        self.tabs.addTab(self.overview_tab, "نظرة عامة")
        
        self.approvals_tab = ApprovalsTab(self.permit_id, self.refresh_all)
        self.tabs.addTab(self.approvals_tab, "الآراء")
        
        self.investigation_tab = InvestigationTab(self.permit_id, self.refresh_all)
        self.tabs.addTab(self.investigation_tab, "التحقيق")
        
        self.enumeration_tab = EnumerationTab(self.permit_id, self.refresh_all)
        self.tabs.addTab(self.enumeration_tab, "المعاينة")
        
        self.load_data()

    def load_data(self):
        with Session() as session:
            permit = session.query(Permit).get(self.permit_id)
            if not permit: return
            
            # Header
            self.status_label.setText(f"الحالة: {permit.status}")
            
            self.overview_tab.update_data(permit)
            self.approvals_tab.update_data(permit)
            self.investigation_tab.update_data(permit)
            self.enumeration_tab.update_data(permit)

    def refresh_all(self):
        self.load_data()
        if self.parent():
            self.parent().load_data()
