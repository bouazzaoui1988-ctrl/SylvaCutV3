# d:\DjangoApp\SylvaCut\report_gen.py
import os
import sys
from datetime import datetime

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def format_dz_currency(value):
    if value is None: return "0.00"
    try:
        return "{:,.2f}".format(float(value)).replace(",", " ").replace(".", ",")
    except ValueError:
        return str(value)

def generate_header():
    return """
    <div class="header">
        <p><b>الجمهوريـــة الجزائريــة الديمقراطية الشعبيـــــة</b></p>
        <p><b> وزارة الفـــــــــلاحة والتنمية الريفية و الصيد البحري</b></p>
        <p><b>المديرية العامـــــــــة للغـــــابـــــــات</b></p>
        <p><b>محـــافظــــــــة الغابات سيدي بلعباس</b></p>
        <p><b>مقاطعة الغابات سيدي علي بن يوب</b></p>
    </div>
    """

def generate_css():
    return """
    <style>
        body { font-family: 'Sakkal Majalla', 'Calibri', 'Arial', sans-serif; direction: rtl; font-size: 10pt; } /* Reduced body font size, added Sakkal */
        h2 { text-align: center; margin-bottom: 7px; font-size: 16pt; text-decoration: underline; } /* Reduced h2 font size */
        p.date { text-align: center; margin-top: 0; color: #333; font-size: 10pt; } /* Reduced date font size */
        table { width: 100%; border-collapse: collapse; margin-top: 15px; font-family: 'Sakkal Majalla', sans-serif; } /* Reduced margin, added Sakkal */
        th, td { border: 1px solid #000; padding: 4px; text-align: center; font-size: 9pt; } /* Reduced padding and font size */
        th { background-color: transparent; font-weight: bold; }
        .header { text-align: center; margin-bottom: 15px; } /* Reduced margin */
        .header p { margin: 1px 0; font-size: 11pt; font-weight: bold; } /* Reduced header p font size */
        .grand-totals td { font-size: 10pt; font-weight: bold; background-color: #d0d0d0; padding: 5px; } /* New style for grand totals */
    </style>
    """

