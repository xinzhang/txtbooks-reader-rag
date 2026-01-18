"""Main application entry point."""

import sys
from pathlib import Path

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt

from ui.main_window import MainWindow
from utils.logger import setup_logger


def main():
    """Main entry point for the application."""
    # Setup logging with file output
    log_file = Path("logs/app.log")
    logger = setup_logger("txtbook_reader", log_file=log_file)

    # Enable high DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    # Create application
    app = QApplication(sys.argv)
    app.setApplicationName("TxtBook Reader")
    app.setApplicationDisplayName("TxtBook Reader - Chinese Book Reader")
    app.setOrganizationName("TxtBook Reader")

    # Create and show main window
    try:
        window = MainWindow()
        window.show()
        logger.info("Application started")

        # Run application
        exit_code = app.exec()

        logger.info(f"Application exited with code {exit_code}")
        sys.exit(exit_code)

    except Exception as e:
        logger.error(f"Failed to start application: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
