"""
Email notification system for macro automation error alerts
Based on proposal specification 3.2 - Error Handling and Notification Protocols

This module provides email notification capabilities using Python's built-in
smtplib and email modules for sending error alerts and system notifications.
"""

import smtplib
import socket
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formatdate
from typing import Dict, Optional, Tuple


class EmailNotificationError(Exception):
    """Custom exception for email notification errors"""
    pass


def send_email_alert(subject: str, body: str, recipient_email: str, smtp_config: Dict[str, str]) -> Tuple[bool, str]:
    """
    Send email alert using SMTP configuration.
    
    Args:
        subject: Email subject line
        body: Email body content
        recipient_email: Recipient's email address
        smtp_config: SMTP configuration dictionary with keys:
                    - host: SMTP server hostname
                    - port: SMTP server port
                    - username: SMTP username
                    - password: SMTP password
                    - use_tls: Whether to use TLS encryption (optional, default True)
                    
    Returns:
        Tuple[bool, str]: (success, message) - success status and result message
    """
    try:
        # Validate inputs
        if not all([subject, body, recipient_email]):
            return False, "제목, 내용, 수신자 이메일이 모두 필요합니다."
            
        required_keys = ['host', 'port', 'username', 'password']
        if not all(key in smtp_config for key in required_keys):
            return False, f"SMTP 설정에 필수 항목이 누락되었습니다: {required_keys}"
            
        # Convert port to integer
        try:
            port = int(smtp_config['port'])
        except (ValueError, TypeError):
            return False, f"유효하지 않은 포트 번호: {smtp_config.get('port')}"
            
        # Create message
        msg = MIMEMultipart()
        msg['From'] = smtp_config['username']
        msg['To'] = recipient_email
        msg['Subject'] = subject
        msg['Date'] = formatdate(localtime=True)
        
        # Add body to email
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        
        # Determine if TLS should be used (default: True)
        use_tls = smtp_config.get('use_tls', True)
        
        # Connect to SMTP server and send email
        server = None
        try:
            # Create SMTP connection
            server = smtplib.SMTP(smtp_config['host'], port, timeout=30)
            
            # Enable debug output for troubleshooting (optional)
            # server.set_debuglevel(1)
            
            # Start TLS encryption if enabled
            if use_tls:
                server.starttls()
                
            # Login to SMTP server
            server.login(smtp_config['username'], smtp_config['password'])
            
            # Send email
            text = msg.as_string()
            server.sendmail(smtp_config['username'], recipient_email, text)
            
            return True, f"이메일이 성공적으로 전송되었습니다: {recipient_email}"
            
        except smtplib.SMTPAuthenticationError as e:
            return False, f"SMTP 인증 실패: {str(e)}"
        except smtplib.SMTPRecipientsRefused as e:
            return False, f"수신자 주소 거부: {str(e)}"
        except smtplib.SMTPServerDisconnected as e:
            return False, f"SMTP 서버 연결 끊김: {str(e)}"
        except smtplib.SMTPException as e:
            return False, f"SMTP 오류: {str(e)}"
        except socket.gaierror as e:
            return False, f"DNS 오류 - SMTP 서버를 찾을 수 없습니다: {str(e)}"
        except socket.timeout as e:
            return False, f"연결 시간 초과: {str(e)}"
        except Exception as e:
            return False, f"예상치 못한 오류: {str(e)}"
        finally:
            # Ensure server connection is closed
            if server:
                try:
                    server.quit()
                except Exception:
                    # If quit fails, try close
                    try:
                        server.close()
                    except Exception:
                        pass  # Ignore cleanup errors
                        
    except Exception as e:
        return False, f"이메일 전송 준비 중 오류: {str(e)}"


