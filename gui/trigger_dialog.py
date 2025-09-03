"""
Trigger configuration dialog for creating and editing triggers
Implements the interactive trigger creation workflow
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QLineEdit, QPushButton, QSpinBox, QComboBox,
    QGroupBox, QFormLayout
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap


class TriggerDialog(QDialog):
    """Dialog for configuring trigger settings"""
    
    trigger_saved = Signal(dict)  # Emitted when trigger is saved
    
    def __init__(self, trigger_image=None, parent=None):
        super().__init__(parent)
        self.trigger_image = trigger_image
        self.setWindowTitle("트리거 설정")
        self.setModal(True)
        self.resize(400, 500)
        
        self._setup_ui()
        
    def _setup_ui(self):
        """Initialize the trigger configuration interface"""
        layout = QVBoxLayout(self)
        
        # Image preview
        if self.trigger_image:
            image_label = QLabel()
            pixmap = QPixmap()
            # TODO: Convert numpy array to QPixmap for display
            image_label.setPixmap(pixmap)
            image_label.setAlignment(Qt.AlignCenter)
            layout.addWidget(image_label)
        
        # Basic settings group
        basic_group = QGroupBox("기본 설정")
        basic_layout = QFormLayout(basic_group)
        
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("트리거 이름을 입력하세요")
        basic_layout.addRow("이름:", self.name_edit)
        
        self.action_combo = QComboBox()
        self.action_combo.addItems(["클릭", "카운트"])
        basic_layout.addRow("동작:", self.action_combo)
        
        layout.addWidget(basic_group)
        
        # Click coordinates group
        coords_group = QGroupBox("클릭 좌표")
        coords_layout = QFormLayout(coords_group)
        
        self.x_spin = QSpinBox()
        self.x_spin.setRange(0, 9999)
        coords_layout.addRow("X:", self.x_spin)
        
        self.y_spin = QSpinBox()
        self.y_spin.setRange(0, 9999)
        coords_layout.addRow("Y:", self.y_spin)
        
        layout.addWidget(coords_group)
        
        # Recognition settings group
        recognition_group = QGroupBox("인식 설정")
        recognition_layout = QFormLayout(recognition_group)
        
        self.confidence_spin = QSpinBox()
        self.confidence_spin.setRange(1, 100)
        self.confidence_spin.setValue(85)
        self.confidence_spin.setSuffix("%")
        recognition_layout.addRow("신뢰도:", self.confidence_spin)
        
        self.method_combo = QComboBox()
        self.method_combo.addItems(["템플릿 매칭", "특징점 매칭"])
        recognition_layout.addRow("매칭 방식:", self.method_combo)
        
        layout.addWidget(recognition_group)
        
        # Post-action delay group
        delay_group = QGroupBox("동작 후 딜레이")
        delay_layout = QFormLayout(delay_group)
        
        self.delay_spin = QSpinBox()
        self.delay_spin.setRange(0, 10000)
        self.delay_spin.setValue(500)
        self.delay_spin.setSuffix("ms")
        delay_layout.addRow("딜레이:", self.delay_spin)
        
        layout.addWidget(delay_group)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.save_btn = QPushButton("저장")
        self.cancel_btn = QPushButton("취소")
        
        self.save_btn.clicked.connect(self._save_trigger)
        self.cancel_btn.clicked.connect(self.reject)
        
        button_layout.addWidget(self.save_btn)
        button_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(button_layout)
        
    def _save_trigger(self):
        """Save the configured trigger and emit signal"""
        if not self.name_edit.text().strip():
            # TODO: Show validation error
            return
            
        trigger_data = {
            "name": self.name_edit.text().strip(),
            "enabled": True,
            "action_type": "click" if self.action_combo.currentText() == "클릭" else "count",
            "click_coordinates": {
                "x": self.x_spin.value(),
                "y": self.y_spin.value()
            },
            "recognition_settings": {
                "method": "template_matching" if self.method_combo.currentText() == "템플릿 매칭" else "orb",
                "confidence_threshold": self.confidence_spin.value() / 100.0,
                "search_roi": None,  # TODO: Implement ROI selection
                "multi_scale": False
            },
            "post_action_delay_ms": self.delay_spin.value(),
            "trigger_image": self.trigger_image
        }
        
        self.trigger_saved.emit(trigger_data)
        self.accept()