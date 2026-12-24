"""Shakoria herbal brand theme and QSS stylesheet for PySide6."""

BRAND_PRIMARY = "#14432F"
BRAND_PRIMARY_HOVER = "#1B593F"
BRAND_GOLD = "#C89B3C"
BRAND_GOLD_LIGHT = "#F6EBD2"
BG_WINDOW = "#F5F4EF"
BG_CARD = "#FFFFFF"
BORDER_SUBTLE = "#DFE4DF"
TEXT_PRIMARY = "#1A241E"
TEXT_MUTED = "#5E6B63"

APP_QSS = f"""
QMainWindow, QWidget#CentralRoot {{
    background-color: {BG_WINDOW};
    color: {TEXT_PRIMARY};
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 13px;
}}

QFrame#Sidebar {{
    background-color: {BRAND_PRIMARY};
    border: none;
}}

QLabel#SidebarBrand {{
    color: #FFFFFF;
    font-size: 17px;
    font-weight: 700;
    padding: 4px 0;
}}

QLabel#SidebarSub {{
    color: {BRAND_GOLD_LIGHT};
    font-size: 11px;
}}

QPushButton#NavButton {{
    background-color: transparent;
    color: #E3EDE7;
    border: none;
    border-radius: 8px;
    padding: 10px 14px;
    text-align: left;
    font-size: 13px;
    font-weight: 500;
}}

QPushButton#NavButton:hover {{
    background-color: {BRAND_PRIMARY_HOVER};
    color: #FFFFFF;
}}

QPushButton#NavButton[active="true"] {{
    background-color: {BRAND_GOLD};
    color: #16221B;
    font-weight: 700;
}}

QFrame#Card {{
    background-color: {BG_CARD};
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 10px;
}}

QLabel#PageTitle {{
    font-size: 21px;
    font-weight: 700;
    color: {BRAND_PRIMARY};
}}

QLabel#PageSubtitle {{
    font-size: 12.5px;
    color: {TEXT_MUTED};
}}

QLabel#SectionTitle {{
    font-size: 14.5px;
    font-weight: 700;
    color: {BRAND_PRIMARY};
}}

QLabel#MutedText {{
    color: {TEXT_MUTED};
    font-size: 12px;
}}

QPushButton {{
    background-color: #FFFFFF;
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 7px;
    padding: 7px 14px;
    font-weight: 600;
}}

QPushButton:hover {{
    border-color: {BRAND_PRIMARY};
}}

QPushButton#PrimaryBtn {{
    background-color: {BRAND_PRIMARY};
    color: #FFFFFF;
    border: none;
}}

QPushButton#PrimaryBtn:hover {{
    background-color: {BRAND_PRIMARY_HOVER};
}}

QPushButton#GoldBtn {{
    background-color: {BRAND_GOLD};
    color: #16221B;
    border: none;
}}

QLineEdit, QComboBox, QSpinBox, QPlainTextEdit {{
    background-color: #FFFFFF;
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 6px;
    padding: 6px 10px;
}}

QTableWidget {{
    background-color: #FFFFFF;
    border: 1px solid {BORDER_SUBTLE};
    border-radius: 8px;
    gridline-color: #EEF1EE;
}}

QHeaderView::section {{
    background-color: #EDF2EE;
    color: {BRAND_PRIMARY};
    font-weight: 700;
    border: none;
    padding: 6px 8px;
}}
"""
