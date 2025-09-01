"""
Main window GUI implementation using PySide6
Provides the primary user interface for the macro automation tool
"""

from PySide6.QtWidgets import (
    QMainWindow, QVBoxLayout, QHBoxLayout, QWidget, 
    QListWidget, QPushButton, QStatusBar, QLabel,
    QTabWidget, QTableWidget, QTableWidgetItem
)
from PySide6.QtCore import Qt, Signal


class MainWindow(QMainWindow):
    """Main application window with trigger management and control interface"""
    
    # Signals for communicating with engine
    start_macro_signal = Signal()
    stop_macro_signal = Signal()
    pause_macro_signal = Signal()
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("게임 자동화 매크로")
        self.setGeometry(100, 100, 800, 600)
        
        self._setup_ui()
        self._setup_status_bar()
        
    def _setup_ui(self):
        """Initialize the main user interface layout"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout(central_widget)
        
        # Control buttons
        control_layout = QHBoxLayout()
        
        self.start_btn = QPushButton("시작")
        self.stop_btn = QPushButton("중지")
        self.pause_btn = QPushButton("일시정지")
        self.add_trigger_btn = QPushButton("트리거 추가")
        self.delete_trigger_btn = QPushButton("트리거 삭제")
        
        control_layout.addWidget(self.start_btn)
        control_layout.addWidget(self.stop_btn)
        control_layout.addWidget(self.pause_btn)
        control_layout.addStretch()
        control_layout.addWidget(self.add_trigger_btn)
        control_layout.addWidget(self.delete_trigger_btn)
        
        main_layout.addLayout(control_layout)
        
        # Tab widget for triggers and logs
        self.tab_widget = QTabWidget()
        
        # Trigger list tab
        self.trigger_list = QListWidget()
        self.tab_widget.addTab(self.trigger_list, "트리거 목록")
        
        # Item log tab
        self.item_log_table = QTableWidget()
        self.item_log_table.setColumnCount(2)
        self.item_log_table.setHorizontalHeaderLabels(["트리거 이름", "카운트"])
        self.tab_widget.addTab(self.item_log_table, "획득 로그")
        
        main_layout.addWidget(self.tab_widget)
        
    def _setup_status_bar(self):
        """Initialize status bar with state and coordinates display"""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # Status label
        self.status_label = QLabel("대기 중")
        self.status_bar.addWidget(self.status_label)
        
        # Mouse coordinates label
        self.coord_label = QLabel("마우스: (0, 0)")
        self.status_bar.addPermanentWidget(self.coord_label)
        
    def update_status(self, status_text):
        """Update the status display"""
        self.status_label.setText(status_text)
        
    def update_coordinates(self, x, y):
        """Update the mouse coordinate display"""
        self.coord_label.setText(f"마우스: ({x}, {y})")