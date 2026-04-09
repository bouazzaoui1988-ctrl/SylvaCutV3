from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                             QDateEdit, QPushButton, QTableWidget, QTableWidgetItem, 
                             QHeaderView, QGroupBox, QComboBox, QMessageBox, QDialog,
                             QDoubleSpinBox, QSpinBox, QScrollArea, QFrame, QFileDialog)
from PyQt6.QtCore import Qt, QDate, QUrl, QMarginsF
from PyQt6.QtGui import QTextDocument, QPageSize, QDesktopServices, QPageLayout
from PyQt6.QtPrintSupport import QPrinter
from sqlalchemy.orm import sessionmaker
from models import engine, Permit, FicheNavette, VolumeExploite

Session = sessionmaker(bind=engine)

class FicheNavetteDialog(QDialog):
    def __init__(self, permit_id, fiche_id=None, parent=None):
        super().__init__(parent)
        self.permit_id = permit_id
        self.fiche_id = fiche_id
        self.setWindowTitle("إضافة/تعديل بطاقة نقل")
        self.resize(900, 600)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        
        self.init_ui()
        if fiche_id:
            self.load_data()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # General Info
        info_group = QGroupBox("معلومات عامة")
        grid = QHBoxLayout()
        
        self.input_num = QLineEdit(); self.input_num.setPlaceholderText("رقم البطاقة")
        self.lbl_year = QLabel(f"/{QDate.currentDate().year()}")
        num_layout = QHBoxLayout(); num_layout.addWidget(self.input_num); num_layout.addWidget(self.lbl_year)
        
        self.input_date = QDateEdit(QDate.currentDate()); self.input_date.setCalendarPopup(True)
        self.input_permis = QLineEdit(); self.input_permis.setPlaceholderText("رقم رخصة التنقل")
        self.input_ouvriers = QSpinBox(); self.input_ouvriers.setRange(0, 100)
        
        grid.addWidget(QLabel("رقم البطاقة:")); grid.addLayout(num_layout)
        grid.addWidget(QLabel("التاريخ:")); grid.addWidget(self.input_date)
        grid.addWidget(QLabel("رخصة التنقل:")); grid.addWidget(self.input_permis)
        grid.addWidget(QLabel("عدد العمال:")); grid.addWidget(self.input_ouvriers)
        
        info_group.setLayout(grid)
        layout.addWidget(info_group)
        
        # Transport Info
        trans_group = QGroupBox("معلومات النقل")
        t_grid = QHBoxLayout()
        
        self.input_dest = QComboBox(); self.input_dest.setEditable(True)
        self.input_dest.addItems(["Blida", "Sig", "Ras El Ain Amirouche", "Amarnas"])
        
        self.input_type = QComboBox(); self.input_type.setEditable(True)
        self.input_type.addItems(["Renault", "Hyundai", "Isuzu", "GMC", "Sonacome"])
        
        self.input_matricule = QLineEdit(); self.input_matricule.setPlaceholderText("لوحة الترقيم")
        
        t_grid.addWidget(QLabel("الوجهة:")); t_grid.addWidget(self.input_dest)
        t_grid.addWidget(QLabel("نوع الشاحنة:")); t_grid.addWidget(self.input_type)
        t_grid.addWidget(QLabel("الترقيم:")); t_grid.addWidget(self.input_matricule)
        
        trans_group.setLayout(t_grid)
        layout.addWidget(trans_group)
        
        # Volumes Table
        layout.addWidget(QLabel("الأحجام المستغلة:"))
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels(["النوع", "حالة الخشب", "خشب عمل (م³)", "خشب صناعي (م³)", "خشب تدفئة (ستار)", "أعمدة", "أعمدة ص", ""])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout.addWidget(self.table)
        
        btn_add_row = QPushButton("إضافة صف")
        btn_add_row.clicked.connect(self.add_volume_row)
        layout.addWidget(btn_add_row)
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_save = QPushButton("حفظ")
        btn_save.clicked.connect(self.save)
        btn_cancel = QPushButton("إلغاء")
        btn_cancel.clicked.connect(self.reject)
        
        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)
        
        # Load species options
        self.species_options = []
        self.load_species()
        
        if not self.fiche_id:
            self.add_volume_row()

    def load_species(self):
        session = Session()
        try:
            permit = session.query(Permit).get(self.permit_id)
            if permit:
                self.species_options = sorted(list(set([s.species for s in permit.subjects if s.species])))
                if not self.species_options:
                    self.species_options = [
                        "صنوبر حلبي", "سرو", "أكاسيا", "حور", "توت",
                        "زيتون بري", "النشمي", "كاليبتوس"
                    ]
                self.etat_de_bois_options = sorted(list(set([s.etat_de_bois for s in permit.subjects if s.etat_de_bois])))
                if not self.etat_de_bois_options: # Fallback if no specific states are found
                    self.etat_de_bois_options = ["خشب حي", "خشب ميت", "حطب"] # Common states

        finally:
            session.close()

    def add_volume_row(self, data=None):
        row = self.table.rowCount()
        self.table.insertRow(row)
        
        cb_species = QComboBox()
        cb_species.setEditable(True)
        cb_species.addItems(self.species_options)
        if data: cb_species.setCurrentText(data.species)

        cb_etat = QComboBox()
        cb_etat.setEditable(True)
        cb_etat.addItems(self.etat_de_bois_options)
        if data: cb_etat.setCurrentText(data.etat_de_bois or "")
        
        sb_bo = QDoubleSpinBox(); sb_bo.setRange(0, 1000); sb_bo.setDecimals(3)
        if data: sb_bo.setValue(data.vol_bo)
        
        sb_bi = QDoubleSpinBox(); sb_bi.setRange(0, 1000); sb_bi.setDecimals(3)
        if data: sb_bi.setValue(data.vol_bi)
        
        sb_bc = QDoubleSpinBox(); sb_bc.setRange(0, 1000); sb_bc.setDecimals(1)
        if data: sb_bc.setValue(data.vol_bc)
        
        sb_p = QSpinBox(); sb_p.setRange(0, 10000)
        if data: sb_p.setValue(data.perches)
        
        sb_pt = QSpinBox(); sb_pt.setRange(0, 10000)
        if data: sb_pt.setValue(data.perchettes)
        
        btn_del = QPushButton("X"); btn_del.setStyleSheet("color: red; font-weight: bold;")
        btn_del.clicked.connect(lambda: self.table.removeRow(row))
        
        self.table.setCellWidget(row, 0, cb_species)
        self.table.setCellWidget(row, 1, cb_etat)
        self.table.setCellWidget(row, 2, sb_bo)
        self.table.setCellWidget(row, 3, sb_bi)
        self.table.setCellWidget(row, 4, sb_bc)
        self.table.setCellWidget(row, 5, sb_p)
        self.table.setCellWidget(row, 6, sb_pt)
        self.table.setCellWidget(row, 7, btn_del)

    def load_data(self):
        session = Session()
        try:
            fiche = session.query(FicheNavette).get(self.fiche_id)
            if not fiche: return
            
            self.input_num.setText(fiche.numero_fiche.split('/')[0] if '/' in fiche.numero_fiche else fiche.numero_fiche)
            self.input_date.setDate(fiche.date)
            self.input_permis.setText(fiche.numero_permis_colportage)
            self.input_ouvriers.setValue(fiche.nombre_ouvriers)
            self.input_dest.setCurrentText(fiche.destination_camion)
            self.input_type.setCurrentText(fiche.type_camion)
            self.input_matricule.setText(fiche.matricule_camion)
            
            self.table.setRowCount(0)
            for vol in fiche.volumes:
                self.add_volume_row(vol)
        finally:
            session.close()

    def save(self):
        if not self.input_num.text():
            QMessageBox.warning(self, "تنبيه", "رقم البطاقة مطلوب.")
            return
            
        full_num = f"{self.input_num.text()}{self.lbl_year.text()}"
        
        session = Session()
        try:
            if self.fiche_id:
                fiche = session.query(FicheNavette).get(self.fiche_id)
                # Clear existing volumes
                for v in fiche.volumes: session.delete(v)
            else:
                fiche = FicheNavette(permit_id=self.permit_id)
                session.add(fiche)
            
            fiche.numero_fiche = full_num
            fiche.date = self.input_date.date().toPyDate()
            fiche.numero_permis_colportage = self.input_permis.text()
            fiche.nombre_ouvriers = self.input_ouvriers.value()
            fiche.destination_camion = self.input_dest.currentText()
            fiche.type_camion = self.input_type.currentText()
            fiche.matricule_camion = self.input_matricule.text()
            
            session.flush() # Get ID
            
            for row in range(self.table.rowCount()):
                new_vol = VolumeExploite(
                    fiche_id=fiche.id,
                    species=self.table.cellWidget(row, 0).currentText(),
                    etat_de_bois=self.table.cellWidget(row, 1).currentText(),
                    vol_bo=self.table.cellWidget(row, 2).value(),
                    vol_bi=self.table.cellWidget(row, 3).value(),
                    vol_bc=self.table.cellWidget(row, 4).value(),
                    perches=self.table.cellWidget(row, 5).value(),
                    perchettes=self.table.cellWidget(row, 6).value()
                )
                session.add(new_vol)
            
            session.commit()
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))
        finally:
            session.close()

