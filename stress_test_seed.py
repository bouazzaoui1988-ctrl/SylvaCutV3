import random
import datetime
import sys
import os

# Ensure we can import models from current directory
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy.orm import sessionmaker
from models import (engine, Permit, PermitApproval, Circonscription, Commune, 
                   EnumerationSubject, Payment, ExecutionPermit, FicheNavette, VolumeExploite)

Session = sessionmaker(bind=engine)

def seed_structural_data():
    """Seeds basic Circonscriptions and Communes if the database is empty."""
    session = Session()
    if session.query(Circonscription).count() > 0:
        session.close()
        return

    print("Seeding structural data (Circonscriptions & Communes)...")
    # Sample data for testing
    data = {
        "Sidi Ali Ben Youb": [
            ("Sidi Ali Ben Youb", "سيدي علي بن يوب", "Sidi Ali Ben Youb"),
            ("Sidi Danane", "سيدي دمانة", "Sidi Ali Ben Youb"),
            ("Sidi Chaib", "سيدي شعيب", "Sidi Ali Ben Youb")
        ],
        "Telagh": [
            ("Telagh", "تلاغ", "Telagh"),
            ("Mezaourou", "مزاورو", "Telagh"),
            ("Dhaya", "الضاية", "Telagh")
        ],
        "Tenira": [
            ("Tenira", "تنيرة", "Tenira"),
            ("Benachiba Chelia", "بن عشيبة شلية", "Tenira")
        ]
    }

    for circ_name, communes in data.items():
        circ = Circonscription(name=circ_name)
        session.add(circ)
        session.flush()
        for c_name, c_ar, dist in communes:
            commune = Commune(name=c_name, name_ar=c_ar, district=dist, circonscription_id=circ.id)
            session.add(commune)
    
    session.commit()
    session.close()

