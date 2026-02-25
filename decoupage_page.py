from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QLineEdit, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QAbstractItemView, 
                             QMessageBox, QDialog, QFormLayout, QDialogButtonBox, 
                             QGroupBox)
from PyQt6.QtCore import Qt, QTimer
from sqlalchemy.orm import sessionmaker
from models import engine, Circonscription, Commune

Session = sessionmaker(bind=engine)

class CirconscriptionDialog(QDialog):
    def __init__(self, parent=None, circ_data=None, communes_data=[]):
        super().__init__(parent)
        self.setWindowTitle("إضافة مقاطعة جديدة" if not circ_data else "تعديل المقاطعة")
        self.setModal(True)
        self.resize(900, 600)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        
        layout = QVBoxLayout()
        
        # Nom de la circonscription
        form_layout = QFormLayout()
        self.input_name = QLineEdit()
        if circ_data:
            self.input_name.setText(circ_data.name)
        form_layout.addRow("اسم المقاطعة:", self.input_name)
        layout.addLayout(form_layout)

        # Gestion des Communes
        communes_group = QGroupBox("البلديات")
        communes_layout = QVBoxLayout()
        
        self.table_communes = QTableWidget()
        self.table_communes.setColumnCount(4)
        self.table_communes.setHorizontalHeaderLabels(["الدائرة", "الاسم (Fr)", "الاسم (Ar)", ""])
        self.table_communes.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table_communes.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table_communes.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table_communes.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.table_communes.setColumnWidth(3, 50)
        self.table_communes.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        
        btn_add_commune = QPushButton("إضافة بلدية")
        btn_add_commune.clicked.connect(self.ajouter_ligne_commune)
        
        communes_layout.addWidget(self.table_communes)
        communes_layout.addWidget(btn_add_commune)
        communes_group.setLayout(communes_layout)
        layout.addWidget(communes_group)

        # Boutons Dialog
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        
        self.setLayout(layout)
        
        # Remplissage initial
        if communes_data:
            for commune in communes_data:
                self.ajouter_ligne_commune(commune.district, commune.name, commune.name_ar)
        else:
            self.ajouter_ligne_commune() # Une ligne vide par défaut

    def ajouter_ligne_commune(self, district="", name="", name_ar=""):
        if isinstance(district, bool): # Handle button click event passing boolean
            district = ""
        row = self.table_communes.rowCount()
        self.table_communes.insertRow(row)
        
        input_district = QLineEdit(district)
        input_district.setPlaceholderText("الدائرة")
        self.table_communes.setCellWidget(row, 0, input_district)

        input_fr = QLineEdit(name)
        input_fr.setPlaceholderText("الاسم بالفرنسية")
        self.table_communes.setCellWidget(row, 1, input_fr)
        
        input_ar = QLineEdit(name_ar)
        input_ar.setPlaceholderText("الاسم بالعربية")
        input_ar.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.table_communes.setCellWidget(row, 2, input_ar)
        
        btn_del = QPushButton("X")
        btn_del.setStyleSheet("color: red; font-weight: bold; border: none;")
        # Use a closure to capture the current row is tricky with dynamic rows, 
        # but for simplicity in this context, we can find the button's parent row
        btn_del.clicked.connect(lambda: self.remove_commune_row(btn_del))
        self.table_communes.setCellWidget(row, 3, btn_del)

    def remove_commune_row(self, button):
        index = self.table_communes.indexAt(button.pos())
        if index.isValid():
            self.table_communes.removeRow(index.row())

    def get_data(self):
        communes = []
        for row in range(self.table_communes.rowCount()):
            widget_dist = self.table_communes.cellWidget(row, 0)
            widget_fr = self.table_communes.cellWidget(row, 1)
            widget_ar = self.table_communes.cellWidget(row, 2)
            if widget_fr and widget_fr.text().strip():
                communes.append({
                    "district": widget_dist.text().strip(),
                    "name": widget_fr.text().strip(),
                    "name_ar": widget_ar.text().strip()
                })
        return self.input_name.text(), communes

