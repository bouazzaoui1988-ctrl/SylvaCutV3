from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QHeaderView, 
                             QMessageBox, QFileDialog, QFrame, QTableWidgetItem, QInputDialog,
                             QLabel, QTableWidget, QComboBox, QPushButton, QCalendarWidget)
from PyQt6.QtCore import Qt, QDate, QUrl, QSizeF, QRectF, QPointF, QDateTime, QMarginsF
from PyQt6.QtPrintSupport import QPrinter, QPrintPreviewDialog
from PyQt6.QtGui import QTextDocument, QPainter, QAbstractTextDocumentLayout, QColor, QPageSize, QPageLayout, QPixmap, QIcon
from sqlalchemy.orm import sessionmaker
from models import Session, Permit, Payment, FicheNavette, Commune
import os
import sys
import report_gen

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

try:
    import xlsxwriter
    HAS_XLSXWRITER = True
except ImportError:
    HAS_XLSXWRITER = False

class ReportPage(QWidget):
    def __init__(self):
        super().__init__()
        self.current_permits = []
        self.setup_ui()

    def setup_ui(self):
        self.setObjectName("ReportPage")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)
        
        # Header
        header = QHBoxLayout()
        title = QLabel("التقارير")
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        header.addWidget(title)
        header.addStretch()
        layout.addLayout(header)

        # Filters Container
        self.filter_frame = QFrame()
        self.filter_frame.setObjectName("filterFrame")
        filter_layout = QHBoxLayout(self.filter_frame)
        filter_layout.setContentsMargins(20, 15, 20, 15)
        filter_layout.setSpacing(15)
        
        # Report Type Selector
        filter_layout.addWidget(QLabel("نوع التقرير:"))
        self.combo_type = QComboBox()
        self.combo_type.setMinimumWidth(150)
        self.combo_type.addItems(["التقرير المالي", "تقرير الاستغلال"])
        self.combo_type.currentIndexChanged.connect(self.on_type_changed)
        filter_layout.addWidget(self.combo_type)
        
        # Period Type Selector
        filter_layout.addWidget(QLabel("الفترة:"))
        self.combo_period = QComboBox()
        self.combo_period.setMinimumWidth(120)
        self.combo_period.addItems(["فترة مخصصة", "شهري", "فصلي", "سنوي"])
        self.combo_period.currentIndexChanged.connect(self.on_period_changed)
        filter_layout.addWidget(self.combo_period)
        
        # Year Selector
        self.combo_year = QComboBox()
        self.combo_year.setMinimumWidth(100)
        current_year = QDate.currentDate().year()
        self.combo_year.addItems([str(y) for y in range(2000, current_year + 6)])
        self.combo_year.setCurrentText(str(current_year))
        self.combo_year.currentIndexChanged.connect(self.update_dates_from_selection)
        self.combo_year.setVisible(False)
        filter_layout.addWidget(self.combo_year)
        
        # Month Selector
        self.combo_month = QComboBox()
        self.combo_month.setMinimumWidth(120)
        self.combo_month.addItems(["جانفي", "فيفري", "مارس", "أفريل", "ماي", "جوان", "جويلية", "أوت", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"])
        self.combo_month.setCurrentIndex(QDate.currentDate().month() - 1)
        self.combo_month.currentIndexChanged.connect(self.update_dates_from_selection)
        self.combo_month.setVisible(False)
        filter_layout.addWidget(self.combo_month)
        
        # Quarter Selector
        self.combo_quarter = QComboBox()
        self.combo_quarter.setMinimumWidth(120)
        self.combo_quarter.addItems(["الربع الأول", "الربع الثاني", "الربع الثالث", "الربع الرابع"])
        self.combo_quarter.currentIndexChanged.connect(self.update_dates_from_selection)
        self.combo_quarter.setVisible(False)
        filter_layout.addWidget(self.combo_quarter)
        
        # Commune Selector
        filter_layout.addWidget(QLabel("البلدية:"))
        self.combo_commune = QComboBox()
        self.combo_commune.setMinimumWidth(120)
        self.combo_commune.addItem("الكل", None)
        self.load_communes()
        filter_layout.addWidget(self.combo_commune)
        
        # Date filters for custom period
        self.lbl_from = QLabel("من:")
        self.lbl_from.setVisible(False)
        filter_layout.addWidget(self.lbl_from)
        self.date_from = QCalendarWidget()
        self.date_from.setSelectedDate(QDate.currentDate().addMonths(-1))
        self.date_from.setVisible(False)
        filter_layout.addWidget(self.date_from)
        
        self.lbl_to = QLabel("إلى:")
        self.lbl_to.setVisible(False)
        filter_layout.addWidget(self.lbl_to)
        self.date_to = QCalendarWidget()
        self.date_to.setSelectedDate(QDate.currentDate())
        self.date_to.setVisible(False)
        filter_layout.addWidget(self.date_to)
        
        btn_search = QPushButton("بحث")
        btn_search.clicked.connect(self.load_report)
        filter_layout.addWidget(btn_search)
        filter_layout.addStretch()
        
        layout.addWidget(self.filter_frame)

        # Table
        self.table = QTableWidget(self)
        layout.addWidget(self.table)
        
        # Footer
        self.footer_frame = QFrame()
        self.footer_frame.setObjectName("footerFrame")
        footer = QHBoxLayout(self.footer_frame)
        footer.setContentsMargins(20, 15, 20, 15)
        
        self.lbl_total = QLabel("المجموع: 0.00 دج")
        self.lbl_total.setStyleSheet("color: #27ae60; font-weight: bold;")
        
        self.btn_print = QPushButton("طباعة (PDF)")
        self.btn_print.clicked.connect(self.print_report)
        
        self.btn_export_pdf = QPushButton("تصدير (PDF)")
        self.btn_export_pdf.clicked.connect(self.export_pdf)
        
        self.btn_export = QPushButton("تصدير (Excel)")
        self.btn_export.clicked.connect(self.export_excel)
        
        footer.addWidget(self.lbl_total)
        footer.addStretch()
        footer.addWidget(self.btn_print)
        footer.addWidget(self.btn_export_pdf)
        footer.addWidget(self.btn_export)
        layout.addWidget(self.footer_frame)
        
        self.update_style()
        self.on_type_changed()  # Initialize
        self.on_period_changed()  # Initialize

    def load_communes(self):
        with Session() as session:
            communes = session.query(Commune).all()
            communes.sort(key=lambda x: x.name_ar or x.name)
            for c in communes:
                label = c.name_ar if c.name_ar else c.name
                self.combo_commune.addItem(label, label)

    def update_style(self):
        self.filter_frame.setStyleSheet("""
            #filterFrame {
                background-color: rgba(255, 255, 255, 0.6);
                border: 1px solid #e0e0e0;
                border-radius: 8px;
            }
        """)
        
        self.footer_frame.setStyleSheet("""
            #footerFrame {
                background-color: #f9f9f9;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
            }
        """)
        
        self.update_button_style(self.btn_print)
        self.update_button_style(self.btn_export_pdf)
        self.update_button_style(self.btn_export)

    def update_button_style(self, button):
        button.setStyleSheet("""
            QPushButton {
                background-color: #27ae60; 
                color: white;
                font-weight: bold;
                padding: 5px 10px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #2ecc71;
            }
        """)

    def on_type_changed(self):
        idx = self.combo_type.currentIndex()
        is_financial = (idx == 0)
        
        if is_financial:
            self.table.setColumnCount(7)
            self.table.setHorizontalHeaderLabels(["رقم الترخيص", "التاريخ", "اسم المستغل", "البلدية", "المبلغ المقرر", "المبلغ المدفوع", ""])
        else:
            self.table.setColumnCount(11)
            self.table.setHorizontalHeaderLabels(["رقم الترخيص", "التاريخ", "البلدية", "المستغل", "النوع", "حالة الخشب", "خشب عمل", "خشب صناعي", "خشب تدفئة", "أعمدة", "أعمدة ص"])
        
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

    def on_period_changed(self):
        idx = self.combo_period.currentIndex()
        # 0: Custom, 1: Monthly, 2: Quarterly, 3: Yearly
        
        self.combo_year.setVisible(idx > 0)
        self.combo_month.setVisible(idx == 1)
        self.combo_quarter.setVisible(idx == 2)
        
        self.lbl_from.setVisible(idx == 0)
        self.date_from.setVisible(idx == 0)
        self.lbl_to.setVisible(idx == 0)
        self.date_to.setVisible(idx == 0)
        self.date_from.setEnabled(idx == 0)
        self.date_to.setEnabled(idx == 0)
        
        if idx > 0:
            self.update_dates_from_selection()

    def update_dates_from_selection(self):
        idx = self.combo_period.currentIndex()
        try:
            year = int(self.combo_year.currentText())
        except ValueError:
            year = QDate.currentDate().year()
        
        start_date = QDate()
        end_date = QDate()
        
        if idx == 1: # Monthly
            month = self.combo_month.currentIndex() + 1
            start_date = QDate(year, month, 1)
            end_date = QDate(year, month, start_date.daysInMonth())
            
        elif idx == 2: # Quarterly
            q_idx = self.combo_quarter.currentIndex() # 0..3
            start_month = (q_idx * 3) + 1
            end_month = start_month + 2
            start_date = QDate(year, start_month, 1)
            end_date_temp = QDate(year, end_month, 1)
            end_date = QDate(year, end_month, end_date_temp.daysInMonth())
            
        elif idx == 3: # Yearly
            start_date = QDate(year, 1, 1)
            end_date = QDate(year, 12, 31)
            
        if idx > 0:
            self.date_from.setSelectedDate(start_date)
            self.date_to.setSelectedDate(end_date)

    def format_dz_currency(self, value_str):
        if not value_str:
            return ""
        try:
            clean_val = str(value_str).replace(" ", "").replace(",", ".")
            float_val = float(clean_val)
            formatted = "{:,.2f}".format(float_val)
            res = formatted.replace(",", " ").replace(".", ",")
            return f'\u202A{res}\u202C'
        except ValueError:
            return str(value_str)

    def load_report(self):
        report_type_idx = self.combo_type.currentIndex()
        period_idx = self.combo_period.currentIndex()
        
        # Get period type text
        period_types = ["فترة مخصصة", "شهري", "فصلي", "سنوي"]
        period_type_text = period_types[period_idx]
        
        # Get date range
        d_from = self.date_from.selectedDate().toString("yyyy-MM-dd")
        d_to = self.date_to.selectedDate().toString("yyyy-MM-dd")
        
        selected_commune = self.combo_commune.currentData()
        
        with Session() as session:
            query = session.query(Permit)
            
            if report_type_idx == 0:  # Financial - filter by payment_date
                query = query.filter(Permit.payment_date >= d_from, Permit.payment_date <= d_to)
            else:  # Exploitation - filter by FicheNavette date
                query = query.join(FicheNavette).filter(FicheNavette.date >= d_from, FicheNavette.date <= d_to).distinct()
            
            if selected_commune:
                query = query.filter(Permit.commune == selected_commune)
            
            permits = query.all()
            
            self.current_permits = permits

            if report_type_idx == 0:  # Financial Report - Detailed view
                self.table.setRowCount(len(permits))
                total_authorized = 0.0
                total_paid = 0.0
                
                for row, permit in enumerate(permits):
                    # Calculate paid amount
                    paid_amount = sum(p.amount or 0 for p in permit.payments) if permit.payments else 0.0
                    
                    exploitant = permit.exploitant_name if permit.exploitant_name else permit.applicant_name

                    self.table.setItem(row, 0, QTableWidgetItem(permit.decision_number or ""))
                    date_str = permit.payment_date.strftime("%Y-%m-%d") if permit.payment_date else ""
                    self.table.setItem(row, 1, QTableWidgetItem(date_str))
                    self.table.setItem(row, 2, QTableWidgetItem(exploitant or ""))
                    self.table.setItem(row, 3, QTableWidgetItem(permit.commune or ""))
                    self.table.setItem(row, 4, QTableWidgetItem(self.format_dz_currency(str(permit.amount or 0))))
                    self.table.setItem(row, 5, QTableWidgetItem(self.format_dz_currency(str(paid_amount))))
                    self.table.setItem(row, 6, QTableWidgetItem(period_type_text))
                    
                    total_authorized += permit.amount or 0
                    total_paid += paid_amount
                
                self.lbl_total.setText(f"المجموع المقرر: {self.format_dz_currency(str(total_authorized))} دج | المجموع المدفوع: {self.format_dz_currency(str(total_paid))} دج")
            else:  # Exploitation Report - Detailed view
                rows_data = []
                total_bo = 0.0
                total_bi = 0.0
                total_bc = 0.0
                total_p = 0
                total_pt = 0
                
                d_from_date = self.date_from.selectedDate().toPyDate()
                d_to_date = self.date_to.selectedDate().toPyDate()
                
                for permit in permits:
                    if permit.fiches_navettes:
                        sorted_fiches = sorted(permit.fiches_navettes, key=lambda x: x.date)
                        for f in sorted_fiches:
                            if d_from_date <= f.date <= d_to_date:
                                for v in f.volumes:
                                    rows_data.append((permit, f, v))
                                    total_bo += (v.vol_bo or 0)
                                    total_bi += (v.vol_bi or 0)
                                    total_bc += (v.vol_bc or 0)
                                    total_p += (v.perches or 0)
                                    total_pt += (v.perchettes or 0)
                
                self.table.setRowCount(len(rows_data))
                self.lbl_total.setText(f"BO: {total_bo:.2f} | BI: {total_bi:.2f} | BC: {total_bc:.2f} | P: {total_p} | Pt: {total_pt}")
                
                def format_vol_str(val):
                    if val is None: return "0"
                    return f"{val:.3f}".rstrip('0').rstrip('.') or "0"

                for row, (permit, fiche, vol) in enumerate(rows_data):
                    exploitant = permit.exploitant_name if permit.exploitant_name else permit.applicant_name
                    self.table.setItem(row, 0, QTableWidgetItem(permit.decision_number or ""))
                    date_str = fiche.date.strftime("%Y-%m-%d") if fiche.date else ""
                    self.table.setItem(row, 1, QTableWidgetItem(date_str))
                    self.table.setItem(row, 2, QTableWidgetItem(permit.commune or ""))
                    self.table.setItem(row, 3, QTableWidgetItem(exploitant or ""))
                    self.table.setItem(row, 4, QTableWidgetItem(vol.species or ""))
                    self.table.setItem(row, 5, QTableWidgetItem(vol.etat_de_bois or "-"))
                    self.table.setItem(row, 6, QTableWidgetItem(format_vol_str(vol.vol_bo)))
                    self.table.setItem(row, 7, QTableWidgetItem(format_vol_str(vol.vol_bi)))
                    self.table.setItem(row, 8, QTableWidgetItem(str(int(vol.vol_bc or 0))))
                    self.table.setItem(row, 9, QTableWidgetItem(str(vol.perches or 0)))
                    self.table.setItem(row, 10, QTableWidgetItem(str(vol.perchettes or 0)))

    def export_excel(self):
        if not self.current_permits:
            QMessageBox.warning(self, "تنبيه", "لا توجد بيانات للتصدير.")
            return
            
        path, _ = QFileDialog.getSaveFileName(self, "تصدير التقرير", "report.xlsx", "Excel Files (*.xlsx)")
        if not path:
            return
            
        if not HAS_XLSXWRITER:
            QMessageBox.critical(self, "خطأ", "مكتبة 'xlsxwriter' غير مثبتة.\nيرجى تثبيتها باستخدام الأمر: pip install xlsxwriter")
            return

        try:
            workbook = xlsxwriter.Workbook(path)
            worksheet = workbook.add_worksheet()
            worksheet.right_to_left()
            
            header_fmt = workbook.add_format({'bold': True, 'bg_color': '#f2f2f2', 'border': 1, 'align': 'center', 'valign': 'vcenter'})
            cell_fmt = workbook.add_format({'border': 1, 'align': 'center', 'valign': 'vcenter'})
            num_fmt = workbook.add_format({'border': 1, 'align': 'center', 'valign': 'vcenter', 'num_format': '0.###'})
            total_fmt = workbook.add_format({'bold': True, 'bg_color': '#e0e0e0', 'border': 1, 'align': 'center', 'valign': 'vcenter', 'num_format': '0.###'})
            total_label_fmt = workbook.add_format({'bold': True, 'bg_color': '#e0e0e0', 'border': 1, 'align': 'center', 'valign': 'vcenter'})
            
            is_financial = (self.combo_type.currentIndex() == 0)
            
            if is_financial:
                headers = ["رقم الترخيص", "التاريخ", "اسم المستغل", "البلدية", "المبلغ المقرر", "المبلغ المدفوع"]
            else:
                headers = ["رقم الترخيص", "التاريخ", "البلدية", "المستغل", "النوع", "حالة الخشب", "خشب عمل", "خشب صناعي", "خشب تدفئة", "أعمدة", "أعمدة ص"]
            
            for col, h in enumerate(headers):
                worksheet.write(0, col, h, header_fmt)
                worksheet.set_column(col, col, 20)
                
            total_auth = 0.0
            total_paid = 0.0
            total_bo = 0.0
            total_bi = 0.0
            total_bc = 0.0
            total_p = 0
            total_pt = 0
            
            current_row = 1
            
            if is_financial:
                for permit in self.current_permits:
                    paid_amount = sum(p.amount or 0 for p in permit.payments) if permit.payments else 0.0
                    total_auth += (permit.amount or 0)
                    total_paid += paid_amount
                    
                    exploitant = permit.exploitant_name if permit.exploitant_name else permit.applicant_name
                    worksheet.write(current_row, 0, permit.decision_number or "", cell_fmt)
                    date_val = permit.payment_date.strftime("%Y-%m-%d") if permit.payment_date else ""
                    worksheet.write(current_row, 1, date_val, cell_fmt)
                    worksheet.write(current_row, 2, exploitant or "", cell_fmt)
                    worksheet.write(current_row, 3, permit.commune or "", cell_fmt)
                    worksheet.write_number(current_row, 4, permit.amount or 0, num_fmt)
                    worksheet.write_number(current_row, 5, paid_amount, num_fmt)
                    current_row += 1
            else:
                d_from_date = self.date_from.selectedDate().toPyDate()
                d_to_date = self.date_to.selectedDate().toPyDate()
                
                for permit in self.current_permits:
                    if permit.fiches_navettes:
                        sorted_fiches = sorted(permit.fiches_navettes, key=lambda x: x.date)
                        for f in sorted_fiches:
                            if d_from_date <= f.date <= d_to_date:
                                for v in f.volumes:
                                    total_bo += (v.vol_bo or 0)
                                    total_bi += (v.vol_bi or 0)
                                    total_bc += (v.vol_bc or 0)
                                    total_p += (v.perches or 0)
                                    total_pt += (v.perchettes or 0)
                                    
                                    exploitant = permit.exploitant_name if permit.exploitant_name else permit.applicant_name
                                    worksheet.write(current_row, 0, permit.decision_number or "", cell_fmt)
                                    date_val = f.date.strftime("%Y-%m-%d") if f.date else ""
                                    worksheet.write(current_row, 1, date_val, cell_fmt)
                                    worksheet.write(current_row, 2, permit.commune or "", cell_fmt)
                                    worksheet.write(current_row, 3, exploitant or "", cell_fmt)
                                    worksheet.write(current_row, 4, v.species or "", cell_fmt)
                                    worksheet.write(current_row, 5, v.etat_de_bois or "-", cell_fmt)
                                    worksheet.write_number(current_row, 6, v.vol_bo or 0, num_fmt)
                                    worksheet.write_number(current_row, 7, v.vol_bi or 0, num_fmt)
                                    worksheet.write_number(current_row, 8, int(v.vol_bc or 0), cell_fmt)
                                    worksheet.write_number(current_row, 9, v.perches or 0, cell_fmt)
                                    worksheet.write_number(current_row, 10, v.perchettes or 0, cell_fmt)
                                    current_row += 1
            
            last_row = current_row
            if is_financial:
                worksheet.merge_range(last_row, 0, last_row, 3, "المجموع العام", total_label_fmt)
                worksheet.write_number(last_row, 4, total_auth, total_fmt)
                worksheet.write_number(last_row, 5, total_paid, total_fmt)
            else:
                worksheet.merge_range(last_row, 0, last_row, 6, "المجموع العام", total_label_fmt)
                worksheet.write_number(last_row, 7, total_bo, total_fmt)
                worksheet.write_number(last_row, 8, total_bi, total_fmt)
                worksheet.write_number(last_row, 9, int(total_bc), cell_fmt)
                worksheet.write_number(last_row, 10, total_p, cell_fmt)
                worksheet.write_number(last_row, 11, total_pt, cell_fmt)
            
            workbook.close()
            QMessageBox.information(self, "نجاح", "تم التصدير بنجاح.")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل التصدير: {e}")

    def export_pdf(self):
        # Ask for custom title
        title, ok = QInputDialog.getText(self, "عنوان التقرير", "أدخل عنوان التقرير:", text="التقرير")
        if ok:
            self._custom_title = title
        else:
            return

        # Generate automatic filename
        report_type_idx = self.combo_type.currentIndex()
        period_idx = self.combo_period.currentIndex()
        
        report_type_name = "مالي" if report_type_idx == 0 else "استغلال"
        period_names = ["مخصص", "شهري", "فصلي", "سنوي"]
        period_name = period_names[period_idx]
        
        current_date = QDate.currentDate().toString("yyyy-MM-dd")
        filename = f"تقرير_{report_type_name}_{period_name}_{current_date}.pdf"
        
        path, _ = QFileDialog.getSaveFileName(self, "تصدير التقرير (PDF)", filename, "PDF Files (*.pdf)")
        if not path:
            return
            
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        printer.setOutputFileName(path)
        printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        printer.setPageOrientation(QPageLayout.Orientation.Landscape)
        printer.setPageMargins(QMarginsF(5, 5, 5, 5), QPageLayout.Unit.Millimeter)
        
        self._handle_print_request(printer)
        
        QMessageBox.information(self, "نجاح", "تم التصدير بنجاح.")
        
        # Open the PDF file automatically
        try:
            import subprocess
            import platform
            if platform.system() == "Windows":
                subprocess.run(["start", "", path], shell=True)
            elif platform.system() == "Darwin":  # macOS
                subprocess.run(["open", path])
            else:  # Linux
                subprocess.run(["xdg-open", path])
        except Exception as e:
            print(f"Could not open PDF automatically: {e}")

    def print_report(self):
        # Ask for custom title
        title, ok = QInputDialog.getText(self, "عنوان التقرير", "أدخل عنوان التقرير:", text="التقرير")
        if ok:
            self._custom_title = title
        else:
            return

        self._printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        self._printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        self._printer.setPageOrientation(QPageLayout.Orientation.Landscape)
        self._printer.setPageMargins(QMarginsF(5, 5, 5, 5), QPageLayout.Unit.Millimeter)
        preview = QPrintPreviewDialog(self._printer, self)
        preview.setMinimumSize(1000, 800)
        preview.setWindowTitle("معاينة التقرير")
        
        preview.paintRequested.connect(self._handle_print_request)
        preview.exec()

    def _handle_print_request(self, printer):
        base_title = getattr(self, '_custom_title', "التقرير")
        period_text = self.combo_period.currentText()
        
        # Append period type to the title for the document header
        title = f"{base_title} ({period_text})"

        d_from = self.date_from.selectedDate().toString("yyyy-MM-dd")
        d_to = self.date_to.selectedDate().toString("yyyy-MM-dd")
        
        if self.combo_type.currentIndex() == 0:
            html = report_gen.generate_financial_report_html(self.current_permits, d_from, d_to, title)
        else:
            html = report_gen.generate_physical_report_html(self.current_permits, d_from, d_to, title)

        document = QTextDocument()
        document.setDocumentMargin(0)
        document.setHtml(html)
        
        painter = QPainter(printer)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Calculate scale factor
        rect_pixels = printer.pageRect(QPrinter.Unit.DevicePixel)
        rect_points = printer.pageRect(QPrinter.Unit.Point)
        
        scale_x = rect_pixels.width() / rect_points.width() if rect_points.width() > 0 else 1.0
        scale_y = rect_pixels.height() / rect_points.height() if rect_points.height() > 0 else 1.0
        
        logical_width = rect_points.width()
        logical_height = rect_points.height()
        
        footer_height = 30 # Increased footer height to ensure space for text
        content_height = logical_height - footer_height
        
        document.setPageSize(QSizeF(logical_width, content_height))
        page_count = document.pageCount()
        
        # Logo
        logo_path = resource_path(os.path.join("assets", "logo.png"))
        logo_pixmap = QPixmap(logo_path)
        logo_size_pt = 57.0
        margin = 20
        logo_rect = QRectF(logical_width - margin - logo_size_pt, margin, logo_size_pt, logo_size_pt)
        
        for i in range(page_count):
            if i > 0:
                printer.newPage()
            
            painter.save()
            painter.scale(scale_x, scale_y)
            
            ctx = QAbstractTextDocumentLayout.PaintContext()
            
            # Draw Body
            painter.save()
            painter.translate(0, -i * content_height)
            ctx.clip = QRectF(0, i * content_height, logical_width, content_height)
            document.documentLayout().draw(painter, ctx)
            painter.restore()
            
            # Draw Logo
            if not logo_pixmap.isNull():
                painter.drawPixmap(logo_rect, logo_pixmap, QRectF(logo_pixmap.rect()))
            
            # Draw Footer
            font = painter.font()
            font.setPointSize(12) # Slightly larger font for visibility
            painter.setFont(font)
            
            # Draw a line above the footer text
            pen = painter.pen()
            pen.setWidth(1) # 1 pixel wide line
            pen.setColor(QColor(Qt.GlobalColor.black))
            painter.setPen(pen)
            painter.drawLine(QPointF(0, content_height), QPointF(logical_width, content_height))
            
            # Draw page number with a distinct color and slight vertical offset
            painter.setPen(QColor(Qt.GlobalColor.blue)) # Distinct color for page number
            painter.drawText(QRectF(0, content_height + 5, logical_width, footer_height - 5), Qt.AlignmentFlag.AlignCenter, str(i + 1))
            painter.restore()
        
        painter.end()