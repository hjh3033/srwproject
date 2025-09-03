"""
Email notification service for error reporting
Sends automated error notifications via SMTP
"""

import smtplib
import traceback
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from PySide6.QtCore import QObject, Signal


class NotificationService(QObject):
    """Service for sending email notifications about system errors"""
    
    notification_sent = Signal(bool, str)  # success, message
    
    def __init__(self):
        super().__init__()
        self.smtp_config = {
            'host': '',
            'port': 587,
            'username': '',
            'password': '',
            'recipient': ''
        }
        self.enabled = False
        
    def configure_smtp(self, host, port, username, password, recipient):
        """Configure SMTP settings for email notifications"""
        self.smtp_config = {
            'host': host,
            'port': port,
            'username': username,
            'password': password,
            'recipient': recipient
        }
        self.enabled = bool(host and username and recipient)
        
    def send_error_notification(self, error_message, full_traceback=None):
        """Send error notification email"""
        if not self.enabled:
            return
            
        try:
            # Create email content
            subject = "매크로 자동화 오류 알림"
            body = self._create_error_email_body(error_message, full_traceback)
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.smtp_config['username']
            msg['To'] = self.smtp_config['recipient']
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain', 'utf-8'))
            
            # Send email
            with smtplib.SMTP(self.smtp_config['host'], self.smtp_config['port']) as server:
                server.starttls()
                server.login(self.smtp_config['username'], self.smtp_config['password'])
                text = msg.as_string()
                server.sendmail(
                    self.smtp_config['username'], 
                    self.smtp_config['recipient'], 
                    text
                )
                
            self.notification_sent.emit(True, "오류 알림 이메일 전송 완료")
            
        except Exception as e:
            error_msg = f"이메일 전송 실패: {str(e)}"
            self.notification_sent.emit(False, error_msg)
            
    def _create_error_email_body(self, error_message, full_traceback=None):
        """Create formatted email body for error notification"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        body = f"""
게임 자동화 매크로에서 오류가 발생했습니다.

발생 시간: {timestamp}
오류 메시지: {error_message}

"""
        
        if full_traceback:
            body += f"""
상세 오류 정보:
{full_traceback}
"""
        
        body += """
프로그램이 안전하게 중지되었습니다.
문제가 지속되면 설정을 확인해 주세요.

- 매크로 자동화 시스템
        """
        
        return body
        
    def test_connection(self):
        """Test SMTP connection and send test email"""
        if not self.enabled:
            self.notification_sent.emit(False, "SMTP 설정이 완료되지 않았습니다.")
            return
            
        try:
            # Test connection
            with smtplib.SMTP(self.smtp_config['host'], self.smtp_config['port']) as server:
                server.starttls()
                server.login(self.smtp_config['username'], self.smtp_config['password'])
                
            # Send test email
            test_msg = MIMEMultipart()
            test_msg['From'] = self.smtp_config['username']
            test_msg['To'] = self.smtp_config['recipient']
            test_msg['Subject'] = "매크로 알림 테스트"
            
            body = f"""
테스트 이메일입니다.

이메일을 받으셨다면 알림 기능이 정상적으로 설정되었습니다.

테스트 시간: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

- 매크로 자동화 시스템
            """
            
            test_msg.attach(MIMEText(body, 'plain', 'utf-8'))
            
            with smtplib.SMTP(self.smtp_config['host'], self.smtp_config['port']) as server:
                server.starttls()
                server.login(self.smtp_config['username'], self.smtp_config['password'])
                server.sendmail(
                    self.smtp_config['username'],
                    self.smtp_config['recipient'],
                    test_msg.as_string()
                )
                
            self.notification_sent.emit(True, "테스트 이메일이 성공적으로 전송되었습니다.")
            
        except Exception as e:
            error_msg = f"연결 테스트 실패: {str(e)}"
            self.notification_sent.emit(False, error_msg)