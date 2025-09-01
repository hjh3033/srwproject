"""
Trigger configuration dialog for advanced image matching settings
Based on proposal specification 3.1.2 - Advanced Image Recognition

This module provides a user interface for configuring trigger settings
including advanced matching methods and parameters.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QSpinBox,
    QGroupBox, QCheckBox, QSlider, QDoubleSpinBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap


class TriggerConfigDialog(QDialog):
    """
    Dialog for configuring trigger settings with advanced image matching options.
    Supports template, multiscale_template, and ORB matching methods.
    """
    
    trigger_configured = Signal(dict)  # Emitted when trigger is configured
    
    def __init__(self, parent=None, trigger_data=None):
        super().__init__(parent)
        self.trigger_data = trigger_data or {}
        self.setWindowTitle("고급 트리거 설정")
        self.setModal(True)
        self.resize(500, 700)
        
        self._setup_ui()
        self._populate_fields()
        self._connect_signals()
        
    def _setup_ui(self):
        """Initialize the user interface"""
        layout = QVBoxLayout(self)
        
        # Basic Information Group
        basic_group = QGroupBox("기본 정보")
        basic_layout = QFormLayout(basic_group)
        
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("트리거 이름을 입력하세요")
        basic_layout.addRow("이름:", self.name_edit)
        
        self.action_combo = QComboBox()
        self.action_combo.addItems(["클릭", "카운트", "OCR 카운트"])
        basic_layout.addRow("동작 타입:", self.action_combo)
        
        self.enabled_checkbox = QCheckBox("활성화")
        self.enabled_checkbox.setChecked(True)
        basic_layout.addRow("상태:", self.enabled_checkbox)
        
        layout.addWidget(basic_group)
        
        # Click Coordinates Group
        coords_group = QGroupBox("클릭 좌표")
        coords_layout = QFormLayout(coords_group)
        
        self.x_spin = QSpinBox()
        self.x_spin.setRange(0, 9999)
        coords_layout.addRow("X 좌표:", self.x_spin)
        
        self.y_spin = QSpinBox()
        self.y_spin.setRange(0, 9999)
        coords_layout.addRow("Y 좌표:", self.y_spin)
        
        layout.addWidget(coords_group)
        
        # Advanced Recognition Settings Group
        recognition_group = QGroupBox("고급 이미지 인식 설정")
        recognition_layout = QFormLayout(recognition_group)
        
        # Matching method selection
        self.method_combo = QComboBox()
        self.method_combo.addItems([
            "기본 템플릿 매칭",
            "멀티스케일 템플릿 매칭", 
            "ORB 특징점 매칭"
        ])
        recognition_layout.addRow("매칭 방식:", self.method_combo)
        
        # Confidence threshold
        self.confidence_spin = QDoubleSpinBox()
        self.confidence_spin.setRange(0.1, 1.0)
        self.confidence_spin.setSingleStep(0.05)
        self.confidence_spin.setDecimals(2)
        self.confidence_spin.setValue(0.85)
        recognition_layout.addRow("신뢰도 임계값:", self.confidence_spin)
        
        layout.addWidget(recognition_group)
        
        # Multi-scale Settings Group (initially hidden)
        self.multiscale_group = QGroupBox("멀티스케일 설정")
        multiscale_layout = QFormLayout(self.multiscale_group)
        
        self.scale_min_spin = QDoubleSpinBox()
        self.scale_min_spin.setRange(0.1, 2.0)
        self.scale_min_spin.setSingleStep(0.1)
        self.scale_min_spin.setDecimals(1)
        self.scale_min_spin.setValue(0.8)
        multiscale_layout.addRow("최소 스케일:", self.scale_min_spin)
        
        self.scale_max_spin = QDoubleSpinBox()
        self.scale_max_spin.setRange(0.1, 2.0)
        self.scale_max_spin.setSingleStep(0.1)
        self.scale_max_spin.setDecimals(1)
        self.scale_max_spin.setValue(1.2)
        multiscale_layout.addRow("최대 스케일:", self.scale_max_spin)
        
        self.scale_steps_spin = QSpinBox()
        self.scale_steps_spin.setRange(3, 50)
        self.scale_steps_spin.setValue(10)
        multiscale_layout.addRow("스케일 단계:", self.scale_steps_spin)
        
        layout.addWidget(self.multiscale_group)
        
        # ROI Settings Group
        roi_group = QGroupBox("관심 영역 (ROI) 설정")
        roi_layout = QFormLayout(roi_group)
        
        self.roi_enabled_checkbox = QCheckBox("ROI 사용")
        roi_layout.addRow("", self.roi_enabled_checkbox)
        
        self.roi_x_spin = QSpinBox()
        self.roi_x_spin.setRange(0, 9999)
        roi_layout.addRow("ROI X:", self.roi_x_spin)
        
        self.roi_y_spin = QSpinBox()
        self.roi_y_spin.setRange(0, 9999)
        roi_layout.addRow("ROI Y:", self.roi_y_spin)
        
        self.roi_width_spin = QSpinBox()
        self.roi_width_spin.setRange(1, 9999)
        self.roi_width_spin.setValue(800)
        roi_layout.addRow("ROI 너비:", self.roi_width_spin)
        
        self.roi_height_spin = QSpinBox()
        self.roi_height_spin.setRange(1, 9999)
        self.roi_height_spin.setValue(600)
        roi_layout.addRow("ROI 높이:", self.roi_height_spin)
        
        layout.addWidget(roi_group)
        
        # OCR ROI Settings Group
        self.ocr_roi_group = QGroupBox("OCR 영역 설정")
        ocr_roi_layout = QFormLayout(self.ocr_roi_group)
        
        self.ocr_roi_enabled_checkbox = QCheckBox("OCR ROI 사용")
        ocr_roi_layout.addRow("", self.ocr_roi_enabled_checkbox)
        
        self.ocr_roi_x_spin = QSpinBox()
        self.ocr_roi_x_spin.setRange(-999, 999)
        self.ocr_roi_x_spin.setValue(50)
        ocr_roi_layout.addRow("OCR X 오프셋:", self.ocr_roi_x_spin)
        
        self.ocr_roi_y_spin = QSpinBox()
        self.ocr_roi_y_spin.setRange(-999, 999)
        self.ocr_roi_y_spin.setValue(-10)
        ocr_roi_layout.addRow("OCR Y 오프셋:", self.ocr_roi_y_spin)
        
        self.ocr_roi_width_spin = QSpinBox()
        self.ocr_roi_width_spin.setRange(1, 999)
        self.ocr_roi_width_spin.setValue(100)
        ocr_roi_layout.addRow("OCR 너비:", self.ocr_roi_width_spin)
        
        self.ocr_roi_height_spin = QSpinBox()
        self.ocr_roi_height_spin.setRange(1, 999)
        self.ocr_roi_height_spin.setValue(30)
        ocr_roi_layout.addRow("OCR 높이:", self.ocr_roi_height_spin)
        
        layout.addWidget(self.ocr_roi_group)
        
        # Post-Action Settings Group
        action_group = QGroupBox("후처리 설정")
        action_layout = QFormLayout(action_group)
        
        self.delay_spin = QSpinBox()
        self.delay_spin.setRange(0, 10000)
        self.delay_spin.setValue(500)
        self.delay_spin.setSuffix(" ms")
        action_layout.addRow("동작 후 딜레이:", self.delay_spin)
        
        layout.addWidget(action_group)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.ok_btn = QPushButton("확인")
        self.cancel_btn = QPushButton("취소")
        
        button_layout.addWidget(self.ok_btn)
        button_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(button_layout)
        
        # Initially hide multi-scale and OCR groups
        self.multiscale_group.hide()
        self.ocr_roi_group.hide()
        
    def _populate_fields(self):
        """Populate fields with existing trigger data"""
        if not self.trigger_data:
            return
            
        # Basic information
        self.name_edit.setText(self.trigger_data.get("name", ""))
        self.enabled_checkbox.setChecked(self.trigger_data.get("enabled", True))
        
        action_type = self.trigger_data.get("action_type", "click")
        if action_type == "click":
            self.action_combo.setCurrentText("클릭")
        elif action_type == "count":
            self.action_combo.setCurrentText("카운트")
        elif action_type == "ocr_count":
            self.action_combo.setCurrentText("OCR 카운트")
        
        # Click coordinates
        coords = self.trigger_data.get("click_coordinates", {})
        self.x_spin.setValue(coords.get("x", 0))
        self.y_spin.setValue(coords.get("y", 0))
        
        # Recognition settings
        recognition = self.trigger_data.get("recognition_settings", {})
        method = recognition.get("method", "template")
        
        if method == "template":
            self.method_combo.setCurrentText("기본 템플릿 매칭")
        elif method == "multiscale_template":
            self.method_combo.setCurrentText("멀티스케일 템플릿 매칭")
        elif method == "orb":
            self.method_combo.setCurrentText("ORB 특징점 매칭")
            
        self.confidence_spin.setValue(recognition.get("confidence_threshold", 0.85))
        
        # Multi-scale settings
        multiscale_range = recognition.get("multi_scale_range", [0.8, 1.2, 10])
        if len(multiscale_range) >= 3:
            self.scale_min_spin.setValue(multiscale_range[0])
            self.scale_max_spin.setValue(multiscale_range[1])
            self.scale_steps_spin.setValue(int(multiscale_range[2]))
        
        # ROI settings
        roi = recognition.get("search_roi", None)
        if roi:
            self.roi_enabled_checkbox.setChecked(True)
            self.roi_x_spin.setValue(roi.get("x", 0))
            self.roi_y_spin.setValue(roi.get("y", 0))
            self.roi_width_spin.setValue(roi.get("width", 800))
            self.roi_height_spin.setValue(roi.get("height", 600))
        else:
            self.roi_enabled_checkbox.setChecked(False)
        
        # OCR ROI settings
        ocr_roi = self.trigger_data.get("ocr_roi", None)
        if ocr_roi:
            self.ocr_roi_enabled_checkbox.setChecked(True)
            self.ocr_roi_x_spin.setValue(ocr_roi.get("x", 50))
            self.ocr_roi_y_spin.setValue(ocr_roi.get("y", -10))
            self.ocr_roi_width_spin.setValue(ocr_roi.get("width", 100))
            self.ocr_roi_height_spin.setValue(ocr_roi.get("height", 30))
        else:
            self.ocr_roi_enabled_checkbox.setChecked(False)
        
        # Post-action delay
        self.delay_spin.setValue(self.trigger_data.get("post_action_delay_ms", 500))
        
    def _connect_signals(self):
        """Connect UI signals to handlers"""
        self.method_combo.currentTextChanged.connect(self._on_method_changed)
        self.action_combo.currentTextChanged.connect(self._on_action_changed)
        self.roi_enabled_checkbox.toggled.connect(self._on_roi_toggled)
        self.ocr_roi_enabled_checkbox.toggled.connect(self._on_ocr_roi_toggled)
        self.ok_btn.clicked.connect(self._on_ok_clicked)
        self.cancel_btn.clicked.connect(self.reject)
        
    def _on_method_changed(self, method_text):
        """Handle matching method change"""
        if method_text == "멀티스케일 템플릿 매칭":
            self.multiscale_group.show()
        else:
            self.multiscale_group.hide()
            
        # Adjust dialog size
        self.adjustSize()
        
    def _on_action_changed(self, action_text):
        """Handle action type change"""
        if action_text == "OCR 카운트":
            self.ocr_roi_group.show()
        else:
            self.ocr_roi_group.hide()
            
        # Adjust dialog size
        self.adjustSize()
        
    def _on_roi_toggled(self, enabled):
        """Handle ROI checkbox toggle"""
        self.roi_x_spin.setEnabled(enabled)
        self.roi_y_spin.setEnabled(enabled)
        self.roi_width_spin.setEnabled(enabled)
        self.roi_height_spin.setEnabled(enabled)
        
    def _on_ocr_roi_toggled(self, enabled):
        """Handle OCR ROI checkbox toggle"""
        self.ocr_roi_x_spin.setEnabled(enabled)
        self.ocr_roi_y_spin.setEnabled(enabled)
        self.ocr_roi_width_spin.setEnabled(enabled)
        self.ocr_roi_height_spin.setEnabled(enabled)
        
    def _on_ok_clicked(self):
        """Handle OK button click"""
        # Validate inputs
        if not self.name_edit.text().strip():
            self.name_edit.setFocus()
            return
            
        # Build trigger configuration
        trigger_config = {
            "name": self.name_edit.text().strip(),
            "enabled": self.enabled_checkbox.isChecked(),
            "action_type": self._get_action_type_from_text(self.action_combo.currentText()),
            "trigger_image_path": self.trigger_data.get("trigger_image_path", ""),
            "click_coordinates": {
                "x": self.x_spin.value(),
                "y": self.y_spin.value()
            },
            "recognition_settings": {
                "confidence_threshold": self.confidence_spin.value(),
                "multi_scale_range": [
                    self.scale_min_spin.value(),
                    self.scale_max_spin.value(),
                    self.scale_steps_spin.value()
                ]
            },
            "post_action_delay_ms": self.delay_spin.value()
        }
        
        # Set matching method
        method_text = self.method_combo.currentText()
        if method_text == "기본 템플릿 매칭":
            trigger_config["recognition_settings"]["method"] = "template"
        elif method_text == "멀티스케일 템플릿 매칭":
            trigger_config["recognition_settings"]["method"] = "multiscale_template"
        elif method_text == "ORB 특징점 매칭":
            trigger_config["recognition_settings"]["method"] = "orb"
        
        # Set ROI if enabled
        if self.roi_enabled_checkbox.isChecked():
            trigger_config["recognition_settings"]["search_roi"] = {
                "x": self.roi_x_spin.value(),
                "y": self.roi_y_spin.value(),
                "width": self.roi_width_spin.value(),
                "height": self.roi_height_spin.value()
            }
        else:
            trigger_config["recognition_settings"]["search_roi"] = None
            
        # Set OCR ROI if enabled
        if self.ocr_roi_enabled_checkbox.isChecked():
            trigger_config["ocr_roi"] = {
                "x": self.ocr_roi_x_spin.value(),
                "y": self.ocr_roi_y_spin.value(),
                "width": self.ocr_roi_width_spin.value(),
                "height": self.ocr_roi_height_spin.value()
            }
        else:
            trigger_config["ocr_roi"] = None
            
        # Emit signal and close dialog
        self.trigger_configured.emit(trigger_config)
        self.accept()
        
    def _get_action_type_from_text(self, action_text):
        """Convert action combo text to action_type value"""
        if action_text == "클릭":
            return "click"
        elif action_text == "카운트":
            return "count"
        elif action_text == "OCR 카운트":
            return "ocr_count"
        else:
            return "click"  # Default fallback
        

def test_dialog():
    """Test function for the trigger configuration dialog"""
    import sys
    from PySide6.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    
    # Test with sample data
    sample_trigger = {
        "name": "테스트 트리거",
        "enabled": True,
        "action_type": "click",
        "click_coordinates": {"x": 500, "y": 300},
        "recognition_settings": {
            "method": "multiscale_template",
            "confidence_threshold": 0.8,
            "search_roi": {"x": 100, "y": 100, "width": 800, "height": 600},
            "multi_scale_range": [0.7, 1.3, 15]
        },
        "ocr_roi": None,
        "post_action_delay_ms": 1000
    }
    
    dialog = TriggerConfigDialog(trigger_data=sample_trigger)
    
    def on_trigger_configured(config):
        print("Trigger configured:")
        for key, value in config.items():
            print(f"  {key}: {value}")
            
    dialog.trigger_configured.connect(on_trigger_configured)
    
    if dialog.exec():
        print("Dialog accepted")
    else:
        print("Dialog cancelled")
    
    app.quit()


if __name__ == "__main__":
    test_dialog()