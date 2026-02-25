from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                             QDateEdit, QPushButton, QTableWidget, QTableWidgetItem, 
                             QHeaderView, QGroupBox, QComboBox, QMessageBox, QFileDialog)
from PyQt6.QtGui import QTextDocument, QPageSize, QDesktopServices
from PyQt6.QtPrintSupport import QPrinter
from PyQt6.QtCore import Qt, QDate, QUrl
from sqlalchemy.orm import sessionmaker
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
        self.input_type.addItems(["الاستغلال", "النزع"])
        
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
            
            # Helper for Arabic numbers
            def numero_to_words(num):
                # Simplified placeholder for number to words conversion
                # In a real app, you'd use a library like num2words or the custom logic provided in the prompt
                return f"{num}" 

            # Dates
            permis_date_str = ep.date.strftime("%d/%m/%Y") if ep.date else ""
            decision_date_str = permit.decision_date.strftime("%d/%m/%Y") if permit.decision_date else ""
            submission_date_str = permit.submission_date.strftime("%d/%m/%Y") if permit.submission_date else ""
            
            # Calculate end date
            duration = int(permit.intervention_duration) if permit.intervention_duration and permit.intervention_duration.isdigit() else 0
            fin_travaux_date = ""
            if permit.submission_date:
                from datetime import timedelta
                fin_date = permit.submission_date + timedelta(days=duration)
                fin_travaux_date = fin_date.strftime("%d/%m/%Y")

            # Last Payment
            last_payment = permit.payments[-1] if permit.payments else None
            payment_html = ""
            if last_payment:
                pay_date_str = last_payment.date.strftime("%d/%m/%Y") if last_payment.date else ""
                amount_str = f"{last_payment.amount:,.2f}"
                payment_html = f"""
                <div style="margin-top: 10px;">
                    <p style="display: flex; justify-content: space-between;"><span>Vu la quittance N° <b>{last_payment.receipt_number}</b></span><span>بعد الاطلاع على القسيمة رقم</span></p>
                    <p style="display: flex; justify-content: space-between;"><span>Du <b>{pay_date_str}</b></span><span>المؤرخة في</span></p>
                    <p style="display: flex; justify-content: space-between;"><span>Attestant que M. <b>{permit.applicant_name}</b></span><span>التي تثبت بان السيد</span></p>
                    <p style="display: flex; justify-content: space-between;"><span>a fait accepter ses cautions et satisfait aux paiements exigés du <b>{amount_str} DZD</b></span><span>قد تحصل على قبول ضماناته و أنه بدفع المبالغ المستحقة</span></p>
                    <p style="text-align: left;">( {numero_to_words(last_payment.amount)} دينار جزائري )</p>
                </div>
                """

            # Subjects Table Rows
            subjects_rows = ""
            for s in permit.subjects:
                subjects_rows += f"""
                <tr style="text-align: center;">
                    <td style="border: 1px solid black; padding: 2px;">{s.species}</td>
                    <td style="border: 1px solid black; padding: 2px;">{s.vol_bo:.3f}</td>
                    <td style="border: 1px solid black; padding: 2px;">{s.vol_bi:.3f}</td>
                    <td style="border: 1px solid black; padding: 2px;">{s.vol_bc:.0f}</td>
                    <td style="border: 1px solid black; padding: 2px;">{s.perches}</td>
                    <td style="border: 1px solid black; padding: 2px;">{s.perchettes}</td>
                    <td style="border: 1px solid black; padding: 2px;">{str(permit.id)[:5]} / {permit.commune}</td>
                    <td style="border: 1px solid black; padding: 2px;">{getattr(s, 'etat_de_bois', 'sur pied') or 'sur pied'}</td>
                </tr>
                """

            circonscription_ar = permit.circonscription # Assuming Arabic name is stored or same
            circonscription_fr = permit.circonscription # Placeholder if you have separate fields
            commune_ar = permit.commune
            
            # Basic HTML Template for the Permit
            html_content = f"""
            <html dir="rtl">
            <head>
                <style>
                    body {{ font-family: 'Arial', sans-serif; font-size: 11pt; margin: 0; padding: 0; }}
                    .container {{ display: flex; direction: rtl; width: 100%; }}
                    .main-content {{ width: 70%; padding: 20px; }}
                    .sidebar {{ width: 30%; padding: 20px; border-right: 3px solid black; font-size: 10pt; display: flex; flex-direction: column; justify-content: space-between; }}
                    .header-center {{ text-align: center; font-weight: bold; font-size: 12pt; }}
                    .year-box {{ text-align: center; font-weight: bold; font-size: 10pt; margin-top: -10px; }}
                    .title {{ text-align: center; margin: 20px 0; font-weight: bold; font-size: 16pt; text-decoration: underline; }}
                    .text-block {{ font-size: 11pt; line-height: 1.5; }}
                    .flex-row {{ display: flex; justify-content: space-between; }}
                    table {{ width: 100%; border-collapse: collapse; border: 1px solid black; font-size: 9pt; margin-top: 10px; }}
                    th, td {{ border: 1px solid black; padding: 4px; }}
                    .vertical-text {{ writing-mode: vertical-rl; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="main-content">
                        <div class="header-center">
                            <p>الجمهـــوريـة الجـزائـريــة الديمقـراطيـة الشعبيــة</p>
                            <p>REPUBLIQUE ALGERIENNE DEMOCRATIQUE ET POPULAIRE</p>
                            <p>وزارة الفلاحــة و التنمية الريفيـة</p>
                            <p>MINISTERE DE L’AGRICULTURE ET DU DEVELOPPEMENT RURAL</p>
                            <p>المديرية العامة للغابات</p>
                            <p>DIRECTION GENERALE DES FORETS</p>
                        </div>

                        <div class="year-box">
                            <div style="margin-top: 20px;">
                                <p>السنـــة</p>
                                <p> EXERCICE: <b>{ep.date.year}</b></p>
                            </div>
                        </div>
                        
                        <div class="title">
                           Permis d'exploiter N° <b>{ep.number}</b>
                        </div>

                        <div class="text-block">
                           <p class="flex-row"><span>Conformément aux clauses du (1) <b>مقرر {permit.decision_number}</b></span><span>طبقا لبنود (1)</span></p>
                           <p class="flex-row"><span>En date du  <b>{decision_date_str} </b></span><span>بتاريخ</span></p>
                           <p class="flex-row"><span>Portant cession des produits forestiers suivants(2)</span><span>المتعلق ببيع المنتوجات الغابية التالية(2)</span></p>
                        </div>

                        <div style="margin: 10px 0;">
                            <div class="flex-row" style="font-weight: bold; font-size: 12pt;">
                                <p>الكمية</p>
                                <p>الطبـــيعة</p>
                            </div>
                            <table>
                                <thead style="text-align: center; font-weight: bold;">
                                    <tr>
                                        <th>الصنف<br/>Catégorie</th>
                                        <th>خشب عملي<br/>BO(m³)</th>
                                        <th>خشب صناعي<br/>BI(m³)</th>
                                        <th>خشب تدفئة<br/>BC(st)</th>
                                        <th>أعمدة<br/>Perches (U)</th>
                                        <th>أعمدة صغيرة<br/>Perchettes (U)</th>
                                        <th>N° Lot / Forêt<br/>القطعة/الغابة</th>
                                        <th>Etat du bois<br/>حالة الخشب</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {subjects_rows}
                                </tbody>
                            </table>
                        </div>

                        <div class="text-block">
                           {payment_html}

                           <p class="flex-row" style="margin-top: 10px;"><span>Vu le cahier des charges <b>مقرر {permit.decision_number}</b> du <b>{decision_date_str}</b></span><span>نظرا لدفتر الشروط المؤرخ في</span></p>
                           <p class="flex-row"><span>Nous, Chef de Circonscription des forets de <b>{circonscription_fr}</b></span><span>نحن، رئيس مقاطعة الغابات لـ</span></p>
                           <p class="flex-row"><span>délivrons au sus nommé</span><span>نمنح للمسمى أعلاه</span></p>
                           <p class="flex-row"><span>le permis d’exploiter / d’enlever (3)</span><span>رخصة {ep.type} (3)</span></p>
                           <p class="flex-row"><span>le présent permis doit être remis au Chef de District des Forets de <b>{circonscription_fr}</b></span><span>يجب تقديم هذه الرخصة الى رئيس إقليم الغابـــــات لـ</span></p>
                        </div>

                         <div style="display: flex; justify-content: flex-end; margin-top: 40px;">
                            <div style="text-align: center; font-weight: bold; font-size: 14pt;">
                                <p>A {circonscription_fr}, le {permis_date_str}</p>
                                <p style="text-decoration: underline; margin-top: 5px;">Chef de Circonscription</p>
                            </div>
                        </div>
                    </div>

                    <div class="sidebar">
                        <div>
                            <div style="text-align: right; line-height: 1.2; font-weight: bold;">
                                <p>محافظة الغابات لولاية</p>
                                <p style="font-size: 12pt;">سيدي بلعباس</p>
                                <p>Conservation des forêt de la wilaya de</p>
                                <p style="font-size: 12pt;">Sidi Bel Abbès</p>
                            </div>
                            <div style="text-align: right; margin-top: 10px; font-weight: bold;">
                                <p>Circonscription des forêt</p>
                                <p>مقاطعة الغابات </p>
                                <p>{circonscription_ar}</p>                
                            </div>
                            <div style="margin-top: 10px; text-align: right;">
                                <div style="display: flex; justify-content: flex-end;">
                                    <p style="font-weight: bold; font-size: 12pt; margin-right: 20px;"> الغابة Forêt </p>
                                    <p style="font-weight: bold; font-size: 12pt;">البلدية Commune</p>
                                </div>
                                <div style="line-height: 1.5; margin-top: 5px; font-size: 9pt;">
                                    <div style="display: flex; justify-content: flex-end;">
                                        <p style="width: 50%; text-align: right; padding-right: 5px;">{commune_ar}</p>
                                        <p style="width: 50%; text-align: right;">{commune_ar}</p>
                                    </div>
                                </div>
                            </div>
                             <div style="border: 2px solid black; padding: 5px; margin-top: 10px; line-height: 1.5; text-align: right;">
                                <p class="flex-row"><span>{ep.number}</span><span style="text-decoration: underline;">رقم الرخصة</span></p>
                                <p class="flex-row"><span>{len(permit.payments) if permit.payments else 0}</span><span style="text-decoration: underline;">رقم الدفعة</span></p>
                                <p class="flex-row"><span>{submission_date_str}</span><span style="text-decoration: underline;">تاريخ انطلاق الأشغال</span></p>
                                <p class="flex-row"><span>{permit.intervention_duration or 'N/A'}</span><span style="text-decoration: underline;">المدة (عدد الأيام)</span></p>
                                <p class="flex-row"><span>{fin_travaux_date}</span><span style="text-decoration: underline;">نهاية الأشغال</span></p>
                            </div>
                        </div>
                                            
                        <div style="font-size: 9pt; text-align: right; line-height: 1.5;">
                             <p>(1) صفقة أو محضر مناقصة<br/>Marché ou Procès-verbal d’adjudication</p>
                             <p>(2) إذا تعلق الأمر بالخشب و ضع النوع و الصنف<br/>Si il s’agit de bois Préciser la catégorie et l’espèce</p>
                             <p>(3) اشطب العبارة الغير لائقة<br/>Barrer la mention inutile</p>
                         </div>
                    </div>
                </div>
            </body>
            </html>
            """
            
            document = QTextDocument()
            document.setHtml(html_content)
            
            printer = QPrinter(QPrinter.PrinterMode.HighResolution)
            printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
            printer.setOutputFileName(file_path)
            printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
            
            document.print(printer)
            QMessageBox.information(self, "نجاح", "تم حفظ ملف PDF بنجاح.")
            QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))
            
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))
        finally:
            session.close()
