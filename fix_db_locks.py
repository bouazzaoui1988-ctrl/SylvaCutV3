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

    db_name = config.get('db_name')
    user = config.get('user')
    password = config.get('password')
    host = config.get('host')
    port = config.get('port')

    # Connect to 'postgres' database to have administrative rights
    postgres_url = f"postgresql://{user}:{password}@{host}:{port}/postgres"
    
    try:
        engine = create_engine(postgres_url, isolation_level="AUTOCOMMIT")
        
        with engine.connect() as conn:
            print(f"Checking for active connections to '{db_name}'...")
            
            # Query to count connections
            count_query = text(f"SELECT count(*) FROM pg_stat_activity WHERE datname = '{db_name}' AND pid <> pg_backend_pid()")
            count = conn.execute(count_query).scalar()
            print(f"Found {count} active connections.")

            if count > 0:
                print(f"Terminating connections to '{db_name}'...")
                # Query to kill connections
                kill_query = text(f"""
                    SELECT pg_terminate_backend(pid) 
                    FROM pg_stat_activity 
                    WHERE datname = '{db_name}' 
                    AND pid <> pg_backend_pid()
                """)
                conn.execute(kill_query)
                print("Connections terminated.")
            else:
                print("No active connections to terminate.")
                
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()