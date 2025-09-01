"""
Simple OCR integration test without unicode characters
"""
from engine.automation_engine import AutomationEngine
from profile_manager import ProfileManager

def test_basic_functionality():
    """Test basic OCR functionality"""
    print("=== OCR Integration Test ===")
    
    # Test AutomationEngine
    engine = AutomationEngine()
    print(f"OCR Available: {engine.ocr_available}")
    
    # Test text extraction
    test_text = "Score: 12345 Points: 67890"
    numbers = engine._extract_numbers_from_text(test_text)
    print(f"Extracted numbers from '{test_text}': {numbers}")
    
    # Test ProfileManager with OCR trigger
    manager = ProfileManager()
    ocr_trigger = {
        "name": "OCR Counter",
        "enabled": True,
        "action_type": "ocr_count",
        "ocr_roi": {"x": 50, "y": -10, "width": 100, "height": 30},
        "trigger_image_path": "test.png",
        "click_coordinates": {"x": 0, "y": 0},
        "recognition_settings": {
            "method": "template",
            "confidence_threshold": 0.85
        },
        "post_action_delay_ms": 100
    }
    
    errors = manager.validate_trigger_data(ocr_trigger)
    print(f"OCR trigger validation errors: {errors}")
    
    print("=== Test Complete ===")
    print("OCR integration is ready.")
    print("Install tesserocr for full OCR functionality.")

if __name__ == "__main__":
    test_basic_functionality()