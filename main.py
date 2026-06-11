"""
Desktop Video Uploader Application
A standalone desktop app for creating social media videos
"""

import sys
import os
import json
import warnings
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt

# Suppress PNG warnings
warnings.filterwarnings("ignore", category=UserWarning)
os.environ['QT_LOGGING_RULES'] = '*.debug=false;qt.qpa.*=false'

# Add current directory to path to ensure local imports work
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from main_window import MainWindow
from version import APP_VERSION

def main():
    """Main application entry point"""
    print("DEBUG: main() function called - starting application")
    
    # Create the application
    app = QApplication(sys.argv)
    app.setApplicationName("Desktop Video Uploader")
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName("VideoUploader")
    
    # Set application style
    app.setStyle('Fusion')
    
    # Create and show the main window
    print("DEBUG: Creating MainWindow instance")
    window = MainWindow()
    print("DEBUG: Showing MainWindow")
    window.showMaximized()
    
    print("DEBUG: Starting application event loop")
    # Start the application event loop
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
