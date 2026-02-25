import json
import os
import sys
from sqlalchemy import create_engine, text

def main():
    # Path to config.json
    if getattr(sys, 'frozen', False):
        base_dir = os.path.dirname(sys.executable)
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(base_dir, 'config.json')

    if not os.path.exists(config_path):
        print(f"Configuration file not found at {config_path}")
        sys.exit(1)

    with open(config_path, 'r') as f:
        config = json.load(f)

    # Database connection parameters
    db_name = config.get('db_name')
    user = config.get('user')
    password = config.get('password')
    host = config.get('host')
    port = config.get('port')

    # Connect to 'postgres' database to check/create the target database
    # We use 'postgres' as the default maintenance database
    postgres_url = f"postgresql://{user}:{password}@{host}:{port}/postgres"
    
    try:
        # isolation_level="AUTOCOMMIT" is required to run CREATE DATABASE
        engine = create_engine(postgres_url, isolation_level="AUTOCOMMIT")
        
        with engine.connect() as conn:
            # Check if database exists
            check_query = text(f"SELECT 1 FROM pg_database WHERE datname = '{db_name}'")
            exists = conn.execute(check_query).fetchone()
            
            if not exists:
                print(f"Database '{db_name}' does not exist. Creating...")
                create_query = text(f"CREATE DATABASE {db_name}")
                conn.execute(create_query)
                print(f"Database '{db_name}' created successfully.")
            else:
                print(f"Database '{db_name}' already exists.")
                
    except Exception as e:
        print(f"Error checking/creating database: {e}")
        sys.exit(1)

    # Now that the database exists, we can import models to create the schema
    print("Initializing schema from models.py...")
    try:
        sys.path.append(base_dir)
        import models
        models.Base.metadata.create_all(models.engine)
        print("Schema initialized successfully.")
    except Exception as e:
        print(f"Error initializing schema: {e}")
        sys.exit(1)

    # Run migrations to ensure schema is up to date
    print("Checking for schema migrations...")
    try:
        import migrate_db
        migrate_db.migrate()
    except Exception as e:
        print(f"Warning: Migration failed: {e}")

if __name__ == "__main__":
    main()