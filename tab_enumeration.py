import re
import os
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QGridLayout, QDateEdit, QLineEdit, QLabel,
                             QTextEdit, QTableWidget, QHeaderView, QHBoxLayout, QComboBox, QCheckBox,
                             QDoubleSpinBox, QSpinBox, QPushButton, QTableWidgetItem, 
                             QMessageBox, QFileDialog, QDialog, QDialogButtonBox, QProgressDialog, QAbstractItemView)
from PyQt6.QtGui import QTextDocument, QPageSize, QDesktopServices, QPageLayout
from PyQt6.QtPrintSupport import QPrinter
from PyQt6.QtCore import Qt, QDate, QUrl, QMarginsF, QLocale
from sqlalchemy.orm import sessionmaker
from models import engine, Permit, EnumerationSubject

Session = sessionmaker(bind=engine)

class AddSubjectDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("إضافة صنف جديد")
        self.setModal(True)
        layout = QVBoxLayout(self)
        
        form_layout = QGridLayout()
        form_layout.setSpacing(10)
        
        self.species_combo = QComboBox()
        self.species_combo.setEditable(True)
        self.species_combo.addItems([
            "صنوبر حلبي",   "سرو",  "أكاسيا", "حور", "توت",
             "زيتون بري", "النشمي",  "كاليبتوس"
        ])
        self.species_combo.setPlaceholderText("الصنف")
        
        self.diameter_spin = QSpinBox()
        self.diameter_spin.setPrefix("Ø ")
        self.diameter_spin.setMaximum(200)
        self.diameter_spin.setSingleStep(5)
        
        self.height_spin = QSpinBox()
        self.height_spin.setPrefix("H ")
        self.height_spin.setMaximum(100)
        
        self.count_spin = QSpinBox()
        self.count_spin.setPrefix("N ")
        self.count_spin.setMaximum(10000)
        
        self.operation_combo = QComboBox()
        self.operation_combo.addItems(["قطع", "زبر", "تقليم"])
        
        self.etat_combo = QComboBox()
        self.etat_combo.addItems(["خشب حي", "خشب ميت"])
        
        form_layout.addWidget(QLabel("الصنف:"), 0, 0)
        form_layout.addWidget(self.species_combo, 0, 1)
        form_layout.addWidget(QLabel("القطر (سم):"), 1, 0)
        form_layout.addWidget(self.diameter_spin, 1, 1)
        form_layout.addWidget(QLabel("الارتفاع (م):"), 2, 0)
        form_layout.addWidget(self.height_spin, 2, 1)
        form_layout.addWidget(QLabel("العدد:"), 3, 0)
        form_layout.addWidget(self.count_spin, 3, 1)
        form_layout.addWidget(QLabel("نوع العملية:"), 4, 0)
        form_layout.addWidget(self.operation_combo, 4, 1)
        form_layout.addWidget(QLabel("حالة الخشب:"), 5, 0)
        form_layout.addWidget(self.etat_combo, 5, 1)
        
        layout.addLayout(form_layout)
        
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        
        self.setLayout(layout)

