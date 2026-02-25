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
        body { font-family: 'Arial', sans-serif; direction: rtl; font-size: 12pt; }
        h2 { text-align: center; margin-bottom: 20px; font-size: 18pt; text-decoration: underline; }
        p.date { text-align: center; margin-top: 0; color: #333; font-size: 12pt; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        th, td { border: 1px solid #000; padding: 8px; text-align: center; font-size: 11pt; }
        th { background-color: #f0f0f0; font-weight: bold; }
        .header { text-align: center; margin-bottom: 30px; }
        .header p { margin: 2px 0; font-size: 12pt; font-weight: bold; }
        .totals { background-color: #e0e0e0; font-weight: bold; }
    </style>
    """

def generate_physical_report_html(permits, d_from, d_to, title="تقرير المتابعة المادية للاستغلال"):
    rows = ""
    total_bo = 0.0
    total_bi = 0.0
    total_bc = 0.0
    total_p = 0
    total_pt = 0
    
    try:
        start_date = datetime.strptime(d_from, "%Y-%m-%d").date()
        end_date = datetime.strptime(d_to, "%Y-%m-%d").date()
    except ValueError:
        start_date = datetime.min.date()
        end_date = datetime.max.date()
    
    for p in permits:
        if p.fiches_navettes:
            sorted_fiches = sorted(p.fiches_navettes, key=lambda x: x.date)
            for f in sorted_fiches:
                if start_date <= f.date <= end_date:
                    for v in f.volumes:
                        total_bo += (v.vol_bo or 0)
                        total_bi += (v.vol_bi or 0)
                        total_bc += (v.vol_bc or 0)
                        total_p += (v.perches or 0)
                        total_pt += (v.perchettes or 0)
                        
                        date_str = f.date.strftime("%d/%m/%Y") if f.date else ""
                        
                        rows += f"""
                        <tr>
                            <td>{p.decision_number or ""}</td>
                            <td>{f.numero_fiche or ""}</td>
                            <td>{date_str}</td>
                            <td>{p.commune or ""}</td>
                            <td>{p.address or ""}</td>
                            <td>{p.applicant_name or ""}</td>
                            <td>{v.species or ""}</td>
                            <td>-</td>
                            <td>{v.vol_bo or 0:.3f}</td>
                            <td>{v.vol_bi or 0:.3f}</td>
                            <td>{v.vol_bc or 0:.3f}</td>
                            <td>{v.perches or 0}</td>
                            <td>{v.perchettes or 0}</td>
                        </tr>
                        """
    
    html = f"""
    <html>
    <head>
        {generate_css()}
    </head>
    <body>
        {generate_header()}
        <h2>{title}</h2>
        <p class="date">الفترة من: {d_from} إلى: {d_to}</p>
        
        <table>
            <thead>
                <tr>
                    <th>رقم الترخيص</th>
                    <th>رقم البطاقة</th>
                    <th>التاريخ</th>
                    <th>البلدية</th>
                    <th>المكان المسمى (Lieu dit)</th>
                    <th>المستغل</th>
                    <th>النوع</th>
                    <th>حالة الخشب</th>
                    <th>خشب عمل (م³)</th>
                    <th>خشب صناعي (م³)</th>
                    <th>خشب تدفئة (ستير)</th>
                    <th>أعمدة</th>
                    <th>أعمدة ص</th>
                </tr>
            </thead>
            <tbody>
                {rows}
                <tr class="totals">
                    <td colspan="8" style="text-align: left;">المجموع العام</td>
                    <td>{total_bo:.3f}</td>
                    <td>{total_bi:.3f}</td>
                    <td>{total_bc:.3f}</td>
                    <td>{total_p}</td>
                    <td>{total_pt}</td>
                </tr>
            </tbody>
        </table>
    </body>
    </html>
    """
    return html

def generate_financial_report_html(permits, d_from, d_to, title="التقرير المالي"):
    rows = ""
    total_auth = 0.0
    total_paid = 0.0
    
    for p in permits:
        paid = sum(pay.amount for pay in p.payments) if p.payments else 0.0
        total_auth += (p.amount or 0)
        total_paid += paid
        
        date_str = p.payment_date.strftime("%d/%m/%Y") if p.payment_date else ""
        
        rows += f"""
        <tr>
            <td>{p.decision_number or ""}</td>
            <td>{date_str}</td>
            <td>{p.applicant_name or ""}</td>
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
    <body>
        {generate_header()}
        <h2>{title}</h2>
        <p class="date">الفترة من: {d_from} إلى: {d_to}</p>
        
        <table>
            <thead>
                <tr>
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
                <tr class="totals">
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
