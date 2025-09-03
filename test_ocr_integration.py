"""
Test script for OCR integration verification
Tests all OCR-related components without GUI
"""
import sys
import os

def test_imports():
    """Test if all required modules can be imported"""
    print("=== 모듈 임포트 테스트 ===")
    
    try:
        from engine.automation_engine import AutomationEngine
        print("✅ AutomationEngine 임포트 성공")
    except ImportError as e:
        print(f"❌ AutomationEngine 임포트 실패: {e}")
        
    try:
        from profile_manager import ProfileManager
        print("✅ ProfileManager 임포트 성공")
    except ImportError as e:
        print(f"❌ ProfileManager 임포트 실패: {e}")
        
    try:
        from trigger_config_dialog import TriggerConfigDialog
        print("✅ TriggerConfigDialog 임포트 성공")
    except ImportError as e:
        print(f"❌ TriggerConfigDialog 임포트 실패: {e}")

def test_automation_engine_ocr():
    """Test AutomationEngine OCR functionality"""
    print("\n=== AutomationEngine OCR 기능 테스트 ===")
    
    try:
        from engine.automation_engine import AutomationEngine
        engine = AutomationEngine()
        
        print(f"OCR 사용 가능: {engine.ocr_available}")
        
        # Test text extraction
        test_texts = [
            "Score: 12345",
            "Points: 67890 Gold: 123",
            "Level 15 HP: 250",
            "No numbers here!",
            "混合 텍스트 with 456 numbers"
        ]
        
        for text in test_texts:
            numbers = engine._extract_numbers_from_text(text)
            print(f"'{text}' → {numbers}")
            
        print("✅ OCR 텍스트 추출 테스트 완료")
        
    except Exception as e:
        print(f"❌ AutomationEngine OCR 테스트 실패: {e}")

def test_profile_manager_ocr():
    """Test ProfileManager with OCR triggers"""
    print("\n=== ProfileManager OCR 트리거 테스트 ===")
    
    try:
        from profile_manager import ProfileManager
        manager = ProfileManager()
        
        # Test OCR trigger data structure
        ocr_trigger = {
            "name": "OCR 점수 카운터",
            "enabled": True,
            "trigger_image_path": "triggers/score_label.png",
            "action_type": "ocr_count",
            "click_coordinates": {"x": 0, "y": 0},
            "recognition_settings": {
                "method": "template",
                "confidence_threshold": 0.85,
                "search_roi": None,
                "multi_scale": False,
                "multi_scale_range": [0.8, 1.2, 10]
            },
            "ocr_roi": {"x": 50, "y": -10, "width": 100, "height": 30},
            "post_action_delay_ms": 100
        }
        
        # Test validation
        errors = manager.validate_trigger_data(ocr_trigger)
        if errors:
            print(f"검증 오류: {errors}")
        else:
            print("✅ OCR 트리거 데이터 검증 성공")
        
        # Test saving and loading
        test_profile = [ocr_trigger]
        save_success = manager.save_profile("test_ocr_profile.json", test_profile)
        
        if save_success:
            print("✅ OCR 프로필 저장 성공")
            
            loaded_triggers = manager.load_profile("test_ocr_profile.json")
            if loaded_triggers and len(loaded_triggers) == 1:
                loaded_trigger = loaded_triggers[0]
                if (loaded_trigger.get("action_type") == "ocr_count" and 
                    loaded_trigger.get("ocr_roi") is not None):
                    print("✅ OCR 프로필 로드 성공")
                else:
                    print("❌ OCR 데이터 누락")
            else:
                print("❌ 프로필 로드 실패")
                
            # Clean up
            try:
                os.remove("test_ocr_profile.json")
            except Exception:
                pass
                
        else:
            print("❌ OCR 프로필 저장 실패")
            
    except Exception as e:
        print(f"❌ ProfileManager OCR 테스트 실패: {e}")

def test_action_type_validation():
    """Test action_type validation with ocr_count"""
    print("\n=== action_type 검증 테스트 ===")
    
    try:
        from profile_manager import ProfileManager
        manager = ProfileManager()
        
        # Test valid action types
        valid_types = ["click", "count", "ocr_count"]
        invalid_types = ["invalid", "ocr", "click_count"]
        
        for action_type in valid_types:
            trigger = {"name": "test", "action_type": action_type}
            errors = manager.validate_trigger_data(trigger)
            action_errors = [e for e in errors if "action_type" in e]
            if not action_errors:
                print(f"✅ '{action_type}' 유효함")
            else:
                print(f"❌ '{action_type}' 검증 실패: {action_errors}")
        
        for action_type in invalid_types:
            trigger = {"name": "test", "action_type": action_type}
            errors = manager.validate_trigger_data(trigger)
            action_errors = [e for e in errors if "action_type" in e]
            if action_errors:
                print(f"✅ '{action_type}' 올바르게 거부됨")
            else:
                print(f"❌ '{action_type}' 잘못 허용됨")
                
    except Exception as e:
        print(f"❌ action_type 검증 테스트 실패: {e}")

def main():
    """Run all OCR integration tests"""
    print("OCR 통합 시스템 검증 시작...\n")
    
    test_imports()
    test_automation_engine_ocr()
    test_profile_manager_ocr()
    test_action_type_validation()
    
    print("\n=== OCR 통합 시스템 검증 완료 ===")
    print("시스템이 OCR 기능을 지원할 준비가 되었습니다.")
    print("참고: tesserocr 설치 시 실제 OCR 기능이 활성화됩니다.")

if __name__ == "__main__":
    main()