def generate_physical_report_html(permits, d_from, d_to, title="تقرير المتابعة المادية للاستغلال"):
    all_rows_html = ""
    grand_total_bo = 0.0
    grand_total_bi = 0.0
    grand_total_bc = 0.0
    grand_total_p = 0
    grand_total_pt = 0
    
    try: # Ensure dates are valid for filtering
        start_date = datetime.strptime(d_from, "%Y-%m-%d").date()
        end_date = datetime.strptime(d_to, "%Y-%m-%d").date()
    except ValueError:
        start_date = datetime.min.date()
        end_date = datetime.max.date()

    def format_vol(val):
        if val is None: return "0"
        return f"{val:.3f}".rstrip('0').rstrip('.') or "0"

    for p in permits:
        permit_rows_html = ""
        permit_total_bo = 0.0
        permit_total_bi = 0.0
        permit_total_bc = 0.0
        permit_total_p = 0
        permit_total_pt = 0

        has_volumes_in_period = False
        
        if p.fiches_navettes: # Check if there are any fiches navettes for this permit
            sorted_fiches = sorted(p.fiches_navettes, key=lambda x: x.date) # Sort fiches by date
            for f in sorted_fiches: # Iterate through each fiche navette
                if start_date <= f.date <= end_date: # Filter fiches by date range
                    for v in f.volumes: # Iterate through volumes within the fiche
                        has_volumes_in_period = True
                        permit_total_bo += (v.vol_bo or 0)
                        permit_total_bi += (v.vol_bi or 0)
                        permit_total_bc += (v.vol_bc or 0)
                        permit_total_p += (v.perches or 0)
                        permit_total_pt += (v.perchettes or 0)
                        
                        date_str = f.date.strftime("%d/%m/%Y") if f.date else ""
                        exploitant = p.exploitant_name if p.exploitant_name else p.applicant_name
                        
                        permit_rows_html += f"""
                        <tr>
                            <td>{p.decision_number or ""}</td>
                            <td>{date_str}</td>
                            <td>{p.commune or ""}</td>
                            <td>{exploitant or ""}</td>
                            <td>{v.species or ""}</td>
                            <td>{v.etat_de_bois or '-'}</td>
                            <td>{format_vol(v.vol_bo)}</td>
                            <td>{format_vol(v.vol_bi)}</td>
                            <td>{int(v.vol_bc or 0)}</td>
                            <td>{v.perches or 0}</td>
                            <td>{v.perchettes or 0}</td>
                        </tr>
                        """
        
        if has_volumes_in_period: # Only add permit section if it has volumes within the period
            all_rows_html += permit_rows_html
            # Accumulate to grand totals
            grand_total_bo += permit_total_bo
            grand_total_bi += permit_total_bi
            grand_total_bc += permit_total_bc
            grand_total_p += permit_total_p
            grand_total_pt += permit_total_pt
    
    html = f"""
    <html>
    <head>
        {generate_css()}
    </head>
    <body dir="rtl">
        {generate_header()}
        <h2>{title}</h2>
        <p class="date">الفترة من: {d_from} إلى: {d_to}</p>

        <table class="sakkal-table">
            <thead>
                <tr>
                    <th>رقم المقرر</th>
                    <th>تاريخ البطاقة</th>
                    <th>البلدية</th>
                    <th>المستغل</th>
                    <th>النوع</th>
                    <th>حالة الخشب</th>
                    <th>خشب عمل (م³)</th>
                    <th>خشب صناعي (م³)</th>
                    <th>خشب تدفئة (ستار)</th>
                    <th>أعمدة</th>
                    <th>أعمدة ص</th>
                </tr>
            </thead>
            <tbody>
                {all_rows_html}
                <tr class="grand-totals">
                    <td colspan="6" style="text-align: left;">المجموع العام</td>
                    <td>{format_vol(grand_total_bo)}</td>
                    <td>{format_vol(grand_total_bi)}</td>
                    <td>{int(grand_total_bc)}</td>
                    <td>{grand_total_p}</td>
                    <td>{grand_total_pt}</td>
                </tr>
            </tbody>
        </table>
    </body>
    </html>
    """
    return html

def generate_financial_report_html(permits, d_from, d_to, title="التقرير المالي"):
    # Ensure the financial report also uses the Sakkal font and adjusted sizes
    # The CSS is already global, so just need to ensure the table uses it.
    # The font size for totals is also adjusted in CSS.

    rows = ""
    total_auth = 0.0
    total_paid = 0.0
    
    for p in permits:
        paid = sum(pay.amount for pay in p.payments) if p.payments else 0.0
        total_auth += (p.amount or 0)
        total_paid += paid
        
        date_str = p.payment_date.strftime("%d/%m/%Y") if p.payment_date else ""
        exploitant = p.exploitant_name if p.exploitant_name else p.applicant_name
        
        rows += f"""
        <tr>
            <td>{p.decision_number or ""}</td>
            <td>{date_str}</td>
            <td>{exploitant or ""}</td>
            <td>{p.commune or ""}</td>
            <td>{format_dz_currency(p.amount)}</td>
            <td>{format_dz_currency(paid)}</td>
        </tr>
        """
        
    html = f"""
    <html>
    <head>
        {generate_css()}
    </head>    
    <body dir="rtl">
        {generate_header()}
        <h2>{title}</h2>
        <p class="date">الفترة من: {d_from} إلى: {d_to}</p>
        
        <table>
            <thead>
                <tr style="font-size: 10pt;">
                    <th>رقم الترخيص</th>
                    <th>التاريخ</th>
                    <th>المستغل</th>
                    <th>البلدية</th>
                    <th>المبلغ المقرر (دج)</th>
                    <th>المبلغ المدفوع (دج)</th>
                </tr>
            </thead>
            <tbody>
            {rows}
                <tr class="grand-totals">
                    <td colspan="4" style="text-align: left;">المجموع العام</td>
                    <td>{format_dz_currency(total_auth)}</td>
                    <td>{format_dz_currency(total_paid)}</td>
                </tr>
            </tbody>
        </table>
    </body>
    </html>
    """
    return html
    
