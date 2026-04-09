from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                             QDateEdit, QPushButton, QTableWidget, QTableWidgetItem, 
                             QHeaderView, QGroupBox, QComboBox, QMessageBox, QFileDialog)
from PyQt6.QtGui import QTextDocument, QPageSize, QDesktopServices, QPageLayout
from PyQt6.QtPrintSupport import QPrinter
from PyQt6.QtCore import Qt, QDate, QUrl, QMarginsF
from sqlalchemy.orm import sessionmaker
try:
    from num2words import num2words
except ImportError:
    num2words = None

from models import engine, Permit, ExecutionPermit

Session = sessionmaker(bind=engine)

class ExecutionTab(QWidget):
    def __init__(self, permit_id):
        super().__init__()
        self.permit_id = permit_id
        self.init_ui()
        self.load_data()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Add Permit Form
        form_group = QGroupBox("إضافة رخصة جديدة")
        form_layout = QHBoxLayout()
        
        self.input_type = QComboBox()
        self.input_type.addItems(["Exploiter", "Enlever"])
        
        self.input_number = QLineEdit()
        self.input_number.setPlaceholderText("رقم الرخصة")
        
        # Number layout with year suffix
        num_widget = QWidget()
        num_layout = QHBoxLayout(num_widget)
        num_layout.setContentsMargins(0,0,0,0)
        self.lbl_year = QLabel(f"/{QDate.currentDate().year()}")
        num_layout.addWidget(self.input_number)
        num_layout.addWidget(self.lbl_year)
        
        self.input_date = QDateEdit(QDate.currentDate())
        self.input_date.setCalendarPopup(True)
        
        btn_add = QPushButton("إضافة رخصة")
        btn_add.clicked.connect(self.add_permit)
        
        form_layout.addWidget(QLabel("النوع:"))
        form_layout.addWidget(self.input_type)
        form_layout.addWidget(QLabel("الرقم:"))
        form_layout.addWidget(num_widget)
        form_layout.addWidget(QLabel("التاريخ:"))
        form_layout.addWidget(self.input_date)
        form_layout.addWidget(btn_add)
        
        form_group.setLayout(form_layout)
        layout.addWidget(form_group)

        # Permits Table
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["الرقم", "التاريخ", "النوع", "إجراءات"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout.addWidget(self.table)

    def load_data(self):
        self.table.setRowCount(0)
        session = Session()
        try:
            permit = session.query(Permit).get(self.permit_id)
            if not permit: return
            
            for row, ep in enumerate(permit.execution_permits):
                self.table.insertRow(row)
                self.table.setItem(row, 0, QTableWidgetItem(ep.number))
                self.table.setItem(row, 1, QTableWidgetItem(str(ep.date)))
                self.table.setItem(row, 2, QTableWidgetItem(ep.type))
                
                # Actions
                actions_widget = QWidget()
                h_box = QHBoxLayout(actions_widget)
                h_box.setContentsMargins(2, 2, 2, 2)
                
                btn_print = QPushButton("طباعة")
                btn_print.clicked.connect(lambda checked, pid=ep.id: self.print_permit(pid))
                
                btn_del = QPushButton("حذف")
                btn_del.setStyleSheet("color: red;")
                btn_del.clicked.connect(lambda checked, pid=ep.id: self.delete_permit(pid))
                
                h_box.addWidget(btn_print)
                h_box.addWidget(btn_del)
                self.table.setCellWidget(row, 3, actions_widget)
                
        finally:
            session.close()

    def add_permit(self):
        number_part = self.input_number.text().strip()
        if not number_part:
            QMessageBox.warning(self, "تنبيه", "رقم الرخصة مطلوب.")
            return

        full_number = f"{number_part}{self.lbl_year.text()}"
        
        session = Session()
        try:
            new_ep = ExecutionPermit(
                permit_id=self.permit_id,
                number=full_number,
                date=self.input_date.date().toPyDate(),
                type=self.input_type.currentText()
            )
            session.add(new_ep)
            session.commit()
            
            self.input_number.clear()
            self.load_data()
            QMessageBox.information(self, "نجاح", "تمت إضافة الرخصة بنجاح.")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))
        finally:
            session.close()

    def delete_permit(self, ep_id):
        if QMessageBox.question(self, "تأكيد", "هل أنت متأكد من حذف هذه الرخصة؟", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            session = Session()
            try:
                ep = session.query(ExecutionPermit).get(ep_id)
                if ep:
                    session.delete(ep)
                    session.commit()
                    self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "خطأ", str(e))
            finally:
                session.close()

    def print_permit(self, ep_id):
        file_path, _ = QFileDialog.getSaveFileName(self, "حفظ PDF", f"Permis_Exploitation_{ep_id}.pdf", "PDF Files (*.pdf)")
        if not file_path:
            return

        session = Session()
        try:
            ep = session.query(ExecutionPermit).get(ep_id)
            permit = ep.permit

            # Variables for the new layout
            annee_exercice = ep.date.year
            permis_type = ep.type
            conv_name = f"مقرر {permit.decision_number}"
            permis_date = ep.date.strftime("%d/%m/%Y")
            # Use exploitant name if available, otherwise applicant
            conv_exploitant = permit.exploitant_name if permit.exploitant_name else permit.applicant_name
            conv_date_str = permit.decision_date.strftime("%d/%m/%Y") if permit.decision_date else ""

            # Helper for Arabic numbers
            def numero_to_words(num):
                if num2words:
                    try:
                        return num2words(num, lang='ar')
                    except Exception:
                        return str(num)
                return str(num)

            # Dates
            d_lanc_str = permit.submission_date.strftime("%d/%m/%Y") if permit.submission_date else ""
            
            # Calculate end date
            duration = int(permit.intervention_duration) if permit.intervention_duration and permit.intervention_duration.isdigit() else 0
            fin_travaux_date = ""
            if permit.decision_date:
                from datetime import timedelta
                fin_date = permit.decision_date + timedelta(days=duration)
                fin_travaux_date = fin_date.strftime("%d/%m/%Y")

            # Last Payment
            last_payment = permit.payments[-1] if permit.payments else None
            paiement_code = ""
            paiement_date = ""
            montant_fmt = "0,00"
            montant_lettres = "صفر دينار جزائري"
            if last_payment:
                paiement_code = last_payment.receipt_number
                paiement_date = last_payment.date.strftime("%d/%m/%Y") if last_payment.date else ""
                montant_fmt = f"{last_payment.amount:,.2f}"
                montant_lettres = f"{numero_to_words(last_payment.amount)} دينار جزائري"

            # Technical rows
            rows_html = ""
            # Sort subjects by species and wood state to ensure optimal merging in the PDF table
            subjects = sorted(permit.subjects, key=lambda s: (s.species or "", getattr(s, 'etat_de_bois', 'sur pied') or ""))
            total_subjects = len(subjects)
            address_val = permit.address or '...'

            # Calculate rowspan for species to merge cells with repeated values
            species_rowspans = []
            if total_subjects > 0:
                current_species = subjects[0].species
                current_count = 0
                for s in subjects:
                    if s.species == current_species:
                        current_count += 1
                    else:
                        species_rowspans.extend([current_count] + [0] * (current_count - 1))
                        current_species = s.species
                        current_count = 1
                species_rowspans.extend([current_count] + [0] * (current_count - 1))

            # Calculate rowspan for wood state to merge cells with repeated values
            etat_rowspans = []
            if total_subjects > 0:
                current_etat = getattr(subjects[0], 'etat_de_bois', 'sur pied')
                current_count = 0
                for s in subjects:
                    etat = getattr(s, 'etat_de_bois', 'sur pied')
                    if etat == current_etat:
                        current_count += 1
                    else:
                        etat_rowspans.extend([current_count] + [0] * (current_count - 1))
                        current_etat = etat
                        current_count = 1
                etat_rowspans.extend([current_count] + [0] * (current_count - 1))

            for i, s in enumerate(subjects):
                # Merging the address column using rowspan since it is shared by all subjects in the permit
                address_cell = f'<td rowspan="{total_subjects}" style="border: 1px solid black;">{address_val}</td>' if i == 0 else ""
                
                # Merging the species column using calculated rowspans
                span = species_rowspans[i]
                species_cell = f'<td rowspan="{span}" style="border: 1px solid black;">{s.species}</td>' if span > 0 else ""

                # Merging the wood state column using calculated rowspans
                span_etat = etat_rowspans[i]
                etat_val = getattr(s, 'etat_de_bois', 'sur pied')
                etat_cell = f'<td rowspan="{span_etat}" style="border: 1px solid black;">{etat_val}</td>' if span_etat > 0 else ""
                
                rows_html += f"""
                <tr style="text-align: center;">
                    {species_cell}
                    <td style="border: 1px solid black;">{s.vol_bo:.3f}</td>
                    <td style="border: 1px solid black;">{s.vol_bi:.3f}</td>
                    <td style="border: 1px solid black;">{s.vol_bc:.0f}</td>
                    <td style="border: 1px solid black;">{s.perches}</td>
                    <td style="border: 1px solid black;">{s.perchettes}</td>
                    {address_cell}
                    {etat_cell}
                </tr>
                """

            # Sidebar dynamic content
            sidebar_lots_html = f"""
            <tr>
                <td align="right" width="50%" style="padding-right: 5px;">{permit.commune}</td>
                <td align="right" width="50%">{permit.address or '...'}</td>
            </tr>
            """

            # Final HTML Assembly
            html_content = f"""
            <html>
            <head>
                <meta charset="UTF-8">
                <style>
                    body {{ font-family: 'Calibri', 'Sakkal Majalla', serif; font-size: 10pt; color: black; }}
                    .sakkal {{ font-family: 'Sakkal Majalla', sans-serif; }}
                    .calibri {{ font-family: 'Calibri', sans-serif; }}
                    .header-text {{ text-align: center; font-weight: bold; font-size: 12pt; line-height: 1.2; }}
                    .title {{ font-size: 16pt; font-weight: bold; text-decoration: underline; text-align: center; margin: 5px 0; }}
                    .sidebar-box {{ border: 2px solid black; padding: 2px; margin-top: 10px; text-align: right; font-family: 'Sakkal Majalla'; font-size: 9pt; }}
                    table {{ border-collapse: collapse; }}
                </style>
            </head>
            <body>
                <table width="100%" height="1060px" border="0" cellspacing="0" cellpadding="0" dir="ltr">
                    <tr>
                        <!-- COLONNE GAUCHE (76%) -->
                        <td width="76%" valign="top" style="padding-right: 5px;">
                            <div class="header-text sakkal">
                                <p>الجمهـــوريـة الجـزائـريــة الديمقـراطيـة الشعبيــة<br>
                                REPUBLIQUE ALGERIENNE DEMOCRATIQUE ET POPULAIRE<br>
                                وزارة الفلاحــة و التنمية الريفيـة<br>
                                MINISTERE DE L’AGRICULTURE ET DU DEVELOPPEMENT RURAL<br>
                                المديرية العامة للغابات<br>
                                DIRECTION GENERALE DES FORETS</p>
                            </div>
                            
                            <div class="header-text sakkal" style="font-size: 10pt; margin-top: -5px;">
                                <p>السنـــة<br>EXERCICE: <b>{annee_exercice}</b></p>
                            </div>

                            <div class="title sakkal">Permis d'{permis_type.lower()}</div>

                            <div class="sakkal" style="font-size: 11pt; margin-bottom: 10px;" dir="ltr">
                                <table width="100%">
                                    <tr><td align="left">Conformément aux clauses du (1) <b>{conv_name}</b></td><td align="right">طبقا لبنود (1)</td></tr>
                                    <tr><td align="left">En date du <b>{conv_date_str}</b></td><td align="right">بتاريخ</td></tr>
                                    <tr><td align="left">Portant cession des produits forestiers suivants(2)</td><td align="right">المتعلق ببيع المنتوجات الغابية التالية(2)</td></tr>
                                </table>
                            </div>

                            <div style="margin: 10px 0;">
                                <table width="100%" dir="rtl" style="font-family: 'Sakkal Majalla'; font-size: 12pt; font-weight: bold;">
                                    <tr><td align="right">الطبـــيعة</td><td align="left">الكمية</td></tr>
                                </table>
                                <table width="100%" border="1" cellspacing="0" cellpadding="2" style="font-size: 7pt; font-family: 'Sakkal Majalla'; border-collapse: collapse;">
                                    <thead>
                                        <tr align="center" style="font-weight: bold; background-color: transparent;">
                                            <th width="12%" style="border: 1px solid black;">Espèce</th>
                                            <th width="10%" style="border: 1px solid black;">BO(m³)</th>
                                            <th width="10%" style="border: 1px solid black;">BI(m³)</th>
                                            <th width="9%" style="border: 1px solid black;">BC(st)</th>
                                            <th width="7%" style="border: 1px solid black;">Perches</th>
                                            <th width="7%" style="border: 1px solid black;">Perchettes</th>
                                            <th width="22%" style="border: 1px solid black;">الغابة/القطعة</th>
                                            <th width="22%" style="border: 1px solid black;">حالة الخشب</th>
                                        </tr>
                                    </thead>
                                    <tbody>{rows_html}</tbody>
                                </table>
                            </div>

                            <div class="sakkal" style="font-size: 11pt;" dir="ltr">
                                <table width="100%">
                                    <tr><td align="left">Vu la quittance N° <b>{paiement_code}</b></td><td align="right">بعد الاطلاع على القسيمة رقم</td></tr>
                                    <tr><td align="left">Du <b>{paiement_date}</b></td><td align="right">المؤرخة في</td></tr>
                                    <tr><td align="left">Attestant que M. <b>{conv_exploitant}</b></td><td align="right">التي تثبت بان السيد</td></tr>
                                    <tr><td align="left">a satisfait aux paiements exigés du <b>{montant_fmt} DZD</b></td><td align="right">قد تحصل على قبول ضماناته و أنه بدفع المبالغ المستحقة المقدرة بـ: <b>{montant_lettres}</b></td></tr>
                                </table>
                                <p align="left" style="margin-top: 2px;">( {montant_lettres} )</p>
                                
                                <table width="100%" style="margin-top: 5px;" dir="ltr">
                                    <tr><td align="left">Vu le cahier des charges <b>{conv_name}</b> du <b>{conv_date_str}</b></td><td align="right">نظرا لدفتر الشروط المؤرخ في</td></tr>
                                    <tr><td align="left">Nous, Chef de Circonscription de <b>{permit.circonscription}</b></td><td align="right">نحن، رئيس مقاطعة الغابات لـ</td></tr>
                                    <tr><td align="left">délivrons au sus nommé</td><td align="right">نمنح للمسمى أعلاه</td></tr>
                                    <tr><td align="left">le permis d'{permis_type.lower()} (3)</td><td align="right">رخصة {permis_type} (3)</td></tr>
                                    <tr><td align="left">doit être remis au Chef de District de <b>{permit.circonscription}</b></td><td align="right">يجب تقديم هذه الرخصة الى رئيس إقليم الغابـــــات لـ</td></tr>
                                    <tr><td align="left">Le cessionnaire devra prévenir du jour ou il se propose de commencer l'exploitation/l'enlevement des produit</td><td align="right">يجب على المتنازل له التصريح باليوم الذي ينوي فيه بداية الاستغلال / نزع المنتوجات الغابية (3)</td></tr>
                                </table>
                            </div>

                            <div align="right" class="sakkal" style="font-size: 14pt; font-weight: bold; margin-top: 15px;">
                                A {permit.circonscription}, le {permis_date}<br>
                                <span style="text-decoration: underline;">Chef de Circonscription</span>
                            </div>
                        </td>
                        
                        <!-- SEPARATEUR -->
                        <td width="1" bgcolor="#000000"></td>
                        
                        <!-- COLONNE DROITE (23%) -->
                        <td width="23%" valign="top" style="padding-left: 5px;">
                            <div align="right" class="sakkal" style="font-weight: bold;">
                                محافظة الغابات لولاية<br>
                                <span style="font-size: 12pt;">سيدي بلعباس</span><br>
                                Conservation des forêts<br>Sidi Bel Abbès
                            </div>
                            <br>
                            <div align="right" class="sakkal" style="font-weight: bold;">
                                مقاطعة الغابات<br>{permit.circonscription}
                            </div>
                            <br>
                            <div align="right">
                                <table width="100%" border="0" cellspacing="0" cellpadding="0" class="sakkal" style="font-size: 9pt;">
                                    <tr style="font-weight: bold; font-size: 11pt;">
                                        <td align="right" width="50%" style="padding-bottom: 5px; padding-right: 5px;">البلدية</td>
                                        <td align="right" width="50%" style="padding-bottom: 5px;">الغابة</td>
                                    </tr>
                                    {sidebar_lots_html}
                                </table>
                            </div>
                            
                            <div class="sidebar-box">
                                <div><span style="text-decoration: underline;">رقم الرخصة:</span> <b>{ep.number}</b></div>
                                <div><span style="text-decoration: underline;">رقم الدفعة:</span> <b>{len(permit.payments)}</b></div>
                                <div><span style="text-decoration: underline;">بداية الأشغال:</span> <b>{d_lanc_str}</b></div>
                                <div><span style="text-decoration: underline;">المدة:</span> <b>{duration} أيام</b></div>
                                <div><span style="text-decoration: underline;">نهاية الأشغال:</span> <b>{fin_travaux_date}</b></div>
                            </div>
                            
                            <br><br>
                            <div class="sakkal" style="font-size: 8pt; text-align: right;">
                                (1) صفقة أو محضر مناقصة<br>&nbsp;&nbsp;&nbsp;&nbsp;Marché ou Procès-Verbal d'adjudication<br>
                                (2) إذا تعلق الأمر بالخشب و ضع النوع و الصنف<br>&nbsp;&nbsp;&nbsp;&nbsp;S'il s'agit de bois Préciser la catégorie et l'espèce<br>
                                (3) اشطب العبارة الغير لائقة<br>&nbsp;&nbsp;&nbsp;&nbsp;Barrer la mention inutile<br>
                            </div>
                        </td>
                    </tr>
                </table>
            </body>
            </html>
            """
            
            document = QTextDocument()
            document.setDocumentMargin(0)
            document.setHtml(html_content)
            
            printer = QPrinter(QPrinter.PrinterMode.HighResolution)
            printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
            printer.setOutputFileName(file_path)
            printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
            printer.setPageOrientation(QPageLayout.Orientation.Portrait)
            printer.setPageMargins(QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Millimeter)
            
            document.print(printer)
            QMessageBox.information(self, "نجاح", "تم حفظ ملف PDF بنجاح.")
            QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))
            
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))
        finally:
            session.close()
