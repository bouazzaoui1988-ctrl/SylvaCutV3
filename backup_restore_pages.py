from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QPushButton, QLabel, 
                             QFileDialog, QMessageBox, QProgressBar, QApplication)
from PyQt6.QtCore import Qt
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker
from models import engine
# Import models
from models import (Permit, PermitApproval, PermitApprovalCorrespondence, 
                   Circonscription, Commune, EnumerationSubject, Payment, 
                   ExecutionPermit, FicheNavette, VolumeExploite)

try:
    import pandas as pd
except ImportError:
    pd = None

Session = sessionmaker(bind=engine)

# Order is important for restoration (dependencies first)
MODELS = [
    ('circonscriptions', Circonscription),
    ('communes', Commune),
    ('permits', Permit),
    ('permit_approvals', PermitApproval),
    ('permit_approval_correspondences', PermitApprovalCorrespondence),
    ('enumeration_subjects', EnumerationSubject),
    ('payments', Payment),
    ('execution_permits', ExecutionPermit),
    ('fiches_navettes', FicheNavette),
    ('volumes_exploites', VolumeExploite)
]

class BackupPage(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        title = QLabel("نسخ احتياطي للبيانات (Backup)")
        title.setStyleSheet("font-size: 20px; font-weight: bold; margin-bottom: 20px;")
        layout.addWidget(title)
        
        desc = QLabel("قم بتصدير قاعدة البيانات بالكامل إلى ملف Excel (.xlsx) لحفظها.")
        desc.setWordWrap(True)
        layout.addWidget(desc)
        
        layout.addSpacing(20)
        
        self.btn_backup = QPushButton("إنشاء نسخة احتياطية")
        self.btn_backup.setMinimumHeight(50)
        self.btn_backup.setStyleSheet("background-color: #0d6efd; color: white; font-size: 16px; font-weight: bold;")
        self.btn_backup.clicked.connect(self.create_backup)
        layout.addWidget(self.btn_backup)
        
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        layout.addWidget(self.progress)
        
        layout.addStretch()

    def create_backup(self):
        if pd is None:
            QMessageBox.critical(self, "خطأ", "مكتبة pandas غير مثبتة. يرجى تثبيتها باستخدام 'pip install pandas openpyxl'")
            return

        file_path, _ = QFileDialog.getSaveFileName(self, "حفظ النسخة الاحتياطية", "backup.xlsx", "Excel Files (*.xlsx)")
        if not file_path:
            return

        self.progress.setVisible(True)
        self.progress.setValue(0)
        self.btn_backup.setEnabled(False)
        QApplication.processEvents()

        session = Session()
        try:
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                total = len(MODELS)
                for i, (sheet_name, model) in enumerate(MODELS):
                    self.progress.setValue(int((i / total) * 100))
                    QApplication.processEvents()
                    
                    query = session.query(model)
                    df = pd.read_sql(query.statement, session.bind)
                    
                    # Remove internal SQLAlchemy state if present (unlikely with read_sql)
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
            
            self.progress.setValue(100)
            QMessageBox.information(self, "نجاح", "تم إنشاء النسخة الاحتياطية بنجاح.")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل النسخ الاحتياطي: {str(e)}")
        finally:
            session.close()
            self.btn_backup.setEnabled(True)
            self.progress.setVisible(False)

class RestorePage(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        title = QLabel("استعادة البيانات (Restore)")
        title.setStyleSheet("font-size: 20px; font-weight: bold; margin-bottom: 20px;")
        layout.addWidget(title)
        
        desc = QLabel("استعادة قاعدة البيانات من ملف Excel (.xlsx).\nتحذير: سيتم حذف جميع البيانات الحالية واستبدالها بالبيانات الموجودة في الملف.")
        desc.setStyleSheet("color: #dc3545; font-weight: bold;")
        desc.setWordWrap(True)
        layout.addWidget(desc)
        
        layout.addSpacing(20)
        
        self.btn_restore = QPushButton("استعادة نسخة احتياطية")
        self.btn_restore.setMinimumHeight(50)
        self.btn_restore.setStyleSheet("background-color: #dc3545; color: white; font-size: 16px; font-weight: bold;")
        self.btn_restore.clicked.connect(self.restore_backup)
        layout.addWidget(self.btn_restore)
        
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        layout.addWidget(self.progress)
        
        layout.addStretch()

    def restore_backup(self):
        if pd is None:
            QMessageBox.critical(self, "خطأ", "مكتبة pandas غير مثبتة.")
            return

        reply = QMessageBox.question(self, "تأكيد الاستعادة", 
                                     "هل أنت متأكد تمامًا؟ سيتم حذف جميع البيانات الحالية! لا يمكن التراجع عن هذا الإجراء.",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, 
                                     QMessageBox.StandardButton.No)
        
        if reply != QMessageBox.StandardButton.Yes:
            return

        file_path, _ = QFileDialog.getOpenFileName(self, "اختر ملف النسخة الاحتياطية", "", "Excel Files (*.xlsx)")
        if not file_path:
            return

        self.progress.setVisible(True)
        self.progress.setValue(0)
        self.btn_restore.setEnabled(False)
        QApplication.processEvents()

        session = Session()
        try:
            # 1. Delete all existing data (Reverse order of dependencies)
            self.progress.setValue(10)
            QApplication.processEvents()
            
            # Deleting in reverse order of MODELS list to satisfy foreign keys
            for table_name, model in reversed(MODELS):
                session.query(model).delete()
            
            session.commit()
            
            # 2. Load data
            xls = pd.ExcelFile(file_path)
            
            total = len(MODELS)
            for i, (sheet_name, model) in enumerate(MODELS):
                progress_val = 10 + int((i / total) * 90)
                self.progress.setValue(progress_val)
                QApplication.processEvents()
                
                if sheet_name in xls.sheet_names:
                    df = pd.read_excel(xls, sheet_name)
                    data = df.to_dict(orient='records')
                    
                    # Handle NaN values (pandas uses NaN for nulls, SQLAlchemy needs None)
                    cleaned_data = []
                    for row in data:
                        cleaned_row = {k: (None if pd.isna(v) else v) for k, v in row.items()}
                        cleaned_data.append(cleaned_row)
                    
                    if cleaned_data:
                        session.execute(model.__table__.insert(), cleaned_data)
                        # Reset sequence to max id (PostgreSQL specific)
                        if 'id' in df.columns and not df.empty:
                            max_id = df['id'].max()
                            if not pd.isna(max_id):
                                seq_name = f"{model.__tablename__}_id_seq"
                                try:
                                    session.execute(text(f"SELECT setval('{seq_name}', {int(max_id)})"))
                                except Exception as e:
                                    print(f"Sequence update failed for {sheet_name}: {e}")

            session.commit()
            self.progress.setValue(100)
            QMessageBox.information(self, "نجاح", "تمت استعادة البيانات بنجاح.")
            
        except Exception as e:
            session.rollback()
            QMessageBox.critical(self, "خطأ", f"فشل الاستعادة: {str(e)}")
        finally:
            session.close()
            self.btn_restore.setEnabled(True)
            self.progress.setVisible(False)