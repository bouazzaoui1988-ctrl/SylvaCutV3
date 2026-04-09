import sys
import os
from sqlalchemy import text, inspect

# Ensure we can import models from current directory
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from models import engine, Base

def migrate():
    print("Starting database migration...")
    
    # 1. Create any missing tables (e.g. permit_approvals, circonscriptions, communes)
    # This uses SQLAlchemy's metadata to create tables that don't exist yet.
    print("Creating missing tables...")
    # This will now create 'enumeration_subjects', 'execution_permits', 'fiches_navettes', 'volumes_exploites' if they don't exist
    Base.metadata.create_all(engine)
    
    # 2. Add missing columns to existing 'permits' table
    # SQLAlchemy create_all does NOT update existing tables, so we do this manually.
    print("Checking 'permits' table schema...")
    inspector = inspect(engine)
    
    # Check if permits table exists (it should, but good to be safe)
    if not inspector.has_table("permits"):
        print("Table 'permits' does not exist (it should have been created by create_all).")
        return

    existing_columns = [c['name'] for c in inspector.get_columns('permits')]
    
    # Define columns to check/add. 
    # Format: (column_name, sql_type_definition)
    columns_to_check = [
        ("dispatch_number", "VARCHAR(100)"),
        ("exploitant_name", "VARCHAR(100)"),
        ("n_tel", "VARCHAR(20)"),
        ("is_institution", "BOOLEAN DEFAULT FALSE"),
        ("circonscription", "VARCHAR(100)"),
        ("commune", "VARCHAR(100)"),
        ("subject_type", "VARCHAR(200)"),
        ("status", "VARCHAR(50) DEFAULT 'Pending'"),
        ("investigation_outcome", "VARCHAR(50)"),
        ("investigation_reason", "VARCHAR(200)"),
        ("enumeration_date", "DATE"),
        ("enumeration_number", "VARCHAR(50)"),
        ("volume_bo", "FLOAT DEFAULT 0.0"),
        ("volume_bi", "FLOAT DEFAULT 0.0"),
        ("volume_bc", "FLOAT DEFAULT 0.0"),
        ("constat", "VARCHAR(1000)"),
        ("present_agents", "VARCHAR(500)"),
        ("address", "VARCHAR(200)"),
        ("intervention_duration", "VARCHAR(100)"),
        ("operation_type", "VARCHAR(50)"),
        ("decision_number", "VARCHAR(50)"),
        ("decision_date", "DATE"),
        ("amount", "FLOAT DEFAULT 0.0"),
        ("payment_date", "DATE"),
        ("receipt_number", "VARCHAR(50)"),
        ("execution_start_date", "DATE"),
        ("execution_end_date", "DATE"),
    ]
    
    with engine.connect() as conn:
        for col_name, col_def in columns_to_check:
            if col_name not in existing_columns:
                print(f"Adding missing column: {col_name}")
                try:
                    conn.execute(text(f"ALTER TABLE permits ADD COLUMN {col_name} {col_def}"))
                    conn.commit()
                    print(f"Successfully added {col_name}")
                except Exception as e:
                    print(f"Failed to add {col_name}: {e}")

    # Check permit_approvals for direct_approval
    print("Checking 'permit_approvals' table schema...")
    if inspector.has_table("permit_approvals"):
        pa_columns = [c['name'] for c in inspector.get_columns('permit_approvals')]
        if "direct_approval" not in pa_columns:
            print("Adding missing column: direct_approval to permit_approvals")
            try:
                with engine.connect() as conn:
                    conn.execute(text("ALTER TABLE permit_approvals ADD COLUMN direct_approval BOOLEAN DEFAULT FALSE"))
                    conn.commit()
                print("Successfully added direct_approval")
            except Exception as e:
                print(f"Failed to add direct_approval: {e}")

    # Check enumeration_subjects for operation_type
    print("Checking 'enumeration_subjects' table schema...")
    if inspector.has_table("enumeration_subjects"):
        es_columns = [c['name'] for c in inspector.get_columns('enumeration_subjects')]
        if "operation_type" not in es_columns:
            print("Adding missing column: operation_type to enumeration_subjects")
            try:
                with engine.connect() as conn:
                    conn.execute(text("ALTER TABLE enumeration_subjects ADD COLUMN operation_type VARCHAR(50)"))
                    conn.commit()
                print("Successfully added operation_type")
            except Exception as e:
                print(f"Failed to add operation_type: {e}")

    # Check enumeration_subjects for etat_de_bois
    if inspector.has_table("enumeration_subjects"):
        es_columns = [c['name'] for c in inspector.get_columns('enumeration_subjects')]
        if "etat_de_bois" not in es_columns:
            print("Adding missing column: etat_de_bois to enumeration_subjects")
            try:
                with engine.connect() as conn:
                    conn.execute(text("ALTER TABLE enumeration_subjects ADD COLUMN etat_de_bois VARCHAR(50)"))
                    conn.commit()
                print("Successfully added etat_de_bois")
            except Exception as e:
                print(f"Failed to add etat_de_bois: {e}")

    # Check volumes_exploites for etat_de_bois
    print("Checking 'volumes_exploites' table schema...")
    if inspector.has_table("volumes_exploites"):
        ve_columns = [c['name'] for c in inspector.get_columns('volumes_exploites')]
        if "etat_de_bois" not in ve_columns:
            print("Adding missing column: etat_de_bois to volumes_exploites")
            try:
                with engine.connect() as conn:
                    conn.execute(text("ALTER TABLE volumes_exploites ADD COLUMN etat_de_bois VARCHAR(50)"))
                    conn.commit()
                print("Successfully added etat_de_bois")
            except Exception as e:
                print(f"Failed to add etat_de_bois: {e}")
    print("Migration finished.")

if __name__ == "__main__":
    migrate()