class EnumerationTab(QWidget):
    def __init__(self, permit_id, refresh_callback):
        super().__init__()
        self.permit_id = permit_id
        self.refresh_callback = refresh_callback
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        grid_layout = QGridLayout()
        grid_layout.setSpacing(15)
        
        self.enum_date = QDateEdit(QDate.currentDate()); self.enum_date.setCalendarPopup(True)
        self.enum_number = QLineEdit()
        self.enum_number.setPlaceholderText("001/YYYY")
        
        # PV Number Generation Button
        self.btn_gen_pv = QPushButton("↺")
        self.btn_gen_pv.setToolTip("توليد رقم تلقائي")
        self.btn_gen_pv.setFixedWidth(30)
        self.btn_gen_pv.clicked.connect(self.generate_pv_number)
        
        pv_layout = QHBoxLayout()
        pv_layout.setContentsMargins(0, 0, 0, 0)
        pv_layout.addWidget(self.enum_number)
        pv_layout.addWidget(self.btn_gen_pv)
        
        self.enum_address = QTextEdit(); self.enum_address.setMaximumHeight(50)
        
        self.btn_fill_addr = QPushButton("📍")
        self.btn_fill_addr.setToolTip("تعبئة العنوان تلقائياً")
        self.btn_fill_addr.setFixedWidth(30)
        self.btn_fill_addr.clicked.connect(self.autofill_address)
        
        self.enum_duration = QLineEdit()
        
        self.enum_constat = QTextEdit(); self.enum_constat.setMaximumHeight(80)
        
        # Agents: Combo for presets + TextEdit for multiple/custom
        self.enum_agents = QTextEdit(); self.enum_agents.setMaximumHeight(50)
        self.agents_combo = QComboBox()
        self.agents_combo.addItems([
            "رئيس مقاطعة الغابات سيدي علي بن يوب",
            "رئيس اقليم الغابات سيدي علي بن يوب",
            "رئيس فرز الغابات سيدي علي بن يوب ",
            "رئيس فرز الغابات سيدي علي بوسيدي",
            "رئيس فرز الغابات بن باديس  ",
            "رئيس فرز الغابات بوخنفيس"
        ])
        self.agents_combo.setPlaceholderText("اختر لإضافة عون...")
        self.agents_combo.setCurrentIndex(-1)
        self.agents_combo.activated.connect(self.add_agent_from_combo)
        
        # Row 0
        grid_layout.addWidget(QLabel("تاريخ المعاينة:"), 0, 0); grid_layout.addWidget(self.enum_date, 0, 1)
        grid_layout.addWidget(QLabel("رقم محضر المعاينة:"), 0, 2); grid_layout.addLayout(pv_layout, 0, 3)
        
        # Row 1
        addr_layout = QHBoxLayout()
        addr_layout.setContentsMargins(0, 0, 0, 0)
        addr_layout.addWidget(self.enum_address)
        addr_layout.addWidget(self.btn_fill_addr)
        grid_layout.addWidget(QLabel("العنوان:"), 1, 0); grid_layout.addLayout(addr_layout, 1, 1, 1, 3)
        
        # Row 2
        grid_layout.addWidget(QLabel("مدة التدخل (عدد الأيام):"), 2, 0); grid_layout.addWidget(self.enum_duration, 2, 1)
        
        # Row 3
        grid_layout.addWidget(QLabel("محضر المعاينة:"), 3, 0); grid_layout.addWidget(self.enum_constat, 3, 1, 1, 3)
        
        # Row 4
        grid_layout.addWidget(QLabel("الأعوان الحاضرون:"), 4, 0)
        agents_layout = QHBoxLayout()
        agents_layout.addWidget(self.agents_combo)
        agents_layout.addWidget(self.enum_agents)
        grid_layout.addLayout(agents_layout, 4, 1, 1, 3)

        layout.addLayout(grid_layout)

        layout.addWidget(QLabel("جدول التعداد:"))
        self.subjects_table = QTableWidget()
        self.subjects_table.setColumnCount(12)
        self.subjects_table.setHorizontalHeaderLabels(["الصنف", "القطر (سم)", "الارتفاع (م)", "العدد", "خشب عمل (م³)", "خشب صناعي (م³)", "خشب تدفئة", "أعمدة", "أعمدة ص", "نوع العملية", "حالة الخشب", ""])
        self.subjects_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.subjects_table.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.subjects_table.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked | QAbstractItemView.EditTrigger.EditKeyPressed)
        layout.addWidget(self.subjects_table)

        btn_add_sub = QPushButton("إضافة صنف")
        btn_add_sub.clicked.connect(self.open_add_subject_dialog)
        layout.addWidget(btn_add_sub)
        
        action_layout = QHBoxLayout()
        btn_save = QPushButton("حفظ المعاينة")
        btn_save.clicked.connect(self.save_enumeration)
        btn_print_denombrement = QPushButton("طباعة محضر التعداد (PDF)")
        btn_print_denombrement.clicked.connect(self.print_pv_denombrement)
        btn_print_reconnaissance = QPushButton("طباعة محضر المعاينة (PDF)")
        btn_print_reconnaissance.clicked.connect(self.print_pv_reconnaissance)
        
        action_layout.addWidget(btn_save); action_layout.addWidget(btn_print_denombrement)
        action_layout.addWidget(btn_print_reconnaissance)
        layout.addLayout(action_layout)
        layout.addStretch()

    def update_data(self, permit):
        if not permit: return
        if permit.enumeration_date: self.enum_date.setDate(permit.enumeration_date)
        
        if permit.enumeration_number:
            self.enum_number.setText(permit.enumeration_number)
        else:
            self.generate_pv_number()
            
        self.enum_address.setText(permit.address or "")
        self.enum_duration.setText(permit.intervention_duration or "")
        self.enum_constat.setText(permit.constat or "")
        self.enum_agents.setText(permit.present_agents or "")
        
        self.subjects_table.setRowCount(0)
        for sub in permit.subjects: self.add_subject_row(sub)

    def generate_pv_number(self):
        current_year = QDate.currentDate().year()
        with Session() as session:
            # Find max number for current year to avoid collisions
            permits = session.query(Permit.enumeration_number).filter(Permit.enumeration_number.like(f"%/{current_year}")).all()
            
            max_num = 0
            for (num_str,) in permits:
                if num_str:
                    try:
                        val = int(num_str.split('/')[0])
                        if val > max_num: max_num = val
                    except ValueError:
                        pass
            
            self.enum_number.setText(f"{max_num + 1:03d}/{current_year}")

    def autofill_address(self):
        with Session() as session:
            permit = session.query(Permit).get(self.permit_id)
            if permit and permit.commune:
                self.enum_address.setText(f"غابة ... ، بلدية {permit.commune}")

    def add_agent_from_combo(self, index):
        text = self.agents_combo.itemText(index)
        current_text = self.enum_agents.toPlainText()
        if current_text:
            self.enum_agents.setPlainText(current_text + "، " + text)
        else:
            self.enum_agents.setPlainText(text)

    def open_add_subject_dialog(self):
        dialog = AddSubjectDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            species = dialog.species_combo.currentText().strip()
            dia = dialog.diameter_spin.value()
            h = dialog.height_spin.value()
            count = dialog.count_spin.value()
            operation = dialog.operation_combo.currentText()
            etat = dialog.etat_combo.currentText()
            if species and dia > 0 and h > 0 and count > 0:
                self.add_subject_row(species=species, dia=dia, h=h, count=count, operation=operation, etat=etat)
            else:
                QMessageBox.warning(self, "تحذير", "يرجى ملء جميع الحقول بشكل صحيح.")

    def add_subject_row(self, subject_data=None, species=None, dia=None, h=None, count=None, operation=None, etat=None):
        row = self.subjects_table.rowCount()
        self.subjects_table.insertRow(row)
        if subject_data:
            species = subject_data.species; dia = subject_data.diameter; h = subject_data.height; count = subject_data.count
            v_bo = subject_data.vol_bo; v_bi = subject_data.vol_bi; v_bc = subject_data.vol_bc; perches = subject_data.perches; perchettes = subject_data.perchettes
            operation_type = getattr(subject_data, 'operation_type', "قطع")
            etat_de_bois = getattr(subject_data, 'etat_de_bois', "خشب حي")
        else:
            radius = (dia / 100) / 2; vol_total = 3.14159 * (radius ** 2) * h * count
            v_bo = round(vol_total, 4) if dia > 20 else 0; v_bi = round(vol_total, 4) if 0 < dia <= 20 else 0; v_bc = 0; perches = 0; perchettes = 0
            operation_type = operation or "قطع"
            etat_de_bois = etat or "خشب حي"

        item0 = QTableWidgetItem(species)
        item0.setFlags(item0.flags() | Qt.ItemFlag.ItemIsEditable)
        self.subjects_table.setItem(row, 0, item0)
        
        item1 = QTableWidgetItem(str(dia))
        item1.setFlags(item1.flags() | Qt.ItemFlag.ItemIsEditable)
        self.subjects_table.setItem(row, 1, item1)
        
        item2 = QTableWidgetItem(str(h))
        item2.setFlags(item2.flags() | Qt.ItemFlag.ItemIsEditable)
        self.subjects_table.setItem(row, 2, item2)
        
        item3 = QTableWidgetItem(str(count))
        item3.setFlags(item3.flags() | Qt.ItemFlag.ItemIsEditable)
        self.subjects_table.setItem(row, 3, item3)
        
        item4 = QTableWidgetItem(str(v_bo))
        item4.setFlags(item4.flags() | Qt.ItemFlag.ItemIsEditable)
        self.subjects_table.setItem(row, 4, item4)
        
        item5 = QTableWidgetItem(str(v_bi))
        item5.setFlags(item5.flags() | Qt.ItemFlag.ItemIsEditable)
        self.subjects_table.setItem(row, 5, item5)
        
        item6 = QTableWidgetItem(str(v_bc))
        item6.setFlags(item6.flags() | Qt.ItemFlag.ItemIsEditable)
        self.subjects_table.setItem(row, 6, item6)
        
        item7 = QTableWidgetItem(str(perches))
        item7.setFlags(item7.flags() | Qt.ItemFlag.ItemIsEditable)
        self.subjects_table.setItem(row, 7, item7)
        
        item8 = QTableWidgetItem(str(perchettes))
        item8.setFlags(item8.flags() | Qt.ItemFlag.ItemIsEditable)
        self.subjects_table.setItem(row, 8, item8)
        
        item9 = QTableWidgetItem(operation_type)
        item9.setFlags(item9.flags() | Qt.ItemFlag.ItemIsEditable)
        self.subjects_table.setItem(row, 9, item9)
        
        item10 = QTableWidgetItem(etat_de_bois)
        item10.setFlags(item10.flags() | Qt.ItemFlag.ItemIsEditable)
        self.subjects_table.setItem(row, 10, item10)
        
        btn_del = QPushButton("X"); btn_del.setStyleSheet("color: red; font-weight: bold;")
        btn_del.clicked.connect(self.delete_subject_row)
        self.subjects_table.setCellWidget(row, 11, btn_del)

    def delete_subject_row(self):
        sender = self.sender()
        for row in range(self.subjects_table.rowCount()):
            if self.subjects_table.cellWidget(row, 11) == sender:
                self.subjects_table.removeRow(row)
                break

    def save_enumeration(self):
        pv_number = self.enum_number.text().strip()

        # Validation: Format (XXX/YYYY)
        if not re.match(r'^\d{3}/\d{4}$', pv_number):
            QMessageBox.warning(self, "تنبيه", "رقم المحضر يجب أن يكون بالصيغة 'XXX/YYYY' (مثال: 001/2026).")
            return

        with Session() as session:
            # Validation: Uniqueness
            existing = session.query(Permit).filter(Permit.enumeration_number == pv_number).first()
            if existing and existing.id != self.permit_id:
                QMessageBox.warning(self, "تنبيه", f"رقم المحضر '{pv_number}' مستخدم بالفعل لطلب آخر.")
                return

            permit = session.query(Permit).get(self.permit_id)
            permit.enumeration_date = self.enum_date.date().toPyDate()
            permit.enumeration_number = pv_number
            permit.address = self.enum_address.toPlainText()
            permit.intervention_duration = self.enum_duration.text()
            permit.operation_type = "قطع"
            permit.constat = self.enum_constat.toPlainText()
            permit.present_agents = self.enum_agents.toPlainText()
            
            for sub in permit.subjects: session.delete(sub)
            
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
                    perchettes=int(self.subjects_table.item(row, 8).text()),
                    operation_type=self.subjects_table.item(row, 9).text(),
                    etat_de_bois=self.subjects_table.item(row, 10).text()
                )
                session.add(new_sub)
            permit.status = "AwaitingDecision"
            session.commit()
            QMessageBox.information(self, "نجاح", "تم حفظ المعاينة.")
        self.refresh_callback()

    def print_pv_denombrement(self):
        pv_num = self.enum_number.text().replace('/', '_')
        file_path = f"محضر_التعداد_{pv_num}.pdf"
        
        # Logo Path
        logo_path = os.path.abspath(os.path.join(os.path.dirname(__file__), 'assets', 'logo.png'))
        logo_path = logo_path.replace('\\', '/')

        progress = QProgressDialog("جاري إنشاء ملف PDF...", "إلغاء", 0, 0, self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.show()

        with Session() as session:
            permit = session.query(Permit).get(self.permit_id)
            if not permit:
                progress.close()
                return

            # Data Preparation
            subjects = permit.subjects
            
            # Totals
            total_count = sum(s.count for s in subjects)
            total_vbo = sum(s.vol_bo for s in subjects)
            total_vbi = sum(s.vol_bi for s in subjects)
            total_vbc = sum(s.vol_bc for s in subjects)
            total_perches = sum(s.perches for s in subjects)
            total_perchettes = sum(s.perchettes for s in subjects)

            # Totals by Species
            species_stats = {}
            for s in subjects:
                if s.species not in species_stats:
                    species_stats[s.species] = {
                        'count': 0, 'vbo': 0.0, 'vbi': 0.0, 'vbc': 0.0, 'perches': 0, 'perchettes': 0
                    }
                species_stats[s.species]['count'] += s.count
                species_stats[s.species]['vbo'] += s.vol_bo
                species_stats[s.species]['vbi'] += s.vol_bi
                species_stats[s.species]['vbc'] += s.vol_bc
                species_stats[s.species]['perches'] += s.perches
                species_stats[s.species]['perchettes'] += s.perchettes

            # Dates and Strings
            locale = QLocale(QLocale.Language.Arabic, QLocale.Country.Algeria)
            pv_date_str = locale.toString(self.enum_date.date(), QLocale.FormatType.LongFormat)
            commune_ar = permit.commune 
            circonscription_ar = permit.circonscription
            
            # HTML Construction
            
            # Rows for subjects grouped by species
            rows_html = ""
            grouped = {}
            for s in subjects:
                sp = s.species
                if sp not in grouped:
                    grouped[sp] = []
                grouped[sp].append(s)
            
            global_idx = 1
            for sp, subs in grouped.items():
                for s in subs:
                    rows_html += f"""
                    <tr>
                        <td style="border: 1px solid black; padding: 5px; text-align: center;">{global_idx}</td>
                        <td style="border: 1px solid black; padding: 5px; text-align: center;">{s.species}</td>
                        <td style="border: 1px solid black; padding: 5px; text-align: center;">{int(s.diameter)}</td>
                        <td style="border: 1px solid black; padding: 5px; text-align: center;">{int(s.height)}</td>
                        <td style="border: 1px solid black; padding: 5px; text-align: center;">{s.count}</td>
                        <td style="border: 1px solid black; padding: 5px; text-align: center;">{s.vol_bo:.3f}</td>
                        <td style="border: 1px solid black; padding: 5px; text-align: center;">{s.vol_bi:.3f}</td>
                        <td style="border: 1px solid black; padding: 5px; text-align: center;">{s.vol_bc:.0f}</td>
                        <td style="border: 1px solid black; padding: 5px; text-align: center;">{s.perches}</td>
                        <td style="border: 1px solid black; padding: 5px; text-align: center;">{s.perchettes}</td>
                        <td style="border: 1px solid black; padding: 5px; text-align: center;">{getattr(s, 'operation_type', 'قطع')}</td>
                        <td style="border: 1px solid black; padding: 5px; text-align: center;">{getattr(s, 'etat_de_bois', 'خشب حي')}</td>
                    </tr>
                    """
                    global_idx += 1
                
                # Subtotal for species
                stats = species_stats[sp]
                rows_html += f"""
                <tr style="font-weight: bold; background-color: #e0e0e0;">
                    <td colspan="4" style="border: 1px solid black; padding: 5px; text-align: center;">مجموع {sp}</td>
                    <td style="border: 1px solid black; padding: 5px; text-align: center;">{stats['count']}</td>
                    <td style="border: 1px solid black; padding: 5px; text-align: center;">{stats['vbo']:.3f}</td>
                    <td style="border: 1px solid black; padding: 5px; text-align: center;">{stats['vbi']:.3f}</td>
                    <td style="border: 1px solid black; padding: 5px; text-align: center;">{stats['vbc']:.0f}</td>
                    <td style="border: 1px solid black; padding: 5px; text-align: center;">{stats['perches']}</td>
                    <td style="border: 1px solid black; padding: 5px; text-align: center;">{stats['perchettes']}</td>
                    <td style="border: 1px solid black; padding: 5px; text-align: center;"></td>
                    <td style="border: 1px solid black; padding: 5px; text-align: center;"></td>
                </tr>
                """
            
            # Total Row
            rows_html += f"""
            <tr style="font-weight: bold;">
                <td colspan="12" style="border: 1px solid black; padding: 5px; text-align: center; font-size: 10pt;">المجموع - العدد: {total_count}, خشب عملي: {total_vbo:.3f} م³, صناعي: {total_vbi:.3f} م³, تدفئة: {total_vbc:.0f} ستار, أعمدة: {total_perches}, صغيرة: {total_perchettes}</td>
            </tr>
            """

            # Species Breakdown HTML
            species_html = ""
            for sp, stats in species_stats.items():
                species_html += f"""
                <div style="margin-top: 10px;">
                    <h4 style="text-decoration: underline; margin: 0;">{sp}</h4>
                    <ul style="margin: 5px 0; list-style-type: none; padding: 0;">
                        <li>حطب العمل: {stats['vbo']:.3f} م³</li>
                        <li>الحطب الصناعي: {stats['vbi']:.3f} م³</li>
                        <li>حطب التدفئة: {stats['vbc']:.0f} ستار</li>
                        <li>أعمدة: {stats['perches']}</li>
                        <li>أعمدة صغيرة: {stats['perchettes']}</li>
                    </ul>
                </div>
                """

            # Full HTML
            html_content = f"""
            <html dir="rtl">
            <head>
                <style>
                    body {{ font-family: 'Sakkal Majalla', 'Arial'; font-size: 10pt; }}
                    table {{ width: 100%; border-collapse: collapse; table-layout: fixed; }}
                    td {{ vertical-align: top; }}
                    .header-text {{ text-align: center; font-size: 12pt; }}
                    .bordered-table td, .bordered-table th {{ border: 1px solid black; padding: 3px; text-align: center; font-size: 9pt; }}
                    .sidebar {{ width: 20%; border: 1px solid black; padding: 2px; text-align: center; font-size: 9pt; font-family: 'Sakkal Majalla', 'Arial'; }}
                    .main-content {{ width: 80%; padding: 8px; font-size: 10pt; }}
                </style>
            </head>
            <body>
                <!-- Page 1 -->
                <table style="width: 100%;">
                    <tr>
                        <td class="main-content">
                            <table style="width: 100%; margin-bottom: 10px;">
                                <tr>
                                    <td style="width: 20%; text-align: left; vertical-align: top;">
                                        <img src="{logo_path}" width="75" height="75" />
                                    </td>
                                    <td style="width: 60%; text-align: center; vertical-align: top;">
                                        <div class="header-text" style="font-size: 12pt;">الجمهورية الجزائرية الديمقراطية الشعبية</div>
                                        <div class="header-text" style="font-size: 10pt;">République Algérienne démocratique et populaire</div>
                                        <div class="header-text" style="font-size: 12pt; margin-top: 10px;">وزارة الفلاحة و التنمية الريفية</div>
                                        <div class="header-text" style="font-size: 12pt;">ادارة الغابات</div>
                                        <div class="header-text" style="font-size: 10pt;">Administration des Forêts</div>
                                    </td>
                                    <td style="width: 20%;"></td>
                                </tr>
                            </table>
                            
                            <div style="text-align: center; margin-top: 20px;">بلدية : {commune_ar}</div>
                            
                            <div style="margin-top: 20px; direction: ltr; text-align: left;">De (01) ........................</div>
                            
                            <div style="margin-top: 10px;">
                                في {pv_date_str} نحن، {self.enum_agents.toPlainText()}، قمنا بالتنقل إلى {self.enum_address.toPlainText()} بـ {commune_ar} حيث تم معاينة {self.enum_constat.toPlainText()}.
                            </div>
                            
                            <div style="margin-top: 10px;">تم التعداد في الجدول التالي:</div>
                            
                            <table class="bordered-table" style="margin-top: 20px;">
                                <tr style="background-color: #f2f2f2;">
                                    <th style="width: 8%;">رقم الترتيب</th>
                                    <th style="width: 15%;">الصنف</th>
                                    <th style="width: 8%;">القطر (سم)</th>
                                    <th style="width: 8%;">الارتفاع (م)</th>
                                    <th style="width: 8%;">العدد</th>
                                    <th style="width: 10%;">خشب عملي (م³)</th>
                                    <th style="width: 10%;">خشب صناعي (م³)</th>
                                    <th style="width: 10%;">خشب تدفئة (ستار)</th>
                                    <th style="width: 8%;">أعمدة</th>
                                    <th style="width: 8%;">اعمدة صغيرة</th>
                                    <th style="width: 7%;">نوع العملية</th>
                                    <th style="width: 7%;">حالة الخشب</th>
                                </tr>
                                {rows_html}
                            </table>
                            
                            <br><br>
                            <div style="text-align: center; font-size: 12pt;">
                                حرر بـ {circonscription_ar} في {locale.toString(QDate.currentDate(), QLocale.FormatType.LongFormat)}
                            </div>
                        </td>
                        
                        <td class="sidebar">
                            <div style="font-size: 10pt;">محافظة الغابات</div>
                            <div style="font-size: 10pt;">سيدي بلعباس</div>
                            <div style="font-size: 10pt;">مقاطعة الغابات</div>
                            <div style="font-size: 10pt;">{circonscription_ar}</div>
                            <div style="font-size: 9pt; margin-top: 20px;">Circonscription des<br>Forêts de {permit.circonscription}</div>
                            
                            <div style="margin-top: 40px; font-size: 12pt; font-weight: bold;">محضر التعداد</div>
                            <div style="font-size: 10pt; margin-top: 10px;">Procès-verbal de dénombrement</div>
                            
                            <div style="margin-top: 20px;">رقم محضر المعاينة:<br>{self.enum_number.text()}</div>
                            <div style="margin-top: 10px;">تاريخ المعاينة:<br>{pv_date_str}</div>
                            <br><br>
                            <div style="font-size: 10pt; font-weight: bold; text-align: left;">(1)Partiel ou généralou Brise <br>de réserve</div>
                            <div style="font-size: 10pt; font-weight: bold; text-align: left;">(2)Indiquer la naturedes produits</div>
                            <div style="font-size: 10pt; font-weight: bold; text-align: left;">(3)Procés verbal d’adjudication<br>Marche de gré ou Arrêté</div>
                            <div style="font-size: 10pt; font-weight: bold; text-align: left;">(4)Présen- Absent oureprésenté</div>

                        </td>
                    </tr>
                </table>

                <br style="page-break-before: always;">

                <!-- Page 2 -->
                <table style="width: 100%;">
                    <tr>
                        <td class="main-content">
                            <div style="font-size: 10pt;">
                                <div>الحجم الاجمالي</div>
                                {species_html}
                            </div>
                            
                            <div style="margin-top: 20px; font-size: 10pt;">
                                <b>المدة (أيام):</b> {self.enum_duration.text()}
                            </div>
                            
                            <table style="width: 100%; margin-top: 100px;">
                                <tr>
                                    <td style="text-align: left ; width: 50%;">
                                        <div style="font-size: 12pt; font-weight: bold;">رئيس الاقليم</div>
                                    </td>
                                    <td style="text-align: right; width: 50%;">
                                        <div style="font-size: 12pt; font-weight: bold;">رئيس المقاطعة</div>
                                    </td>
                                </tr>
                            </table>
                        </td>
                        
                        <td class="sidebar">
                            <div style="font-size: 10pt;">محافظة الغابات</div>
                            <div style="font-size: 10pt;">سيدي بلعباس</div>
                            <div style="font-size: 10pt;">مقاطعة الغابات</div>
                            <div style="font-size: 10pt;">{circonscription_ar}</div>
                            <div style="font-size: 9pt; margin-top: 20px;">Circonscription des<br>Forêts de {permit.circonscription}</div>

                            <div style="font-size: 10pt; margin-top: 40px; text-align: left; direction: ltr;">
                                Quantité maximale de divers <br>produits qui pourra fournir <br>l'exploitation
                            </div>
                            <div style="font-size: 10pt; margin-top: 20px; text-align: left; direction: ltr;">
                                Conditions auquelles il <br>conviendrait de <br>la surbordonne
                            </div>
                            
                            <div style="margin-top: 20px;">رقم محضر المعاينة:<br>{self.enum_number.text()}</div>
                            <div style="margin-top: 10px;">تاريخ المعاينة:<br>{pv_date_str}</div>
                            
                            <div style="font-size: 10pt; margin-top: 20px; text-align: left; direction: ltr;">
                                délai à fixer pour la<br>vidange
                            </div>
                            <div style="font-size: 10pt; margin-top: 20px; text-align: left; direction: ltr;">
                                Interdiction ou réglementation<br> à imposer pour l'exercice <br>du Paturage
                            </div>
                            <div style="font-size: 10pt; margin-top: 20px; text-align: left; direction: ltr;">
                                conclusion et<br>
                                Résumer les constations <br>du procés Verbal
                            </div>
                            <div style="font-size: 10pt; margin-top: 20px; text-align: left; direction: ltr;">  
                              Formellement la condition <br>d'opposition à l'exploitation <br>demandée 
                            </div>                    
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
            printer.setPageMargins(QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Millimeter)
            
            document.print(printer)
            progress.close()
            QMessageBox.information(self, "نجاح", "تم حفظ ملف PDF بنجاح.")
            QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))

    def print_pv_reconnaissance(self):
        pv_num = self.enum_number.text().replace('/', '_')
        file_path = f"محضر_المعاينة_{pv_num}.pdf"
        
        # Logo Path
        logo_path = os.path.abspath(os.path.join(os.path.dirname(__file__), 'assets', 'logo.png'))
        logo_path = logo_path.replace('\\', '/')

        progress = QProgressDialog("جاري إنشاء ملف PDF...", "إلغاء", 0, 0, self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.show()

        with Session() as session:
            permit = session.query(Permit).get(self.permit_id)
            if not permit:
                progress.close()
                return
            
            # Data Preparation
            locale = QLocale(QLocale.Language.Arabic, QLocale.Country.Algeria)
            pv_date_str = locale.toString(self.enum_date.date(), QLocale.FormatType.LongFormat)
            commune_ar = permit.commune 
            circonscription_ar = permit.circonscription
            submission_date_str = permit.submission_date.strftime("%d/%m/%Y") if permit.submission_date else "....."
            
            # Approvals & Correspondences
            approvals_list_items = ""
            correspondences_html = ""
            
            for approval in permit.approvals:
                if approval.status == 'Approved':
                    approvals_list_items += f"<li>- {approval.service_name}: موافقة</li>"
                    
                    for corr in approval.correspondences:
                        c_date_str = corr.date.strftime("%d/%m/%Y") if corr.date else "....."
                        correspondences_html += f"""
                        <div style="margin-top: 5px;">
                             تبعا لمراسلة {corr.signer_function or '.....'} حسب {corr.number} بتاريخ {c_date_str}.
                        </div>
                        """

            html_content = f"""
            <html dir="rtl">
            <head>
                <style>
                    body {{ font-family: 'Sakkal Majalla', 'Arial', sans-serif; font-size: 10pt; }}
                    table {{ width: 100%; border-collapse: collapse; }}
                    td {{ vertical-align: top; }}
                    .header-text {{ text-align: center; font-size: 12pt; }}
                    .sidebar {{ width: 20%; border: 1px solid black; padding: 2px; text-align: center; font-size: 9pt; font-family: 'Sakkal Majalla', 'Arial'; }}
                    .main-content {{ width: 80%; padding: 8px; font-size: 10pt; }}
                    ul {{ list-style-type: none; padding-right: 20px; }}
                </style>
            </head>
            <body>
                <table style="width: 100%;">
                    <tr>
                        <!-- Main Content (Left) -->
                        <td class="main-content">
                            <table style="width: 100%; margin-bottom: 10px;">
                                <tr>
                                    <td style="width: 20%; text-align: left; vertical-align: top;">
                                        <img src="{logo_path}" width="75" height="75" />
                                    </td>
                                    <td style="width: 60%; text-align: center; vertical-align: top;">
                                        <div class="header-text" style="font-size: 12pt;">الجمهورية الجزائرية الديمقراطية الشعبية</div>
                                        <div class="header-text" style="font-size: 10pt;">République Algérienne démocratique et populaire</div>
                                        <div class="header-text" style="font-size: 12pt; margin-top: 10px;">وزارة الفلاحة و التنمية الريفية</div>
                                        <div class="header-text" style="font-size: 12pt;">ادارة الغابات</div>
                                        <div class="header-text" style="font-size: 10pt;">Administration des Forêts</div>
                                    </td>
                                    <td style="width: 20%;"></td>
                                </tr>
                            </table>
                            <div class="header-text" style="font-size: 10pt; margin-top: 10px;">بلدية : {commune_ar}</div>
                            <div class="header-text" style="font-size: 10pt;">Procès-verbal de reconnaissance<br>(de bois particulier à exploiter)</div>
                            
                            <div style="margin-top: 30px; padding: 0 20px; line-height: 1.8;">
                                <div>
                                    تبعا للإرسال رقم {permit.dispatch_number or '.....'} بتاريخ {submission_date_str} الخاص بالسيد {permit.applicant_name} المتعلق ب {permit.subject_type}.
                                </div>
                                
                                <div style="margin-top: 10px;">
                                    وبعد أخذ رأي المصالح المعنية:
                                    <ul>
                                        {approvals_list_items}
                                    </ul>
                                </div>

                                <div style="margin-top: 10px;">
                                    {correspondences_html}
                                </div>
                                
                                <div style="margin-top: 10px;">
                                    في {pv_date_str} نحن {self.enum_agents.toPlainText()}، قمنا بالتنقل إلى {self.enum_address.toPlainText()} بـ {commune_ar} حيث تم معاينة {self.enum_constat.toPlainText()}.
                                </div>
                            </div>
                            
                            <br><br><br>
                            <div style="text-align: center; font-size: 12pt;">
                                حرر بـ {circonscription_ar} في {locale.toString(QDate.currentDate(), QLocale.FormatType.LongFormat)}
                            </div>
                        </td>
                        
                        <!-- Sidebar (Right) -->
                        <td class="sidebar">
                            <div style="font-size: 10pt;">محافظة الغابات</div>
                            <div style="font-size: 10pt;">سيدي بلعباس</div>
                            <div style="font-size: 10pt;">مقاطعة الغابات</div>
                            <div style="font-size: 10pt;">{circonscription_ar}</div>
                            <div style="font-size: 9pt; margin-top: 20px;">Circonscription des<br>Forêts de {permit.circonscription}</div>
                            
                            <div style="margin-top: 40px; font-size: 12pt; font-weight: bold;">محضر المعاينة</div>
                            <div style="font-size: 10pt; margin-top: 10px;">Procès-verbal de reconnaissance</div>
                            
                            <div style="margin-top: 20px;">رقم محضر المعاينة:<br>{self.enum_number.text()}</div>
                            <div style="margin-top: 10px;">تاريخ المعاينة:<br>{pv_date_str}</div>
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
            printer.setPageMargins(QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Millimeter)
            document.print(printer)
            progress.close()
            QMessageBox.information(self, "نجاح", "تم حفظ ملف PDF بنجاح.")
            QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))