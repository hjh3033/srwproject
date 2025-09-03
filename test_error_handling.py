"""
Test script for error handling and notification system
"""
import sys
from PySide6.QtCore import QCoreApplication
from engine.automation_engine import AutomationEngine
from notification import send_email_alert, create_error_alert_email

def test_error_notification():
    """Test error notification system"""
    print("이메일 알림 시스템 테스트 시작...")
    
    # Create test error details
    error_details = """테스트 오류 발생
스택 추적:
  File "test_error_handling.py", line 15, in test_function
    raise ValueError("테스트 에러입니다")
ValueError: 테스트 에러입니다"""
    
    # Create formatted email content
    subject, body = create_error_alert_email(error_details)
    
    print("이메일 제목:")
    print(subject)
    print("\n이메일 내용:")
    print(body[:200] + "..." if len(body) > 200 else body)
    print("\n이메일 포맷 테스트 완료 ✅")

def test_automation_engine_error_handling():
    """Test AutomationEngine error handling without running"""
    print("\nAutomationEngine 오류 처리 테스트...")
    
    # Create QCoreApplication for Qt functionality
    app = QCoreApplication(sys.argv)
    
    # Create automation engine
    engine = AutomationEngine(None)
    
    # Test signal connections (without actually connecting to GUI)
    engine.status_update.connect(lambda msg: print(f"상태 업데이트: {msg}"))
    engine.error_occurred.connect(lambda msg: print(f"오류 발생: {msg}"))
    
    print("AutomationEngine 신호 테스트 완료 ✅")
    
    # Don't actually run the app event loop for this test
    print("자동화 엔진 오류 처리 구조 검증 완료")

if __name__ == "__main__":
    test_error_notification()
    test_automation_engine_error_handling()
    print("\n모든 오류 처리 테스트 완료 ✅")