class TimberTab(QWidget):
    def __init__(self, permit_id):
        super().__init__()
        self.permit_id = permit_id
        self.init_ui()
        self.load_data()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Summary Card
        self.summary_group = QGroupBox("ملخص حالة الاستغلال")
        self.summary_table = QTableWidget()
        self.summary_table.setColumnCount(5)
        self.summary_table.setHorizontalHeaderLabels(["النوع", "حالة الخشب", "المقرر (المخطط)", "المستغل (المنجز)", "المتبقي"])
        self.summary_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.summary_table.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.summary_table.setFixedHeight(200)
        
        sum_layout = QVBoxLayout()
        sum_layout.addWidget(self.summary_table)
        self.summary_group.setLayout(sum_layout)
        layout.addWidget(self.summary_group)
        
        # Fiches List
        list_header = QHBoxLayout()
        list_header.addWidget(QLabel("قائمة بطاقات النقل"))
        btn_add = QPushButton("إضافة بطاقة")
        btn_add.clicked.connect(self.add_fiche)
        list_header.addStretch()
        list_header.addWidget(btn_add)
        layout.addLayout(list_header)
        
        self.fiches_table = QTableWidget()
        self.fiches_table.setColumnCount(8)
        self.fiches_table.setHorizontalHeaderLabels(["رقم البطاقة", "التاريخ", "الأنواع", "خشب عمل", "خشب صناعي", "خشب تدفئة", "أعمدة", "إجراءات"])
        self.fiches_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.fiches_table.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout.addWidget(self.fiches_table)

    def load_data(self):
        session = Session()
        try:
            permit = session.query(Permit).get(self.permit_id)
            if not permit: return
            
            # Track data by (Species, State)
            stats = {} # key: (species, state), value: {'planned': 0, 'realized': 0}

            for s in permit.subjects:
                key = (s.species, s.etat_de_bois or "غير محدد")
                if key not in stats: stats[key] = {'planned': 0.0, 'realized': 0.0}
                # We'll track BO+BI+BC as a total volume for the summary simplicity, 
                # or you can expand this to more columns
                stats[key]['planned'] += (s.vol_bo or 0) + (s.vol_bi or 0) + (s.vol_bc or 0)

            for fiche in permit.fiches_navettes:
                for v in fiche.volumes:
                    key = (v.species, v.etat_de_bois or "غير محدد")
                    if key not in stats: stats[key] = {'planned': 0.0, 'realized': 0.0}
                    stats[key]['realized'] += (v.vol_bo or 0) + (v.vol_bi or 0) + (v.vol_bc or 0)
            
            # Update Summary Table
            self.summary_table.setRowCount(len(stats))
            for i, ((species, state), data) in enumerate(sorted(stats.items())):
                p, r = data['planned'], data['realized']
                rem = max(0, p - r)
                self.summary_table.setItem(i, 0, QTableWidgetItem(species))
                self.summary_table.setItem(i, 1, QTableWidgetItem(state))
                self.summary_table.setItem(i, 2, QTableWidgetItem(f"{p:.3f}"))
                self.summary_table.setItem(i, 3, QTableWidgetItem(f"{r:.3f}"))
                
                item_rem = QTableWidgetItem(f"{rem:.3f}")
                if rem < 0: item_rem.setForeground(Qt.GlobalColor.red)
                elif rem > 0: item_rem.setForeground(Qt.GlobalColor.blue)
                self.summary_table.setItem(i, 4, item_rem)

            # Update Fiches Table
            self.fiches_table.setRowCount(0)
            for row, fiche in enumerate(permit.fiches_navettes):
                self.fiches_table.insertRow(row)
                self.fiches_table.setItem(row, 0, QTableWidgetItem(fiche.numero_fiche))
                self.fiches_table.setItem(row, 1, QTableWidgetItem(str(fiche.date)))
                
                species = ", ".join(set([v.species for v in fiche.volumes]))
                self.fiches_table.setItem(row, 2, QTableWidgetItem(species))
                
                tot_bo = sum(v.vol_bo for v in fiche.volumes)
                tot_bi = sum(v.vol_bi for v in fiche.volumes)
                tot_bc = sum(v.vol_bc for v in fiche.volumes)
                tot_p = sum(v.perches for v in fiche.volumes)
                
                self.fiches_table.setItem(row, 3, QTableWidgetItem(f"{tot_bo:.3f}"))
                self.fiches_table.setItem(row, 4, QTableWidgetItem(f"{tot_bi:.3f}"))
                self.fiches_table.setItem(row, 5, QTableWidgetItem(f"{tot_bc:.1f}"))
                self.fiches_table.setItem(row, 6, QTableWidgetItem(str(tot_p)))
                
                actions = QWidget()
                act_layout = QHBoxLayout(actions)
                act_layout.setContentsMargins(0,0,0,0)
                
                btn_edit = QPushButton("✏️")
                btn_edit.clicked.connect(lambda checked, fid=fiche.id: self.edit_fiche(fid))
                btn_print = QPushButton("🖨️")
                btn_print.clicked.connect(lambda checked, fid=fiche.id: self.print_fiche(fid))
                
                act_layout.addWidget(btn_edit)
                act_layout.addWidget(btn_print)
                self.fiches_table.setCellWidget(row, 7, actions)
                
        finally:
            session.close()

    def add_fiche(self):
        dialog = FicheNavetteDialog(self.permit_id, parent=self)
        if dialog.exec():
            self.load_data()

    def edit_fiche(self, fiche_id):
        dialog = FicheNavetteDialog(self.permit_id, fiche_id, parent=self)
        if dialog.exec():
            self.load_data()

    def print_fiche(self, fiche_id):
        file_path, _ = QFileDialog.getSaveFileName(self, "حفظ PDF", f"Transport_Ticket_{fiche_id}.pdf", "PDF Files (*.pdf)")
        if not file_path: return

        session = Session()
        try:
            fiche = session.query(FicheNavette).get(fiche_id)
            permit = fiche.permit
            
            rows_html = ""
            for v in fiche.volumes:
                rows_html += f"""
                <tr align="center">
                    <td>{v.species}</td>
                    <td>{v.etat_de_bois or '-'}</td>
                    <td>{v.vol_bo:.3f}</td>
                    <td>{v.vol_bi:.3f}</td>
                    <td>{v.vol_bc:.1f}</td>
                    <td>{v.perches}</td>
                    <td>{v.perchettes}</td>
                </tr>
                """

            html = f"""
            <html dir="rtl">
            <head>
                <style>
                    body {{ font-family: 'Sakkal Majalla', serif; padding: 20px; }}
                    table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
                    th, td {{ border: 1px solid black; padding: 5px; font-size: 11pt; }}
                    .header {{ text-align: center; margin-bottom: 30px; }}
                </style>
            </head>
            <body>
                <div class="header">
                    <h2>بطاقة نقل المنتوجات الغابية</h2>
                    <p>رقم البطاقة: <b>{fiche.numero_fiche}</b> | التاريخ: <b>{fiche.date}</b></p>
                </div>
                <table width="100%">
                    <tr><td>المستغل: <b>{permit.exploitant_name or permit.applicant_name}</b></td><td>البلدية: <b>{permit.commune}</b></td></tr>
                    <tr><td>رخصة التنقل: <b>{fiche.numero_permis_colportage}</b></td><td>الوجهة: <b>{fiche.destination_camion}</b></td></tr>
                    <tr><td>نوع الشاحنة: <b>{fiche.type_camion}</b></td><td>رقم الشاحنة: <b>{fiche.matricule_camion}</b></td></tr>
                </table>
                <table>
                    <thead>
                        <tr bgcolor="#f2f2f2">
                            <th>الصنف</th>
                            <th>حالة الخشب</th>
                            <th>خشب عمل</th>
                            <th>خشب صناعي</th>
                            <th>خشب تدفئة</th>
                            <th>أعمدة</th>
                            <th>أعمدة ص</th>
                        </tr>
                    </thead>
                    <tbody>{rows_html}</tbody>
                </table>
                <p style="margin-top: 40px; text-align: left;">إمضاء رئيس الإقليم</p>
            </body>
            </html>
            """
            
            doc = QTextDocument()
            doc.setHtml(html)
            printer = QPrinter(QPrinter.PrinterMode.HighResolution)
            printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
            printer.setOutputFileName(file_path)
            printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
            printer.setPageMargins(QMarginsF(10, 10, 10, 10), QPageLayout.Unit.Millimeter)
            doc.print(printer)
            
            QMessageBox.information(self, "نجاح", "تم حفظ بطاقة النقل بنجاح.")
            QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))
        finally:
            session.close()