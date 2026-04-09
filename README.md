# SylvaCut

SylvaCut is a desktop application developed with PyQt6 and SQLAlchemy for managing tree cutting permits and forest exploitation records.

## Features

- **Dashboard**: Visualize permit statuses and statistics.
- **Request Tracking**: Manage the full lifecycle of tree cutting requests.
- **Enumeration (PV de Dénombrement)**: Field survey data entry and PDF generation.
- **Authorizations**: Manage official decisions and financial payments.
- **Reports**: Generate physical and financial reports in PDF and Excel formats.
- **Logistics**: Track timber extraction via transport tickets (Fiches Navettes).
- **Admin Tools**: Backup/Restore data via Excel and manage administrative divisions.

## Installation

1. Clone the repository.
2. Install required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create a `config.json` file in the root directory based on your PostgreSQL setup:
   ```json
   {
       "host": "localhost", "port": "5432", "user": "postgres", "password": "...", "db_name": "sylvacut"
   }
   ```
4. Run `python main.py` to start the application.
