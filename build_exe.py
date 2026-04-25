import os
import sys
import shutil

try:
    import PyInstaller.__main__  # type: ignore
except ImportError:
    print("Error: PyInstaller is not installed. Please run 'pip install pyinstaller'")
    sys.exit(1)

def build():
    # Define the assets path
    assets_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')
    
    # Check if assets directory exists
    if not os.path.exists(assets_path):
        print(f"Warning: Assets directory not found at {assets_path}")
        # Create it if it doesn't exist to prevent build error, though app might miss logos
        os.makedirs(assets_path, exist_ok=True)

    # PyInstaller arguments
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.json')
    if not os.path.exists(config_path):
        print(f"Error: config.json not found at {config_path}. Put config.json in the project root.")
        sys.exit(1)

    args = [
        'main.py',                      # Your entry point script
        '--name=SylvaCut',              # Name of the executable
        '--noconsole',                  # Hide the console window (GUI mode)
        '--onefile',                    # Bundle everything into a single .exe file
        '--clean',                      # Clean cache before building
        
        # Add assets folder: source_path;dest_path (separator is ; on Windows)
        f'--add-data={assets_path}{os.pathsep}assets',
        
        # Add config.json so the onefile app can load it from the temp bundle
        f'--add-data={config_path}{os.pathsep}.',
        
        # Hidden imports often missed by PyInstaller
        '--hidden-import=sqlalchemy.sql.default_comparator',
        '--hidden-import=sqlalchemy.ext.baked',
        '--hidden-import=psycopg2',
        '--hidden-import=pg8000',       # If you use pg8000 driver
        '--hidden-import=report_gen',   # Ensure dynamic imports are caught
        '--hidden-import=num2words',
        '--hidden-import=xlsxwriter',
        
        # Exclude unnecessary heavy modules if not used
        '--exclude-module=tkinter',
        '--exclude-module=matplotlib',
        '--exclude-module=notebook',
        '--exclude-module=scipy',
    ]

    # Optional: Add icon if it exists (must be .ico file)
    icon_path = os.path.join(assets_path, 'logo.ico')
    if os.path.exists(icon_path):
        args.append(f'--icon={icon_path}')

    print("Starting build process...")
    PyInstaller.__main__.run(args)

    # --- Post-build step: Copy config.json to the dist folder ---
    # This ensures the executable can find its configuration file at runtime,
    # keeping it external for easy modification.
    project_root = os.path.dirname(os.path.abspath(__file__))
    src_config = os.path.join(project_root, 'config.json')
    dist_folder = os.path.join(project_root, 'dist')

    if os.path.exists(src_config) and os.path.isdir(dist_folder):
        print(f"Copying '{src_config}' to '{dist_folder}'...")
        shutil.copy(src_config, dist_folder)

    print("Build finished! Check the 'dist' folder.")

if __name__ == "__main__":
    build()
