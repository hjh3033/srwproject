"""
SMTP Settings Dialog for email notification configuration
Provides user interface for configuring email notification settings
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QSpinBox,
    QGroupBox, QCheckBox, QTextEdit, QTabWidget, QWidget,
    QMessageBox, QProgressBar
)
from PySide6.QtCore import Qt, Signal, QThread
from PySide6.QtGui import QFont
import json
from notification import test_smtp_connection, send_test_email, list_smtp_presets


class SMTPTestThread(QThread):
    """Thread for testing SMTP connection without blocking UI"""
    test_completed = Signal(bool, str)
    
    def __init__(self, smtp_config, test_email=None):
        super().__init__()
        self.smtp_config = smtp_config
        self.test_email = test_email
        
    def run(self):
        if self.test_email:
            # Test with actual email
            success, message = send_test_email(self.test_email, self.smtp_config)
        else:
            # Just test connection
            success, message = test_smtp_connection(self.smtp_config)
        
        self.test_completed.emit(success, message)


class SMTPSettingsDialog(QDialog):
    """Dialog for configuring SMTP email settings"""
    
    settings_saved = Signal(dict)  # Emitted when settings are saved
    
    def __init__(self, parent=None, current_settings=None):
        super().__init__(parent)
        self.current_settings = current_settings or {}
        self.setWindowTitle("이메일 알림 설정")
        self.setModal(True)
        self.resize(500, 600)
        
        self._setup_ui()
        self._load_current_settings()
        self._connect_signals()
        
    def _setup_ui(self):
        """Initialize the user interface"""
        layout = QVBoxLayout(self)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        layout.addWidget(self.tab_widget)
        
        # SMTP Configuration Tab
        self._setup_smtp_tab()
        
        # Test Tab
        self._setup_test_tab()
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.save_btn = QPushButton("저장")
        self.cancel_btn = QPushButton("취소")
        self.test_connection_btn = QPushButton("연결 테스트")
        
        button_layout.addWidget(self.test_connection_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.save_btn)
        button_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(button_layout)
        
    def _setup_smtp_tab(self):
        """Setup SMTP configuration tab"""
        smtp_widget = QWidget()
        layout = QVBoxLayout(smtp_widget)
        
        # Preset Selection Group
        preset_group = QGroupBox("빠른 설정")
        preset_layout = QFormLayout(preset_group)
        
        self.preset_combo = QComboBox()
        self.preset_combo.addItem("사용자 정의", "custom")
        
        # Add SMTP presets
        presets = list_smtp_presets()
        for provider, config in presets.items():
            self.preset_combo.addItem(config['description'], provider)
            
        preset_layout.addRow("이메일 서비스:", self.preset_combo)
        layout.addWidget(preset_group)
        
        # SMTP Server Settings Group
        server_group = QGroupBox("SMTP 서버 설정")
        server_layout = QFormLayout(server_group)
        
        self.host_edit = QLineEdit()
        self.host_edit.setPlaceholderText("예: smtp.gmail.com")
        server_layout.addRow("SMTP 서버:", self.host_edit)
        
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1, 65535)
        self.port_spin.setValue(587)
        server_layout.addRow("포트:", self.port_spin)
        
        self.tls_checkbox = QCheckBox("TLS 암호화 사용")
        self.tls_checkbox.setChecked(True)
        server_layout.addRow("", self.tls_checkbox)
        
        layout.addWidget(server_group)
        
        # Authentication Group
        auth_group = QGroupBox("인증 정보")
        auth_layout = QFormLayout(auth_group)
        
        self.username_edit = QLineEdit()
        self.username_edit.setPlaceholderText("이메일 주소 또는 사용자명")
        auth_layout.addRow("사용자명:", self.username_edit)
        
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.Password)
        self.password_edit.setPlaceholderText("비밀번호 또는 앱 비밀번호")
        auth_layout.addRow("비밀번호:", self.password_edit)
        
        # Password visibility toggle
        self.show_password_checkbox = QCheckBox("비밀번호 표시")
        auth_layout.addRow("", self.show_password_checkbox)
        
        layout.addWidget(auth_group)
        
        # Notification Settings Group
        notification_group = QGroupBox("알림 설정")
        notification_layout = QFormLayout(notification_group)
        
        self.recipient_edit = QLineEdit()
        self.recipient_edit.setPlaceholderText("알림을 받을 이메일 주소")
        notification_layout.addRow("수신자 이메일:", self.recipient_edit)
        
        self.enabled_checkbox = QCheckBox("이메일 알림 활성화")
        self.enabled_checkbox.setChecked(True)
        notification_layout.addRow("", self.enabled_checkbox)
        
        layout.addWidget(notification_group)
        
        self.tab_widget.addTab(smtp_widget, "SMTP 설정")
        
    def _setup_test_tab(self):
        """Setup test tab"""
        test_widget = QWidget()
        layout = QVBoxLayout(test_widget)
        
        # Test Instructions
        instructions = QLabel(
            "이메일 설정을 테스트하여 올바르게 구성되었는지 확인할 수 있습니다.\n\n"
            "1. '연결 테스트': SMTP 서버 연결 및 인증만 확인\n"
            "2. '테스트 이메일 발송': 실제 테스트 이메일을 발송"
        )
        instructions.setWordWrap(True)
        layout.addWidget(instructions)
        
        # Test Email Group
        test_group = QGroupBox("테스트 이메일 발송")
        test_layout = QFormLayout(test_group)
        
        self.test_email_edit = QLineEdit()
        self.test_email_edit.setPlaceholderText("테스트 이메일을 받을 주소")
        test_layout.addRow("테스트 수신자:", self.test_email_edit)
        
        self.send_test_btn = QPushButton("테스트 이메일 발송")
        test_layout.addRow("", self.send_test_btn)
        
        layout.addWidget(test_group)
        
        # Progress bar for testing
        self.test_progress = QProgressBar()
        self.test_progress.setVisible(False)
        layout.addWidget(self.test_progress)
        
        # Test Results
        results_group = QGroupBox("테스트 결과")
        results_layout = QVBoxLayout(results_group)
        
        self.test_results = QTextEdit()
        self.test_results.setReadOnly(True)
        self.test_results.setMaximumHeight(200)
        font = QFont("Consolas", 9)
        self.test_results.setFont(font)
        results_layout.addWidget(self.test_results)
        
        layout.addWidget(results_group)
        
        layout.addStretch()
        
        self.tab_widget.addTab(test_widget, "테스트")
        
    def _load_current_settings(self):
        """Load current settings into form"""
        if not self.current_settings:
            return
            
        # SMTP settings
        self.host_edit.setText(self.current_settings.get('host', ''))
        self.port_spin.setValue(int(self.current_settings.get('port', 587)))
        self.username_edit.setText(self.current_settings.get('username', ''))
        self.password_edit.setText(self.current_settings.get('password', ''))
        self.tls_checkbox.setChecked(self.current_settings.get('use_tls', True))
        
        # Notification settings
        self.recipient_edit.setText(self.current_settings.get('recipient_email', ''))
        self.enabled_checkbox.setChecked(self.current_settings.get('enabled', True))
        
        # Set test email to recipient email
        self.test_email_edit.setText(self.current_settings.get('recipient_email', ''))
        
    def _connect_signals(self):
        """Connect UI signals to handlers"""
        self.preset_combo.currentIndexChanged.connect(self._on_preset_changed)
        self.show_password_checkbox.toggled.connect(self._on_show_password_toggled)
        self.test_connection_btn.clicked.connect(self._test_connection)
        self.send_test_btn.clicked.connect(self._send_test_email)
        self.save_btn.clicked.connect(self._save_settings)
        self.cancel_btn.clicked.connect(self.reject)
        
    def _on_preset_changed(self, index):
        """Handle preset selection change"""
        preset_data = self.preset_combo.itemData(index)
        if preset_data == "custom":
            return
            
        from notification import get_smtp_preset
        preset_config = get_smtp_preset(preset_data)
        
        if preset_config:
            self.host_edit.setText(preset_config.get('host', ''))
            self.port_spin.setValue(int(preset_config.get('port', 587)))
            self.tls_checkbox.setChecked(preset_config.get('use_tls', True))
            
    def _on_show_password_toggled(self, show):
        """Toggle password visibility"""
        if show:
            self.password_edit.setEchoMode(QLineEdit.Normal)
        else:
            self.password_edit.setEchoMode(QLineEdit.Password)
            
    def _get_current_smtp_config(self):
        """Get current SMTP configuration from form"""
        return {
            'host': self.host_edit.text().strip(),
            'port': str(self.port_spin.value()),
            'username': self.username_edit.text().strip(),
            'password': self.password_edit.text(),
            'use_tls': self.tls_checkbox.isChecked()
        }
        
    def _test_connection(self):
        """Test SMTP connection"""
        smtp_config = self._get_current_smtp_config()
        
        # Validate required fields
        if not all([smtp_config['host'], smtp_config['username'], smtp_config['password']]):
            QMessageBox.warning(self, "입력 확인", "호스트, 사용자명, 비밀번호를 모두 입력해주세요.")
            return
            
        # Start test in background thread
        self._start_test(smtp_config, None)
        
    def _send_test_email(self):
        """Send test email"""
        smtp_config = self._get_current_smtp_config()
        test_email = self.test_email_edit.text().strip()
        
        # Validate required fields
        if not all([smtp_config['host'], smtp_config['username'], smtp_config['password']]):
            QMessageBox.warning(self, "입력 확인", "SMTP 설정을 모두 입력해주세요.")
            return
            
        if not test_email:
            QMessageBox.warning(self, "입력 확인", "테스트 이메일 주소를 입력해주세요.")
            return
            
        # Start test in background thread
        self._start_test(smtp_config, test_email)
        
    def _start_test(self, smtp_config, test_email=None):
        """Start SMTP test in background thread"""
        # Show progress
        self.test_progress.setVisible(True)
        self.test_progress.setRange(0, 0)  # Indeterminate progress
        
        # Disable test buttons
        self.test_connection_btn.setEnabled(False)
        self.send_test_btn.setEnabled(False)
        
        # Clear previous results
        self.test_results.clear()
        
        if test_email:
            self.test_results.append("테스트 이메일 발송 중...")
        else:
            self.test_results.append("SMTP 연결 테스트 중...")
            
        # Start test thread
        self.test_thread = SMTPTestThread(smtp_config, test_email)
        self.test_thread.test_completed.connect(self._on_test_completed)
        self.test_thread.start()
        
    def _on_test_completed(self, success, message):
        """Handle test completion"""
        # Hide progress
        self.test_progress.setVisible(False)
        
        # Re-enable test buttons
        self.test_connection_btn.setEnabled(True)
        self.send_test_btn.setEnabled(True)
        
        # Show results
        if success:
            self.test_results.append(f"✅ 성공: {message}")
        else:
            self.test_results.append(f"❌ 실패: {message}")
            
        # Clean up thread
        self.test_thread.deleteLater()
        
    def _save_settings(self):
        """Save SMTP settings"""
        # Validate required fields
        smtp_config = self._get_current_smtp_config()
        recipient_email = self.recipient_edit.text().strip()
        
        if self.enabled_checkbox.isChecked():
            if not all([smtp_config['host'], smtp_config['username'], smtp_config['password']]):
                QMessageBox.warning(
                    self,
                    "입력 확인", 
                    "이메일 알림을 활성화하려면 SMTP 설정을 모두 입력해주세요."
                )
                return
                
            if not recipient_email:
                QMessageBox.warning(
                    self,
                    "입력 확인",
                    "수신자 이메일 주소를 입력해주세요."
                )
                return
        
        # Create settings dictionary
        settings = {
            'enabled': self.enabled_checkbox.isChecked(),
            'host': smtp_config['host'],
            'port': smtp_config['port'],
            'username': smtp_config['username'],
            'password': smtp_config['password'],
            'use_tls': smtp_config['use_tls'],
            'recipient_email': recipient_email
        }
        
        # Emit settings and close
        self.settings_saved.emit(settings)
        self.accept()


if __name__ == "__main__":
    import sys
    from PySide6.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    
    # Test dialog with sample settings
    sample_settings = {
        'enabled': True,
        'host': 'smtp.gmail.com',
        'port': '587',
        'username': 'user@gmail.com',
        'password': '',
        'use_tls': True,
        'recipient_email': 'notify@example.com'
    }
    
    dialog = SMTPSettingsDialog(current_settings=sample_settings)
    
    def on_settings_saved(settings):
        print("Settings saved:")
        for key, value in settings.items():
            if key == 'password':
                print(f"  {key}: {'*' * len(value)}")
            else:
                print(f"  {key}: {value}")
                
    dialog.settings_saved.connect(on_settings_saved)
    
    if dialog.exec():
        print("Dialog accepted")
    else:
        print("Dialog cancelled")
        
    sys.exit()