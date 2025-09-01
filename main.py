"""
Main application entry point for the macro automation tool
Integrates GUI, engine, and data layers following 3-tier architecture
"""

import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QTimer

# Add project root to Python path for imports
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from gui.main_window import MainWindow
from gui.trigger_dialog import TriggerDialog
from engine.state_machine import MacroStateMachine
from engine.automation_engine import AutomationEngine
from engine.notification_service import NotificationService
from data.profile_manager import ProfileManager


class MacroApplication:
    """Main application class orchestrating all components"""
    
    def __init__(self):
        """Initialize all application components"""
        self.app = QApplication(sys.argv)
        
        # Initialize core components
        self.state_machine = MacroStateMachine()
        self.profile_manager = ProfileManager()
        self.notification_service = NotificationService()
        self.automation_engine = AutomationEngine(self.state_machine)
        
        # Initialize GUI
        self.main_window = MainWindow()
        
        # Current state
        self.current_triggers = []
        self.item_counts = {}
        
        self._setup_connections()
        self._setup_coordinate_tracking()
        
    def _setup_connections(self):
        """Connect signals between components"""
        # GUI to State Machine connections
        self.main_window.start_macro_signal.connect(self._start_macro)
        self.main_window.stop_macro_signal.connect(self._stop_macro)
        self.main_window.pause_macro_signal.connect(self._pause_macro)
        
        # Button connections
        self.main_window.start_btn.clicked.connect(self._start_macro)
        self.main_window.stop_btn.clicked.connect(self._stop_macro)
        self.main_window.pause_btn.clicked.connect(self._pause_macro)
        self.main_window.add_trigger_btn.clicked.connect(self._add_trigger)
        self.main_window.delete_trigger_btn.clicked.connect(self._delete_trigger)
        
        # State machine to GUI connections
        self.state_machine.state_changed.connect(self._on_state_changed)
        
        # Engine to GUI connections
        self.automation_engine.status_update.connect(self.main_window.update_status)
        self.automation_engine.error_occurred.connect(self._handle_error)
        self.automation_engine.item_counted.connect(self._update_item_count)
        
        # Notification service connections
        self.notification_service.notification_sent.connect(self._on_notification_sent)
        
    def _setup_coordinate_tracking(self):
        """Setup real-time mouse coordinate tracking"""
        self.coord_timer = QTimer()
        self.coord_timer.timeout.connect(self._update_coordinates)
        self.coord_timer.start(50)  # Update every 50ms
        
    def _update_coordinates(self):
        """Update mouse coordinates in status bar"""
        try:
            import pyautogui
            x, y = pyautogui.position()
            self.main_window.update_coordinates(x, y)
        except Exception:
            pass  # Ignore coordinate tracking errors
            
    def _start_macro(self):
        """Start the macro automation"""
        try:
            if self.state_machine.can_start_macro():
                if not self.current_triggers:
                    QMessageBox.warning(
                        self.main_window, 
                        "경고", 
                        "실행할 트리거가 없습니다. 먼저 트리거를 추가해주세요."
                    )
                    return
                    
                self.state_machine.start_macro()
                self.automation_engine.set_triggers(self.current_triggers)
                self.automation_engine.start()
                
        except Exception as e:
            QMessageBox.critical(self.main_window, "오류", f"매크로 시작 실패: {str(e)}")
            
    def _stop_macro(self):
        """Stop the macro automation"""
        try:
            if self.state_machine.is_active():
                self.automation_engine.stop()
                self.automation_engine.wait()  # Wait for thread to finish
                self.state_machine.stop_macro()
                
        except Exception as e:
            QMessageBox.critical(self.main_window, "오류", f"매크로 중지 실패: {str(e)}")
            
    def _pause_macro(self):
        """Pause or resume the macro automation"""
        try:
            if self.state_machine.is_running():
                self.state_machine.pause_macro()
            elif self.state_machine.is_paused():
                self.state_machine.resume_macro()
                
        except Exception as e:
            QMessageBox.critical(self.main_window, "오류", f"매크로 일시정지 실패: {str(e)}")
            
    def _add_trigger(self):
        """Add new trigger through configuration dialog"""
        try:
            if not self.state_machine.can_configure():
                QMessageBox.warning(
                    self.main_window,
                    "경고",
                    "매크로 실행 중에는 트리거를 추가할 수 없습니다."
                )
                return
                
            self.state_machine.start_configuring()
            
            # TODO: Implement screen overlay for trigger image selection
            # For now, just open the trigger dialog
            dialog = TriggerDialog(parent=self.main_window)
            dialog.trigger_saved.connect(self._on_trigger_saved)
            
            if dialog.exec():
                self.state_machine.finish_configuring()
            else:
                self.state_machine.cancel_configuring()
                
        except Exception as e:
            self.state_machine.cancel_configuring()
            QMessageBox.critical(self.main_window, "오류", f"트리거 추가 실패: {str(e)}")
            
    def _delete_trigger(self):
        """Delete selected trigger"""
        try:
            current_item = self.main_window.trigger_list.currentItem()
            if not current_item:
                QMessageBox.information(
                    self.main_window,
                    "정보",
                    "삭제할 트리거를 선택해주세요."
                )
                return
                
            # Find and remove trigger
            trigger_name = current_item.text()
            self.current_triggers = [
                t for t in self.current_triggers 
                if t.get('name') != trigger_name
            ]
            
            # Remove from GUI
            row = self.main_window.trigger_list.currentRow()
            self.main_window.trigger_list.takeItem(row)
            
            # Remove from item counts if it's a count trigger
            if trigger_name in self.item_counts:
                del self.item_counts[trigger_name]
                self._refresh_item_log()
                
        except Exception as e:
            QMessageBox.critical(self.main_window, "오류", f"트리거 삭제 실패: {str(e)}")
            
    def _on_trigger_saved(self, trigger_data):
        """Handle new trigger being saved"""
        try:
            self.current_triggers.append(trigger_data)
            
            # Add to GUI list
            trigger_name = trigger_data.get('name', 'Unknown')
            self.main_window.trigger_list.addItem(trigger_name)
            
            # Initialize count if it's a count trigger
            if trigger_data.get('action_type') == 'count':
                self.item_counts[trigger_name] = 0
                self._refresh_item_log()
                
        except Exception as e:
            QMessageBox.critical(self.main_window, "오류", f"트리거 저장 실패: {str(e)}")
            
    def _on_state_changed(self, new_state):
        """Handle state machine state changes"""
        state_texts = {
            'idle': '대기 중',
            'configuring': '설정 중',
            'running': '실행 중',
            'paused': '일시정지',
            'error': '오류 상태'
        }
        
        status_text = state_texts.get(new_state, new_state)
        self.main_window.update_status(status_text)
        
        # Update button states
        self.main_window.start_btn.setEnabled(new_state == 'idle')
        self.main_window.stop_btn.setEnabled(new_state in ['running', 'paused'])
        self.main_window.pause_btn.setEnabled(new_state in ['running', 'paused'])
        self.main_window.add_trigger_btn.setEnabled(new_state == 'idle')
        
        # Update pause button text
        if new_state == 'paused':
            self.main_window.pause_btn.setText('재시작')
        else:
            self.main_window.pause_btn.setText('일시정지')
            
    def _handle_error(self, error_message):
        """Handle automation engine errors"""
        try:
            # Transition to error state
            self.state_machine.error_occurred()
            
            # Show error to user
            QMessageBox.critical(self.main_window, "자동화 오류", error_message)
            
            # Send notification email if configured
            self.notification_service.send_error_notification(error_message)
            
            # Recovery: transition back to idle state
            self.state_machine.recover_from_error()
            
        except Exception as e:
            QMessageBox.critical(self.main_window, "치명적 오류", f"오류 처리 실패: {str(e)}")
            
    def _update_item_count(self, trigger_name, count):
        """Update item count for counting triggers"""
        if trigger_name in self.item_counts:
            self.item_counts[trigger_name] += count
        else:
            self.item_counts[trigger_name] = count
            
        self._refresh_item_log()
        
    def _refresh_item_log(self):
        """Refresh the item log display"""
        table = self.main_window.item_log_table
        table.setRowCount(len(self.item_counts))
        
        for row, (trigger_name, count) in enumerate(self.item_counts.items()):
            table.setItem(row, 0, table.QTableWidgetItem(trigger_name))
            table.setItem(row, 1, table.QTableWidgetItem(str(count)))
            
    def _on_notification_sent(self, success, message):
        """Handle notification service feedback"""
        if not success:
            print(f"알림 전송 실패: {message}")
            
    def run(self):
        """Start the application"""
        self.main_window.show()
        
        # Create sample profile on first run
        if not self.profile_manager.list_profiles():
            self.profile_manager.create_sample_profile()
            
        return self.app.exec()


def main():
    """Application entry point"""
    try:
        app = MacroApplication()
        return app.run()
    except Exception as e:
        print(f"애플리케이션 시작 실패: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