def generate_random_permits(count=50):
    session = Session()
    
    first_names = ["محمد", "أحمد", "علي", "عمر", "يوسف", "إبراهيم", "خالد", "حسن", "حسين", "عبد الله", "مصطفى", "جمال", "عبد القادر", "هواري", "كريم", "سمير"]
    last_names = ["بن علي", "قادري", "منصوري", "سعيداني", "براهيم", "موساوي", "حداد", "عماري", "بلكبير", "طالبي", "يحياوي", "سليماني", "رحماني", "تواتي"]
    
    subjects_list = ["شجرة بلوط", "شجرة صنوبر", "شجرة زيتون", "شجرة كيتوس", "تنظيف غابة", "قطع خشب ميت", "استغلال غابي"]
    species_list = ["Pin d'Alep", "Eucalyptus", "Chêne liège", "Chêne zeen", "Cyprès"]
    
    statuses = ["Pending", "Investigation", "Enumeration", "AwaitingDecision", "Authorized", "Rejected"]
    # Weight statuses to have more active/completed ones for reports
    status_weights = [0.1, 0.1, 0.1, 0.1, 0.5, 0.1] 
    
    communes = session.query(Commune).all()
    if not communes:
        print("No communes found. Seed failed?")
        return

    print(f"Generating {count} random permits...")
    
    for i in range(count):
        f_name = random.choice(first_names)
        l_name = random.choice(last_names)
        applicant = f"{f_name} {l_name}"
        # Randomly assign a different exploitant for some records
        exploitant = applicant if random.random() > 0.3 else f"{random.choice(first_names)} {random.choice(last_names)}"
        
        commune = random.choice(communes)
        circ = commune.circonscription
        
        status = random.choices(statuses, weights=status_weights, k=1)[0]
        
        base_date = datetime.date(2023, 1, 1)
        submission_date = base_date + datetime.timedelta(days=random.randint(0, 365))
        
        p = Permit(
            applicant_name=applicant,
            exploitant_name=exploitant,
            dispatch_number=f"{random.randint(1000, 9999)}/{submission_date.year}",
            n_tel=f"0{random.choice(['5','6','7'])}{random.randint(10000000, 99999999)}",
            submission_date=submission_date,
            is_institution=random.choice([True, False]),
            circonscription=circ.name,
            commune=commune.name,
            subject_type=random.choice(subjects_list),
            status=status
        )
        
        # Add some specific fields based on status
        if status in ["Rejected", "Authorized", "AwaitingDecision", "Enumeration"]:
             p.investigation_outcome = "Positive" if status != "Rejected" else "Negative"
             if status == "Rejected" and random.choice([True, False]):
                 p.investigation_reason = "رفض بسبب موقع الغابة المحمي"
        
        session.add(p)
        session.flush() # get ID
        
        # Approvals
        services = ["APC", "Service Agricole", "Travaux Publics"]
        for s in services:
            app_status = "Pending"
            if status != "Pending":
                app_status = "Approved" if random.random() > 0.1 else "Rejected"
            
            session.add(PermitApproval(permit_id=p.id, service_name=s, status=app_status))
            
        # If Authorized, generate full lifecycle data for reports
        if status == "Authorized":
            # 1. Enumeration (Planned)
            p.enumeration_date = submission_date + datetime.timedelta(days=random.randint(10, 30))
            p.enumeration_number = f"{random.randint(1, 500)}/{submission_date.year}"
            p.address = f"غابة {random.choice(['سيدي', 'عين', 'جبل'])} {random.randint(1, 100)}"
            
            # Add subjects
            num_subjects = random.randint(1, 5)
            for _ in range(num_subjects):
                sp = random.choice(species_list)
                count = random.randint(5, 50)
                vol_bo = random.uniform(0, 5)
                vol_bi = random.uniform(0, 5)
                vol_bc = random.uniform(0, 10)
                session.add(EnumerationSubject(
                    permit_id=p.id, species=sp, diameter=random.randint(20, 80), height=random.randint(5, 15),
                    count=count, vol_bo=vol_bo, vol_bi=vol_bi, vol_bc=vol_bc,
                    perches=random.randint(0, 10), perchettes=random.randint(0, 20)
                ))
            
            # 2. Decision & Financials
            p.decision_date = p.enumeration_date + datetime.timedelta(days=random.randint(5, 20))
            p.decision_number = f"{random.randint(100, 999)}/{submission_date.year}"
            p.amount = random.uniform(50000, 500000)
            
            # Payments (Full or Partial)
            num_payments = random.randint(1, 3)
            paid_so_far = 0
            for pay_idx in range(num_payments):
                pay_amount = p.amount / num_payments
                pay_date = p.decision_date + datetime.timedelta(days=pay_idx*10)
                session.add(Payment(
                    permit_id=p.id, amount=pay_amount, date=pay_date, 
                    receipt_number=f"REC-{random.randint(10000, 99999)}"
                ))
                paid_so_far += pay_amount
                p.payment_date = pay_date # Last payment date
            
            # 3. Execution
            p.execution_start_date = p.decision_date + datetime.timedelta(days=15)
            p.execution_end_date = p.execution_start_date + datetime.timedelta(days=60)
            
            session.add(ExecutionPermit(
                permit_id=p.id, number=f"EXP-{random.randint(100, 999)}", 
                date=p.execution_start_date, type="الاستغلال"
            ))
            
            # 4. Fiche Navettes (Physical Extraction)
            num_fiches = random.randint(1, 5)
            for f_idx in range(num_fiches):
                f_date = p.execution_start_date + datetime.timedelta(days=f_idx*5)
                fn = FicheNavette(
                    permit_id=p.id, numero_fiche=f"FN-{random.randint(1000, 9999)}", date=f_date,
                    numero_permis_colportage=f"PC-{random.randint(100, 999)}", nombre_ouvriers=random.randint(2, 8),
                    destination_camion=random.choice(["Oran", "SBA", "Tlemcen"]), type_camion="Hyundai", matricule_camion="12345-113-22"
                )
                session.add(fn)
                session.flush()
                
                # Volumes for this fiche
                session.add(VolumeExploite(
                    fiche_id=fn.id, species=random.choice(species_list),
                    vol_bo=random.uniform(0, 2), vol_bi=random.uniform(0, 2), vol_bc=random.uniform(0, 5)
                ))

    session.commit()
    session.close()
    print("Stress test data generated successfully.")

if __name__ == "__main__":
    seed_structural_data()
    generate_random_permits()