class DecoupagePage(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        QTimer.singleShot(100, self.charger_donnees)

    def init_ui(self):
        layout = QVBoxLayout(self)
        title = QLabel("إدارة التقسيم الإداري (المقاطعات والبلديات)")
        title.setStyleSheet("font-size: 20px; font-weight: bold; margin-bottom: 20px;")
        layout.addWidget(title)
        
        # Toolbar
        toolbar = QHBoxLayout()
        btn_add = QPushButton("إضافة مقاطعة")
        btn_add.clicked.connect(self.ajouter_circonscription)
        
        btn_edit = QPushButton("تعديل")
        btn_edit.clicked.connect(self.modifier_circonscription)
        
        btn_del = QPushButton("حذف")
        btn_del.setStyleSheet("background-color: #dc3545; color: white;")
        btn_del.clicked.connect(self.supprimer_circonscription)
        
        toolbar.addWidget(btn_add)
        toolbar.addWidget(btn_edit)
        toolbar.addStretch()
        toolbar.addWidget(btn_del)
        layout.addLayout(toolbar)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["ID", "المقاطعة", "البلديات (الدائرة : البلدية)"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout.addWidget(self.table)

    def charger_donnees(self):
        self.table.setRowCount(0)
        session = Session()
        try:
            circonscriptions = session.query(Circonscription).all()
            for row_idx, circ in enumerate(circonscriptions):
                self.table.insertRow(row_idx)
                self.table.setItem(row_idx, 0, QTableWidgetItem(str(circ.id)))
                self.table.setItem(row_idx, 1, QTableWidgetItem(circ.name))
                
                communes_str = " | ".join([f"{c.district}: {c.name_ar}" for c in circ.communes])
                self.table.setItem(row_idx, 2, QTableWidgetItem(communes_str))
        except Exception as e:
            print(f"Error loading data: {e}")
        finally:
            session.close()

    def ajouter_circonscription(self):
        dialog = CirconscriptionDialog(self)
        if dialog.exec():
            name, communes_data = dialog.get_data()
            session = Session()
            try:
                new_circ = Circonscription(name=name)
                for c_data in communes_data:
                    new_commune = Commune(
                        name=c_data['name'],
                        name_ar=c_data['name_ar'],
                        district=c_data['district'],
                        circonscription=new_circ
                    )
                session.add(new_circ)
                session.commit()
                self.charger_donnees()
            except Exception as e:
                QMessageBox.critical(self, "خطأ", f"حدث خطأ أثناء الحفظ: {e}")
            finally:
                session.close()

    def modifier_circonscription(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows: return
        
        circ_id = int(self.table.item(rows[0].row(), 0).text())
        
        session = Session()
        try:
            circ = session.query(Circonscription).get(circ_id)
            if not circ: return
            
            dialog = CirconscriptionDialog(self, circ, circ.communes)
            if dialog.exec():
                name, communes_data = dialog.get_data()
                circ.name = name
                
                # Simple update strategy: remove all and re-add (or you could diff them)
                # For simplicity here, we'll clear existing communes and add new ones
                # Note: This deletes existing commune records and creates new ones.
                for c in circ.communes:
                    session.delete(c)
                
                for c_data in communes_data:
                    new_commune = Commune(
                        name=c_data['name'],
                        name_ar=c_data['name_ar'],
                        district=c_data['district'],
                        circonscription=circ
                    )
                    session.add(new_commune)
                
                session.commit()
                self.charger_donnees()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"حدث خطأ أثناء التعديل: {e}")
        finally:
            session.close()

    def supprimer_circonscription(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows: return
        
        if QMessageBox.question(self, "تأكيد", "هل أنت متأكد من حذف هذه المقاطعة؟", 
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            circ_id = int(self.table.item(rows[0].row(), 0).text())
            session = Session()
            try:
                circ = session.query(Circonscription).get(circ_id)
                if circ:
                    session.delete(circ)
                    session.commit()
                    self.charger_donnees()
            except Exception as e:
                QMessageBox.critical(self, "خطأ", f"حدث خطأ أثناء الحذف: {e}")
            finally:
                session.close()