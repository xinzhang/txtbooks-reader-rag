#!/usr/bin/env python3
"""
Quick start script for TxtBook Reader.
Run this script to launch the application.
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import main

if __name__ == "__main__":
    main()