def create_error_alert_email(error_details: str, system_info: Optional[Dict] = None) -> Tuple[str, str]:
    """
    Create formatted error alert email subject and body.
    
    Args:
        error_details: Detailed error information
        system_info: Optional system information dictionary
        
    Returns:
        Tuple[str, str]: (subject, body) - formatted email subject and body
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Create subject
    subject = f"[매크로 자동화] 시스템 오류 알림 - {timestamp}"
    
    # Create body
    body_parts = [
        "매크로 자동화 시스템에서 오류가 발생했습니다.",
        "",
        f"발생 시간: {timestamp}",
        "",
        "=" * 50,
        "오류 세부 정보:",
        "=" * 50,
        error_details,
        ""
    ]
    
    # Add system information if provided
    if system_info:
        body_parts.extend([
            "=" * 50,
            "시스템 정보:",
            "=" * 50
        ])
        for key, value in system_info.items():
            body_parts.append(f"{key}: {value}")
        body_parts.append("")
    
    body_parts.extend([
        "=" * 50,
        "권장 조치:",
        "=" * 50,
        "1. 프로그램을 재시작해 주세요.",
        "2. 문제가 지속되면 트리거 설정을 확인해 주세요.",
        "3. 필요시 기술 지원팀에 연락해 주세요.",
        "",
        "이 메시지는 자동으로 생성되었습니다.",
        f"발송 시각: {timestamp}"
    ])
    
    body = "\n".join(body_parts)
    
    return subject, body


def test_smtp_connection(smtp_config: Dict[str, str]) -> Tuple[bool, str]:
    """
    Test SMTP connection without sending an email.
    
    Args:
        smtp_config: SMTP configuration dictionary
        
    Returns:
        Tuple[bool, str]: (success, message) - connection test result
    """
    try:
        # Validate required configuration
        required_keys = ['host', 'port', 'username', 'password']
        if not all(key in smtp_config for key in required_keys):
            return False, f"SMTP 설정에 필수 항목이 누락되었습니다: {required_keys}"
            
        # Convert port to integer
        try:
            port = int(smtp_config['port'])
        except (ValueError, TypeError):
            return False, f"유효하지 않은 포트 번호: {smtp_config.get('port')}"
            
        # Test connection
        server = None
        try:
            use_tls = smtp_config.get('use_tls', True)
            
            # Connect to SMTP server
            server = smtplib.SMTP(smtp_config['host'], port, timeout=10)
            
            # Start TLS if enabled
            if use_tls:
                server.starttls()
                
            # Test authentication
            server.login(smtp_config['username'], smtp_config['password'])
            
            return True, "SMTP 연결 및 인증이 성공했습니다."
            
        except smtplib.SMTPAuthenticationError:
            return False, "SMTP 인증에 실패했습니다. 사용자명과 비밀번호를 확인해주세요."
        except smtplib.SMTPServerDisconnected:
            return False, "SMTP 서버가 연결을 거부했습니다."
        except socket.gaierror:
            return False, "SMTP 서버 주소를 찾을 수 없습니다. 호스트명을 확인해주세요."
        except socket.timeout:
            return False, "SMTP 서버 연결 시간이 초과되었습니다."
        except Exception as e:
            return False, f"연결 테스트 중 오류 발생: {str(e)}"
        finally:
            if server:
                try:
                    server.quit()
                except Exception:
                    try:
                        server.close()
                    except Exception:
                        pass
                        
    except Exception as e:
        return False, f"연결 테스트 준비 중 오류: {str(e)}"


def send_test_email(recipient_email: str, smtp_config: Dict[str, str]) -> Tuple[bool, str]:
    """
    Send a test email to verify email configuration.
    
    Args:
        recipient_email: Test email recipient
        smtp_config: SMTP configuration dictionary
        
    Returns:
        Tuple[bool, str]: (success, message) - test email result
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    subject = f"[매크로 자동화] 테스트 이메일 - {timestamp}"
    
    body = f"""이것은 매크로 자동화 시스템의 테스트 이메일입니다.

테스트 정보:
- 발송 시간: {timestamp}
- 수신자: {recipient_email}
- SMTP 서버: {smtp_config.get('host', 'Unknown')}:{smtp_config.get('port', 'Unknown')}

이 이메일을 받으셨다면 이메일 알림 시스템이 정상적으로 작동하고 있습니다.

매크로 자동화 시스템
"""
    
    return send_email_alert(subject, body, recipient_email, smtp_config)


# Common SMTP server presets
SMTP_PRESETS = {
    'gmail': {
        'host': 'smtp.gmail.com',
        'port': '587',
        'use_tls': True,
        'description': 'Gmail SMTP (앱 비밀번호 필요)'
    },
    'outlook': {
        'host': 'smtp-mail.outlook.com',
        'port': '587',
        'use_tls': True,
        'description': 'Outlook/Hotmail SMTP'
    },
    'yahoo': {
        'host': 'smtp.mail.yahoo.com',
        'port': '587',
        'use_tls': True,
        'description': 'Yahoo Mail SMTP'
    },
    'naver': {
        'host': 'smtp.naver.com',
        'port': '587',
        'use_tls': True,
        'description': 'Naver Mail SMTP'
    }
}


def get_smtp_preset(provider: str) -> Optional[Dict[str, str]]:
    """
    Get SMTP configuration preset for common email providers.
    
    Args:
        provider: Email provider name ('gmail', 'outlook', 'yahoo', 'naver')
        
    Returns:
        Dict with SMTP configuration or None if provider not found
    """
    return SMTP_PRESETS.get(provider.lower())


def list_smtp_presets() -> Dict[str, Dict[str, str]]:
    """
    Get all available SMTP presets.
    
    Returns:
        Dictionary of SMTP presets
    """
    return SMTP_PRESETS.copy()


if __name__ == "__main__":
    # Test the notification system
    print("이메일 알림 시스템 테스트")
    print("=" * 40)
    
    # Show available presets
    print("사용 가능한 SMTP 설정:")
    for provider, config in list_smtp_presets().items():
        print(f"  {provider}: {config['description']}")
    print()
    
    # Test SMTP preset retrieval
    gmail_preset = get_smtp_preset('gmail')
    if gmail_preset:
        print("Gmail SMTP 설정:")
        for key, value in gmail_preset.items():
            print(f"  {key}: {value}")
    
    print("\n알림 시스템 모듈 로드 완료.")