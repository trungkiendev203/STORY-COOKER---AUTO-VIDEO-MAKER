"""
STORY COOKER - Main Entry Point
Automated Video Storytelling Tool
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

import customtkinter as ctk
from config import WINDOW, COLORS

def main():
    """Main application entry point"""
    
    # Set appearance mode and color theme
    ctk.set_appearance_mode("light")  # Force light mode (Windows standard)
    ctk.set_default_color_theme("blue")
    
    # Create main window
    app = ctk.CTk()
    app.title(WINDOW["title"])
    app.geometry(f"{WINDOW['width']}x{WINDOW['height']}")
    app.minsize(WINDOW["min_width"], WINDOW["min_height"])
    
    # Configure window background
    app.configure(fg_color=COLORS["background"])
    
    # Initialize UI
    from ui.main_window import MainWindow
    main_window = MainWindow(app)

    
    # Start event loop
    app.mainloop()

if __name__ == "__main__":
    main()
