from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                             QDateEdit, QPushButton, QTableWidget, QTableWidgetItem, QGridLayout,
                             QHeaderView, QGroupBox, QDoubleSpinBox, QMessageBox, QFrame)
from PyQt6.QtCore import Qt, QDate
from sqlalchemy.orm import sessionmaker
from models import engine, Permit, Payment

Session = sessionmaker(bind=engine)

class PaymentTab(QWidget):
    def __init__(self, permit_id):
        super().__init__()
        self.permit_id = permit_id
        self.init_ui()
        self.load_data()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Stats Cards
        stats_layout = QHBoxLayout()
        self.card_total = self.create_stat_card("المبلغ الإجمالي", "0.00 DA")
        self.card_paid = self.create_stat_card("المبلغ المدفوع", "0.00 DA", "green")
        self.card_remaining = self.create_stat_card("المبلغ المتبقي", "0.00 DA", "orange")
        
        stats_layout.addWidget(self.card_total)
        stats_layout.addWidget(self.card_paid)
        stats_layout.addWidget(self.card_remaining)
        layout.addLayout(stats_layout)

        # Add Payment Form
        form_group = QGroupBox("إضافة دفعة جديدة")
        form_layout = QGridLayout()
        
        self.input_amount = QDoubleSpinBox()
        self.input_amount.setRange(0, 1000000000)
        self.input_amount.setSuffix(" DA")
        
        self.input_date = QDateEdit(QDate.currentDate())
        self.input_date.setCalendarPopup(True)
        
        self.input_receipt = QLineEdit()
        self.input_receipt.setPlaceholderText("رقم الإيصال")
        
        self.input_exploitant = QLineEdit()
        self.input_exploitant.setPlaceholderText("اسم المستغل (في حالة اختلافه عن صاحب الطلب)")

        btn_add = QPushButton("إضافة دفعة")
        btn_add.clicked.connect(self.add_payment)
        
        form_layout.addWidget(QLabel("المبلغ:"), 0, 0)
        form_layout.addWidget(self.input_amount, 0, 1)
        form_layout.addWidget(QLabel("التاريخ:"), 0, 2)
        form_layout.addWidget(self.input_date, 0, 3)
        
        form_layout.addWidget(QLabel("رقم الإيصال:"), 1, 0)
        form_layout.addWidget(self.input_receipt, 1, 1)
        form_layout.addWidget(QLabel("اسم المستغل:"), 1, 2)
        form_layout.addWidget(self.input_exploitant, 1, 3)
        form_layout.addWidget(btn_add, 1, 4)
        
        form_group.setLayout(form_layout)
        layout.addWidget(form_group)

        # Payments Table
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["المبلغ (DA)", "تاريخ الدفع", "رقم الإيصال", ""])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout.addWidget(self.table)

    def create_stat_card(self, title, value, color="black"):
        frame = QFrame()
        frame.setFrameShape(QFrame.Shape.StyledPanel)
        frame.setStyleSheet(f"background-color: white; border-radius: 5px; border: 1px solid #ddd;")
        l = QVBoxLayout(frame)
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("color: gray; font-size: 12px;")
        lbl_val = QLabel(value)
        lbl_val.setStyleSheet(f"color: {color}; font-size: 18px; font-weight: bold;")
        l.addWidget(lbl_title)
        l.addWidget(lbl_val)
        return frame

    def load_data(self):
        session = Session()
        try:
            permit = session.query(Permit).get(self.permit_id)
            if not permit: return
            
            total_amount = permit.amount or 0.0
            payments = permit.payments
            total_paid = sum(p.amount for p in payments)
            remaining = total_amount - total_paid
            
            # Update exploitant name field
            self.input_exploitant.setText(permit.exploitant_name or "")

            # Update Stats
            self.update_stat_label(self.card_total, f"{total_amount:,.2f} DA")
            self.update_stat_label(self.card_paid, f"{total_paid:,.2f} DA")
            self.update_stat_label(self.card_remaining, f"{remaining:,.2f} DA")
            
            # Update Table
            self.table.setRowCount(0)
            for row, p in enumerate(payments):
                self.table.insertRow(row)
                self.table.setItem(row, 0, QTableWidgetItem(f"{p.amount:,.2f}"))
                self.table.setItem(row, 1, QTableWidgetItem(str(p.date)))
                self.table.setItem(row, 2, QTableWidgetItem(p.receipt_number))
                
                btn_del = QPushButton("X")
                btn_del.setStyleSheet("color: red; font-weight: bold;")
                btn_del.clicked.connect(lambda checked, pid=p.id: self.delete_payment(pid))
                self.table.setCellWidget(row, 3, btn_del)
                
        finally:
            session.close()

    def update_stat_label(self, card, text):
        card.layout().itemAt(1).widget().setText(text)

    def add_payment(self):
        amount = self.input_amount.value()
        if amount <= 0:
            QMessageBox.warning(self, "تنبيه", "المبلغ يجب أن يكون موجباً.")
            return
        
        receipt = self.input_receipt.text().strip()
        if not receipt:
            QMessageBox.warning(self, "تنبيه", "رقم الإيصال مطلوب.")
            return
            
        exploitant_name = self.input_exploitant.text().strip()

        session = Session()
        try:
            new_payment = Payment(
                permit_id=self.permit_id,
                amount=amount,
                date=self.input_date.date().toPyDate(),
                receipt_number=receipt
            )
            session.add(new_payment)
            
            # Update permit payment_date to the new payment date
            permit = session.query(Permit).get(self.permit_id)
            if permit:
                permit.payment_date = new_payment.date
                if exploitant_name:
                    permit.exploitant_name = exploitant_name
            
            session.commit()
            
            self.input_amount.setValue(0)
            self.input_receipt.clear()
            self.load_data()
            QMessageBox.information(self, "نجاح", "تمت إضافة الدفعة بنجاح.")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", str(e))
        finally:
            session.close()

    def delete_payment(self, payment_id):
        if QMessageBox.question(self, "تأكيد", "هل أنت متأكد من حذف هذه الدفعة؟", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            session = Session()
            try:
                payment = session.query(Payment).get(payment_id)
                if payment:
                    session.delete(payment)
                    session.flush()
                    
                    # Update permit payment_date based on remaining payments
                    permit = session.query(Permit).get(self.permit_id)
                    if permit:
                        last_payment = session.query(Payment).filter(Payment.permit_id == self.permit_id).order_by(Payment.date.desc()).first()
                        permit.payment_date = last_payment.date if last_payment else None
                    
                    session.commit()
                    self.load_data()
            except Exception as e:
                QMessageBox.critical(self, "خطأ", str(e))
            finally:
                session.close()