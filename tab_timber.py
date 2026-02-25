from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                             QDateEdit, QPushButton, QTableWidget, QTableWidgetItem, 
                             QHeaderView, QGroupBox, QComboBox, QMessageBox, QDialog,
                             QDoubleSpinBox, QSpinBox, QScrollArea, QFrame)
from PyQt6.QtCore import Qt, QDate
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
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(["النوع", "خشب عمل (م³)", "خشب صناعي (م³)", "خشب تدفئة (ستير)", "أعمدة", "أعمدة ص", ""])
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
                self.species_options = list(set([s.species for s in permit.subjects]))
        finally:
            session.close()

    def add_volume_row(self, data=None):
        row = self.table.rowCount()
        self.table.insertRow(row)
        
        cb_species = QComboBox()
        cb_species.addItems(self.species_options)
        if data: cb_species.setCurrentText(data.species)
        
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
        self.table.setCellWidget(row, 1, sb_bo)
        self.table.setCellWidget(row, 2, sb_bi)
        self.table.setCellWidget(row, 3, sb_bc)
        self.table.setCellWidget(row, 4, sb_p)
        self.table.setCellWidget(row, 5, sb_pt)
        self.table.setCellWidget(row, 6, btn_del)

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
                    vol_bo=self.table.cellWidget(row, 1).value(),
                    vol_bi=self.table.cellWidget(row, 2).value(),
                    vol_bc=self.table.cellWidget(row, 3).value(),
                    perches=self.table.cellWidget(row, 4).value(),
                    perchettes=self.table.cellWidget(row, 5).value()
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
        self.summary_table.setColumnCount(4)
        self.summary_table.setHorizontalHeaderLabels(["المنتج", "المقرر (المخطط)", "المستغل (المنجز)", "المتبقي"])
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
            
            # Calculate Totals
            planned = {
                'bo': sum(s.vol_bo for s in permit.subjects),
                'bi': sum(s.vol_bi for s in permit.subjects),
                'bc': sum(s.vol_bc for s in permit.subjects),
                'p': sum(s.perches for s in permit.subjects),
                'pt': sum(s.perchettes for s in permit.subjects),
            }
            
            realized = {'bo': 0, 'bi': 0, 'bc': 0, 'p': 0, 'pt': 0}
            for fiche in permit.fiches_navettes:
                for v in fiche.volumes:
                    realized['bo'] += v.vol_bo
                    realized['bi'] += v.vol_bi
                    realized['bc'] += v.vol_bc
                    realized['p'] += v.perches
                    realized['pt'] += v.perchettes
            
            # Update Summary Table
            self.summary_table.setRowCount(5)
            rows = [
                ("خشب عملي (م³)", planned['bo'], realized['bo']),
                ("خشب صناعي (م³)", planned['bi'], realized['bi']),
                ("خشب تدفئة (ستير)", planned['bc'], realized['bc']),
                ("أعمدة", planned['p'], realized['p']),
                ("أعمدة صغيرة", planned['pt'], realized['pt']),
            ]
            
            for i, (label, p, r) in enumerate(rows):
                rem = p - r
                self.summary_table.setItem(i, 0, QTableWidgetItem(label))
                self.summary_table.setItem(i, 1, QTableWidgetItem(f"{p:.3f}"))
                self.summary_table.setItem(i, 2, QTableWidgetItem(f"{r:.3f}"))
                
                item_rem = QTableWidgetItem(f"{rem:.3f}")
                if rem < 0: item_rem.setForeground(Qt.GlobalColor.red)
                elif rem > 0: item_rem.setForeground(Qt.GlobalColor.darkGreen)
                self.summary_table.setItem(i, 3, item_rem)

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
                
                btn_edit = QPushButton("تعديل")
                btn_edit.clicked.connect(lambda checked, fid=fiche.id: self.edit_fiche(fid))
                self.fiches_table.setCellWidget(row, 7, btn_edit)
                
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