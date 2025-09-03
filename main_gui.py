"""
Main GUI window for macro automation program
Based on proposal specification 2.1.1 - Main Window Layout
Integrated with threading model from specification 2.2.2

This module implements the primary user interface using PySide6
with trigger list management and control buttons, integrated with
the automation engine running in a separate thread.
"""

import sys
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
    QWidget, QListWidget, QPushButton, QStatusBar, QLabel,
    QMenuBar, QMenu, QFileDialog, QMessageBox
)
from PySide6.QtCore import QTimer, Slot
from PySide6.QtGui import QAction
import pyautogui

# Import automation engine classes
from engine.automation_engine import AutomationEngine
# Import profile manager
from profile_manager import ProfileManager
# Import trigger configuration dialog
from trigger_config_dialog import TriggerConfigDialog
# Import SMTP settings dialog and notification system
from smtp_settings_dialog import SMTPSettingsDialog
from notification import send_email_alert, create_error_alert_email
# Import screen overlay for trigger creation
from overlay import ScreenOverlay


class MainWindow(QMainWindow):
    """Main application window with trigger management and control interface"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("게임 자동화 매크로 프로그램")
        self.setGeometry(100, 100, 800, 600)
        
        # Initialize automation system
        self._setup_automation_engine()
        
        # Initialize profile manager
        self._setup_profile_manager()
        
        # Initialize notification settings
        self._setup_notification_system()
        
        self._setup_menu_bar()
        self._setup_ui()
        self._setup_status_bar()
        self._setup_mouse_tracking()
        
        # Connect engine signals to GUI slots
        self._connect_engine_signals()
        
    def _setup_automation_engine(self):
        """Initialize automation engine"""
        # Create automation engine directly
        self.automation_engine = AutomationEngine(None)  # state_machine will be initialized later
        
        # Current triggers list (will be managed by ProfileManager)
        self.current_triggers = []
        
    def _connect_engine_signals(self):
        """Connect automation engine signals to GUI slots"""
        # Connect status updates to status bar
        self.automation_engine.status_update.connect(self.on_status_updated)
        
        # Connect item counting to trigger list updates
        self.automation_engine.item_counted.connect(self.on_item_counted)
        
        # Connect error handling
        self.automation_engine.error_occurred.connect(self.on_error_occurred)
        
    def _setup_profile_manager(self):
        """Initialize profile manager for save/load functionality"""
        self.profile_manager = ProfileManager()
        
    def _setup_notification_system(self):
        """Initialize email notification system"""
        self.smtp_settings = {
            'enabled': False,
            'host': '',
            'port': '587',
            'username': '',
            'password': '',
            'use_tls': True,
            'recipient_email': ''
        }
        
    def _setup_menu_bar(self):
        """Setup menu bar with profile save/load actions"""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu('파일(&F)')
        
        # Save profile action
        save_action = QAction('프로필 저장(&S)', self)
        save_action.setShortcut('Ctrl+S')
        save_action.setStatusTip('현재 트리거 프로필을 JSON 파일로 저장')
        save_action.triggered.connect(self.save_profile)
        file_menu.addAction(save_action)
        
        # Load profile action
        load_action = QAction('프로필 불러오기(&O)', self)
        load_action.setShortcut('Ctrl+O')
        load_action.setStatusTip('JSON 파일에서 트리거 프로필을 불러오기')
        load_action.triggered.connect(self.load_profile)
        file_menu.addAction(load_action)
        
        file_menu.addSeparator()
        
        # Create sample profile action
        sample_action = QAction('샘플 프로필 생성(&C)', self)
        sample_action.setStatusTip('테스트용 샘플 프로필을 생성')
        sample_action.triggered.connect(self.create_sample_profile)
        file_menu.addAction(sample_action)
        
        file_menu.addSeparator()
        
        # Exit action
        exit_action = QAction('종료(&X)', self)
        exit_action.setShortcut('Ctrl+Q')
        exit_action.setStatusTip('프로그램 종료')
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Settings menu
        settings_menu = menubar.addMenu('설정(&S)')
        
        # Email notification settings action
        email_settings_action = QAction('이메일 알림 설정(&E)', self)
        email_settings_action.setStatusTip('SMTP 이메일 알림 설정')
        email_settings_action.triggered.connect(self.open_email_settings)
        settings_menu.addAction(email_settings_action)
        
    def _setup_ui(self):
        """Initialize the main user interface layout"""
        # Create central widget and set it
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Create main vertical layout
        main_layout = QVBoxLayout(central_widget)
        
        # Create and add trigger list widget (top section)
        self.trigger_list = QListWidget()
        self.trigger_list.setMinimumHeight(400)
        main_layout.addWidget(self.trigger_list)
        
        # Create horizontal layout for control buttons (bottom section)
        button_layout = QHBoxLayout()
        
        # Create control buttons
        self.start_button = QPushButton("시작")
        self.stop_button = QPushButton("중지")
        self.add_trigger_button = QPushButton("트리거 추가")
        self.delete_trigger_button = QPushButton("트리거 삭제")
        
        # Add buttons to horizontal layout
        button_layout.addWidget(self.start_button)
        button_layout.addWidget(self.stop_button)
        button_layout.addWidget(self.add_trigger_button)
        button_layout.addWidget(self.delete_trigger_button)
        
        # Add button layout to main layout
        main_layout.addLayout(button_layout)
        
        # Connect button signals to slots
        self.start_button.clicked.connect(self.on_start)
        self.stop_button.clicked.connect(self.on_stop)
        self.add_trigger_button.clicked.connect(self.on_add_trigger)
        self.delete_trigger_button.clicked.connect(self.on_remove_trigger)
        
    def _setup_status_bar(self):
        """Initialize status bar with state and coordinates display"""
        # Create and set status bar
        status_bar = QStatusBar()
        self.setStatusBar(status_bar)
        
        # Create status label (left side)
        self.status_label = QLabel("대기 중")
        status_bar.addWidget(self.status_label)
        
        # Create mouse coordinates label (right side)
        self.coordinates_label = QLabel("마우스: (0, 0)")
        status_bar.addPermanentWidget(self.coordinates_label)
        
    def _setup_mouse_tracking(self):
        """Setup real-time mouse coordinate tracking"""
        # Create timer for updating mouse coordinates
        self.mouse_timer = QTimer()
        self.mouse_timer.timeout.connect(self._update_mouse_coordinates)
        self.mouse_timer.start(100)  # Update every 100ms
        
    def _update_mouse_coordinates(self):
        """Update mouse coordinates in status bar"""
        try:
            # Get current mouse position
            x, y = pyautogui.position()
            self.coordinates_label.setText(f"마우스: ({x}, {y})")
        except Exception:
            # Handle any errors silently
            pass
    
    def update_status(self, status_text):
        """Update the program status display"""
        self.status_label.setText(status_text)
    
    # Button slot methods
    def on_start(self):
        """Handle start button click - Start automation"""
        try:
            # Update button states
            self.start_button.setEnabled(False)
            self.stop_button.setEnabled(True)
            
            # Check if we have triggers to run
            if not self.current_triggers:
                QMessageBox.warning(
                    self,
                    "경고",
                    "실행할 트리거가 없습니다.\n'파일 > 샘플 프로필 생성' 또는 '프로필 불러오기'를 사용해주세요."
                )
                self.start_button.setEnabled(True)
                self.stop_button.setEnabled(False)
                return
            
            # Start automation with current triggers
            self.automation_engine.triggers = self.current_triggers
            self.automation_engine.start()
            
            self.refresh_trigger_list()
            
            self.update_status("자동화 시작 중...")
            
        except Exception as e:
            self.update_status(f"시작 오류: {str(e)}")
            self.start_button.setEnabled(True)
            self.stop_button.setEnabled(False)
    
    def on_stop(self):
        """Handle stop button click - Stop automation"""
        try:
            # Update button states
            self.start_button.setEnabled(True)
            self.stop_button.setEnabled(False)
            
            # Stop automation
            self.automation_engine.stop()
            self.automation_engine.wait()
            
            self.update_status("자동화 중지 중...")
            
        except Exception as e:
            self.update_status(f"중지 오류: {str(e)}")
            
    # Signal slot methods for engine communication
    @Slot(str)
    def on_status_updated(self, status_message):
        """Handle status updates from automation engine"""
        self.update_status(status_message)
        
    @Slot(str, int)
    def on_item_counted(self, item_name, count):
        """Handle item counting updates from automation engine"""
        status_msg = f"아이템 발견: {item_name} x{count}"
        self.update_status(status_msg)
        
        # Add to trigger list with count
        for i in range(self.trigger_list.count()):
            item = self.trigger_list.item(i)
            if item_name in item.text():
                # Update existing item with count
                original_text = item.text().split(' (')[0]  # Remove existing count
                item.setText(f"{original_text} (총 {count}개 발견)")
                break
                
    @Slot(str)
    def on_error_occurred(self, error_message):
        """Handle error messages from automation engine - Enhanced with email notifications"""
        try:
            self.update_status(f"오류: 자동화 엔진에서 치명적 오류 발생")
            
            # Reset button states on error
            self.start_button.setEnabled(True)
            self.stop_button.setEnabled(False)
            
            # Show error message box to user
            QMessageBox.critical(
                self,
                "자동화 시스템 오류",
                f"자동화 시스템에서 치명적인 오류가 발생하여 중단되었습니다.\n\n"
                f"오류 내용:\n{error_message[:500]}{'...' if len(error_message) > 500 else ''}\n\n"
                f"상세한 오류 정보가 이메일로 발송됩니다."
            )
            
            # Send email notification if configured
            if self.smtp_settings.get('enabled', False):
                self._send_error_email(error_message)
            else:
                # Offer to configure email notifications
                reply = QMessageBox.question(
                    self,
                    "이메일 알림 설정",
                    "이메일 알림이 설정되지 않았습니다.\n"
                    "오류 발생 시 자동으로 알림을 받으시겠습니까?",
                    QMessageBox.Yes | QMessageBox.No
                )
                
                if reply == QMessageBox.Yes:
                    self.open_email_settings()
            
        except Exception as e:
            # Handle errors in error handling (meta-error handling)
            print(f"오류 처리 중 추가 오류 발생: {e}")
            QMessageBox.critical(
                self,
                "시스템 오류",
                f"오류 처리 중 추가 문제가 발생했습니다: {str(e)}"
            )
        
    def closeEvent(self, event):
        """Handle window close event - ensure clean shutdown"""
        try:
            # Stop automation if running
            if self.automation_engine.isRunning():
                self.automation_engine.stop()
            self.automation_engine.wait()
                
            # Stop mouse tracking timer
            if hasattr(self, 'mouse_timer'):
                self.mouse_timer.stop()
                
            event.accept()
            
        except Exception as e:
            print(f"Shutdown error: {e}")
            event.accept()
    
    def on_add_trigger(self):
        """Handle add trigger button click - start screen overlay selection"""
        try:
            self.update_status("화면 영역을 선택하여 트리거 이미지를 생성하세요...")
            
            # Hide main window temporarily to avoid interference
            self.hide()
            
            # Create and show screen overlay
            self.screen_overlay = ScreenOverlay()
            self.screen_overlay.region_selected.connect(self._on_region_selected)
            self.screen_overlay.show_selection_overlay()
            
        except Exception as e:
            # Restore main window if error occurs
            self.show()
            QMessageBox.critical(self, "오류", f"화면 오버레이 생성 오류: {str(e)}")
    
    def _on_region_selected(self, region_rect):
        """Handle region selection from screen overlay"""
        try:
            # Ensure overlay is properly cleaned up
            if hasattr(self, 'screen_overlay') and self.screen_overlay:
                self.screen_overlay.hide()
                self.screen_overlay.close()
                self.screen_overlay.deleteLater()
                self.screen_overlay = None
            
            # Process events to ensure overlay cleanup
            from PySide6.QtWidgets import QApplication
            QApplication.processEvents()
            
            # Small delay to ensure complete overlay cleanup
            from PySide6.QtCore import QTimer
            QTimer.singleShot(200, lambda: self._process_region_selection(region_rect))
            
        except Exception as e:
            self.show()  # Ensure window is visible
            QMessageBox.critical(self, "오류", f"영역 선택 처리 오류: {str(e)}")
    
    def _process_region_selection(self, region_rect):
        """Process the selected region after overlay cleanup"""
        try:
            # Restore main window
            self.show()
            self.raise_()
            self.activateWindow()
            
            # Capture the selected region as image
            trigger_image_path = self._capture_region_image(region_rect)
            
            if trigger_image_path:
                # Create trigger configuration dialog with captured image
                trigger_data = {
                    "trigger_image_path": trigger_image_path,
                    "click_coordinates": {
                        "x": region_rect.center().x(),
                        "y": region_rect.center().y()
                    }
                }
                
                dialog = TriggerConfigDialog(self, trigger_data)
                dialog.trigger_configured.connect(self._on_trigger_configured)
                
                # Show configuration dialog
                if dialog.exec():
                    self.update_status("트리거가 성공적으로 구성되었습니다")
                else:
                    self.update_status("트리거 추가가 취소되었습니다")
            else:
                self.update_status("이미지 캡처 실패 - 트리거 추가 중단")
                
        except Exception as e:
            self.show()  # Ensure window is visible
            QMessageBox.critical(self, "오류", f"영역 선택 처리 오류: {str(e)}")
            
    def _capture_region_image(self, region_rect):
        """Capture the selected screen region as an image file"""
        try:
            import os
            from datetime import datetime
            import cv2
            import numpy as np
            
            # Create triggers directory if it doesn't exist
            triggers_dir = "triggers"
            os.makedirs(triggers_dir, exist_ok=True)
            
            # Generate unique filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"trigger_{timestamp}.png"
            filepath = os.path.join(triggers_dir, filename)
            
            # Capture the entire screen first
            screenshot = pyautogui.screenshot()
            screenshot_np = np.array(screenshot)
            screenshot_cv = cv2.cvtColor(screenshot_np, cv2.COLOR_RGB2BGR)
            
            # Extract the selected region
            x, y, w, h = region_rect.x(), region_rect.y(), region_rect.width(), region_rect.height()
            
            # Ensure coordinates are within screen bounds
            screen_width, screen_height = screenshot.size
            x = max(0, min(x, screen_width - 1))
            y = max(0, min(y, screen_height - 1))
            w = min(w, screen_width - x)
            h = min(h, screen_height - y)
            
            if w > 0 and h > 0:
                # Crop the region
                cropped_image = screenshot_cv[y:y+h, x:x+w]
                
                # Save the cropped image
                cv2.imwrite(filepath, cropped_image)
                
                self.update_status(f"트리거 이미지 저장됨: {filename}")
                return filepath
            else:
                self.update_status("유효하지 않은 영역 크기")
                return None
                
        except Exception as e:
            self.update_status(f"이미지 캡처 오류: {str(e)}")
            return None
            
    def _on_trigger_configured(self, trigger_config):
        """Handle trigger configured from dialog"""
        try:
            # Add trigger to current list
            self.current_triggers.append(trigger_config)
            
            # Refresh display
            self.refresh_trigger_list()
            
            # Show success message
            method_name = trigger_config.get("recognition_settings", {}).get("method", "template")
            method_display = {
                "template": "기본 템플릿",
                "multiscale_template": "멀티스케일 템플릿", 
                "orb": "ORB 특징점"
            }.get(method_name, method_name)
            
            QMessageBox.information(
                self,
                "트리거 추가됨",
                f"트리거가 성공적으로 추가되었습니다.\n\n"
                f"이름: {trigger_config.get('name', 'Unknown')}\n"
                f"동작: {trigger_config.get('action_type', 'click')}\n"
                f"매칭 방식: {method_display}\n"
                f"신뢰도: {trigger_config.get('recognition_settings', {}).get('confidence_threshold', 0.85):.2f}"
            )
            
            self.update_status(f"트리거 추가됨: {trigger_config.get('name', 'Unknown')} ({method_display})")
            
        except Exception as e:
            QMessageBox.critical(self, "오류", f"트리거 구성 처리 오류: {str(e)}")
    
    def on_remove_trigger(self):
        """Handle remove trigger button click"""
        current_item = self.trigger_list.currentItem()
        if current_item:
            # Remove selected item from list
            row = self.trigger_list.row(current_item)
            self.trigger_list.takeItem(row)
            self.update_status(f"트리거 삭제됨: {current_item.text()}")
        else:
            self.update_status("삭제할 트리거를 선택해주세요")
        # TODO: Implement actual trigger removal from engine
        
    def refresh_trigger_list(self):
        """Refresh the trigger list display"""
        self.trigger_list.clear()
        for trigger in self.current_triggers:
            if trigger.get('enabled', True):
                action_type = trigger.get('action_type', 'unknown')
                name = trigger.get('name', 'Unknown')
                self.trigger_list.addItem(f"[{action_type}] {name}")
                
    # Profile management methods
    def save_profile(self):
        """Handle save profile menu action"""
        try:
            if not self.current_triggers:
                QMessageBox.information(
                    self,
                    "정보",
                    "저장할 트리거가 없습니다."
                )
                return
                
            # Get file path using QFileDialog
            filepath, _ = QFileDialog.getSaveFileName(
                self,
                "프로필 저장",
                "profile.json",
                "JSON Files (*.json);;All Files (*)"
            )
            
            if filepath:
                # Save profile using ProfileManager
                if self.profile_manager.save_profile(filepath, self.current_triggers):
                    QMessageBox.information(
                        self,
                        "성공",
                        f"프로필이 성공적으로 저장되었습니다.\n{filepath}"
                    )
                    self.update_status(f"프로필 저장됨: {filepath}")
                else:
                    QMessageBox.critical(
                        self,
                        "오류",
                        "프로필 저장에 실패했습니다."
                    )
                    
        except Exception as e:
            QMessageBox.critical(self, "오류", f"프로필 저장 오류: {str(e)}")
            
    def load_profile(self):
        """Handle load profile menu action"""
        try:
            # Get file path using QFileDialog
            filepath, _ = QFileDialog.getOpenFileName(
                self,
                "프로필 불러오기",
                "",
                "JSON Files (*.json);;All Files (*)"
            )
            
            if filepath:
                # Load profile using ProfileManager
                loaded_triggers = self.profile_manager.load_profile(filepath)
                
                if loaded_triggers is not None:
                    self.current_triggers = loaded_triggers
                    self.refresh_trigger_list()
                    
                    QMessageBox.information(
                        self,
                        "성공",
                        f"프로필이 성공적으로 로드되었습니다.\n트리거 개수: {len(loaded_triggers)}개"
                    )
                    self.update_status(f"프로필 로드됨: {len(loaded_triggers)}개 트리거")
                else:
                    QMessageBox.critical(
                        self,
                        "오류",
                        "프로필 로드에 실패했습니다.\nJSON 형식을 확인해주세요."
                    )
                    
        except Exception as e:
            QMessageBox.critical(self, "오류", f"프로필 로드 오류: {str(e)}")
            
    def create_sample_profile(self):
        """Create and load sample profile for testing"""
        try:
            # Create sample triggers
            sample_triggers = [
                {
                    "name": "확인 버튼",
                    "enabled": True,
                    "trigger_image_path": "triggers/ok_button.png",
                    "action_type": "click",
                    "click_coordinates": {"x": 500, "y": 300},
                    "recognition_settings": {
                        "method": "template",
                        "confidence_threshold": 0.85,
                        "search_roi": None,
                        "multi_scale": False,
                        "multi_scale_range": [0.8, 1.2, 10]
                    },
                    "post_action_delay_ms": 500
                },
                {
                    "name": "골드 아이템",
                    "enabled": True,
                    "trigger_image_path": "triggers/gold_item.png",
                    "action_type": "count",
                    "click_coordinates": {"x": 0, "y": 0},
                    "recognition_settings": {
                        "method": "multiscale_template",
                        "confidence_threshold": 0.8,
                        "search_roi": None,
                        "multi_scale": True,
                        "multi_scale_range": [0.7, 1.3, 15]
                    },
                    "post_action_delay_ms": 0
                },
                {
                    "name": "포션",
                    "enabled": True,
                    "trigger_image_path": "triggers/potion.png",
                    "action_type": "click",
                    "click_coordinates": {"x": 600, "y": 400},
                    "recognition_settings": {
                        "method": "orb",
                        "confidence_threshold": 0.75,
                        "search_roi": {"x": 100, "y": 100, "width": 800, "height": 600},
                        "multi_scale": False,
                        "multi_scale_range": [0.8, 1.2, 10]
                    },
                    "post_action_delay_ms": 1000
                }
            ]
            
            # Load sample triggers into current session
            self.current_triggers = sample_triggers
            self.refresh_trigger_list()
            
            QMessageBox.information(
                self,
                "성공",
                f"샘플 프로필이 생성되었습니다.\n트리거 개수: {len(sample_triggers)}개\n\n테스트를 위해 '시작' 버튼을 눌러보세요."
            )
            self.update_status(f"샘플 프로필 생성됨: {len(sample_triggers)}개 트리거")
            
        except Exception as e:
            QMessageBox.critical(self, "오류", f"샘플 프로필 생성 오류: {str(e)}")
            
    def open_email_settings(self):
        """Open SMTP email settings dialog"""
        try:
            dialog = SMTPSettingsDialog(self, self.smtp_settings)
            dialog.settings_saved.connect(self._on_email_settings_saved)
            
            if dialog.exec():
                self.update_status("이메일 설정이 저장되었습니다")
            else:
                self.update_status("이메일 설정이 취소되었습니다")
                
        except Exception as e:
            QMessageBox.critical(self, "오류", f"이메일 설정 다이얼로그 오류: {str(e)}")
            
    def _on_email_settings_saved(self, settings):
        """Handle email settings being saved"""
        try:
            self.smtp_settings = settings.copy()
            
            # Show confirmation
            if settings.get('enabled', False):
                QMessageBox.information(
                    self,
                    "설정 완료",
                    f"이메일 알림이 활성화되었습니다.\n"
                    f"수신자: {settings.get('recipient_email', 'Unknown')}\n"
                    f"SMTP 서버: {settings.get('host', 'Unknown')}"
                )
                self.update_status(f"이메일 알림 활성화됨: {settings.get('recipient_email', '')}")
            else:
                QMessageBox.information(
                    self,
                    "설정 완료",
                    "이메일 알림이 비활성화되었습니다."
                )
                self.update_status("이메일 알림이 비활성화됨")
                
        except Exception as e:
            QMessageBox.critical(self, "오류", f"이메일 설정 저장 오류: {str(e)}")
            
    def _send_error_email(self, error_message):
        """Send error notification email"""
        try:
            # Create system info for email
            import sys
            import platform
            system_info = {
                'Platform': platform.system(),
                'Python Version': sys.version,
                'Trigger Count': len(self.current_triggers),
                'Application Version': '1.0.0'
            }
            
            # Create formatted email content
            subject, body = create_error_alert_email(error_message, system_info)
            
            # Send email in background to avoid blocking UI
            from PySide6.QtCore import QThread, QTimer
            
            class EmailSendThread(QThread):
                email_sent = Signal(bool, str)
                
                def __init__(self, subject, body, recipient, smtp_config):
                    super().__init__()
                    self.subject = subject
                    self.body = body
                    self.recipient = recipient
                    self.smtp_config = smtp_config
                    
                def run(self):
                    success, message = send_email_alert(
                        self.subject, self.body, self.recipient, self.smtp_config
                    )
                    self.email_sent.emit(success, message)
                    
            # Start email sending thread
            self.email_thread = EmailSendThread(
                subject, body, 
                self.smtp_settings['recipient_email'],
                self.smtp_settings
            )
            
            def on_email_sent(success, message):
                if success:
                    self.update_status("오류 알림 이메일 전송 완료")
                else:
                    self.update_status(f"오류 알림 이메일 전송 실패: {message}")
                    
            self.email_thread.email_sent.connect(on_email_sent)
            self.email_thread.start()
            
            self.update_status("오류 알림 이메일 발송 중...")
            
        except Exception as e:
            print(f"이메일 전송 중 오류: {e}")
            self.update_status(f"이메일 전송 오류: {str(e)}")


def main():
    """Main application entry point"""
    # Create QApplication instance
    app = QApplication(sys.argv)
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    # Start event loop
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())