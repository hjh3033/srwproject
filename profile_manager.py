"""
Profile management system for macro automation
Based on proposal specification 2.3 - Trigger and Profile Management System

This module handles loading, saving, and managing trigger profiles with JSON serialization
following the schema defined in specification 2.3.1.
"""

import json
import os
from datetime import datetime
from typing import List, Dict, Optional, Any


class ProfileManager:
    """
    Manages macro profiles with trigger definitions using JSON format.
    Implements the JSON schema from proposal specification 2.3.1.
    """
    
    def __init__(self):
        """Initialize profile manager"""
        self.current_profile_path = None
        self.current_triggers = []
        
    def save_profile(self, filepath: str, trigger_list: List[Dict[str, Any]]) -> bool:
        """
        Save trigger profile to JSON file following specification 2.3.1 schema.
        
        Args:
            filepath: Path where to save the profile JSON file
            trigger_list: List of trigger dictionaries to save
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Create profile data structure following specification 2.3.1
            profile_data = {
                "profile_metadata": {
                    "name": os.path.splitext(os.path.basename(filepath))[0],
                    "created_at": datetime.now().isoformat(),
                    "version": "1.0",
                    "description": "매크로 자동화 트리거 프로필"
                },
                "triggers": []
            }
            
            # Process each trigger according to JSON schema
            for i, trigger in enumerate(trigger_list):
                processed_trigger = {
                    "id": i + 1,
                    "name": trigger.get("name", f"Trigger_{i+1}"),
                    "enabled": trigger.get("enabled", True),
                    "trigger_image_path": trigger.get("trigger_image_path", ""),
                    "action_type": trigger.get("action_type", "click"),
                    "click_coordinates": {
                        "x": trigger.get("click_coordinates", {}).get("x", 0),
                        "y": trigger.get("click_coordinates", {}).get("y", 0)
                    },
                    "recognition_settings": {
                        "method": trigger.get("recognition_settings", {}).get("method", "template"),
                        "confidence_threshold": trigger.get("recognition_settings", {}).get("confidence_threshold", 0.85),
                        "search_roi": self._normalize_roi(trigger.get("recognition_settings", {}).get("search_roi", None)),
                        "multi_scale": trigger.get("recognition_settings", {}).get("multi_scale", False),
                        "multi_scale_range": trigger.get("recognition_settings", {}).get("multi_scale_range", [0.8, 1.2, 10])
                    },
                    "ocr_roi": self._normalize_roi(trigger.get("ocr_roi", None)),
                    "post_action_delay_ms": trigger.get("post_action_delay_ms", 500)
                }
                
                profile_data["triggers"].append(processed_trigger)
            
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            # Save to JSON file with proper formatting
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(profile_data, f, ensure_ascii=False, indent=2)
                
            self.current_profile_path = filepath
            self.current_triggers = trigger_list.copy()
            
            return True
            
        except Exception as e:
            print(f"프로필 저장 오류: {str(e)}")
            return False
    
    def load_profile(self, filepath: str) -> Optional[List[Dict[str, Any]]]:
        """
        Load trigger profile from JSON file.
        
        Args:
            filepath: Path to the profile JSON file to load
            
        Returns:
            List of trigger dictionaries if successful, None otherwise
        """
        try:
            # Check if file exists
            if not os.path.exists(filepath):
                print(f"프로필 파일이 존재하지 않습니다: {filepath}")
                return None
                
            # Load JSON data
            with open(filepath, 'r', encoding='utf-8') as f:
                profile_data = json.load(f)
            
            # Validate basic structure
            if "triggers" not in profile_data:
                print("유효하지 않은 프로필 형식: 'triggers' 키가 없습니다.")
                return None
            
            # Extract trigger list
            triggers = profile_data["triggers"]
            
            # Validate and convert each trigger
            loaded_triggers = []
            for trigger_data in triggers:
                # Ensure all required fields exist with defaults
                processed_trigger = {
                    "name": trigger_data.get("name", "Unknown Trigger"),
                    "enabled": trigger_data.get("enabled", True),
                    "trigger_image_path": trigger_data.get("trigger_image_path", ""),
                    "action_type": trigger_data.get("action_type", "click"),
                    "click_coordinates": {
                        "x": trigger_data.get("click_coordinates", {}).get("x", 0),
                        "y": trigger_data.get("click_coordinates", {}).get("y", 0)
                    },
                    "recognition_settings": {
                        "method": trigger_data.get("recognition_settings", {}).get("method", "template"),
                        "confidence_threshold": trigger_data.get("recognition_settings", {}).get("confidence_threshold", 0.85),
                        "search_roi": self._normalize_roi(trigger_data.get("recognition_settings", {}).get("search_roi", None)),
                        "multi_scale": trigger_data.get("recognition_settings", {}).get("multi_scale", False),
                        "multi_scale_range": trigger_data.get("recognition_settings", {}).get("multi_scale_range", [0.8, 1.2, 10])
                    },
                    "ocr_roi": self._normalize_roi(trigger_data.get("ocr_roi", None)),
                    "post_action_delay_ms": trigger_data.get("post_action_delay_ms", 500)
                }
                
                loaded_triggers.append(processed_trigger)
            
            self.current_profile_path = filepath
            self.current_triggers = loaded_triggers.copy()
            
            return loaded_triggers
            
        except json.JSONDecodeError as e:
            print(f"JSON 파싱 오류: {str(e)}")
            return None
        except Exception as e:
            print(f"프로필 로드 오류: {str(e)}")
            return None
    
    def get_current_profile_info(self) -> Dict[str, Any]:
        """
        Get information about currently loaded profile.
        
        Returns:
            Dictionary with profile information
        """
        return {
            "filepath": self.current_profile_path,
            "trigger_count": len(self.current_triggers),
            "loaded": self.current_profile_path is not None
        }
    
    def validate_trigger_data(self, trigger: Dict[str, Any]) -> List[str]:
        """
        Validate a single trigger dictionary against expected schema.
        
        Args:
            trigger: Trigger dictionary to validate
            
        Returns:
            List of validation errors (empty if valid)
        """
        errors = []
        
        # Check required fields
        required_fields = ["name", "action_type"]
        for field in required_fields:
            if field not in trigger:
                errors.append(f"필수 필드 누락: {field}")
        
        # Validate action_type
        valid_action_types = ["click", "count", "ocr_count"]
        if trigger.get("action_type") not in valid_action_types:
            errors.append(f"유효하지 않은 action_type: {trigger.get('action_type')}")
        
        # Validate coordinates if present
        click_coords = trigger.get("click_coordinates", {})
        if isinstance(click_coords, dict):
            for coord in ["x", "y"]:
                if coord in click_coords and not isinstance(click_coords[coord], (int, float)):
                    errors.append(f"좌표 {coord}는 숫자여야 합니다")
        
        # Validate confidence threshold
        recognition_settings = trigger.get("recognition_settings", {})
        if isinstance(recognition_settings, dict):
            confidence = recognition_settings.get("confidence_threshold")
            if confidence is not None:
                if not isinstance(confidence, (int, float)) or not (0.0 <= confidence <= 1.0):
                    errors.append("confidence_threshold는 0.0-1.0 사이의 숫자여야 합니다")
        
        return errors
    
    def _normalize_roi(self, roi_data: Optional[Any]) -> Optional[Dict[str, int]]:
        """
        Normalize ROI data to standard format {"x": int, "y": int, "width": int, "height": int}.
        
        Args:
            roi_data: ROI data in various formats (list, dict, None)
            
        Returns:
            Normalized ROI dictionary or None
        """
        if roi_data is None:
            return None
            
        try:
            # Handle list format [x, y, width, height]
            if isinstance(roi_data, list) and len(roi_data) >= 4:
                return {
                    "x": int(roi_data[0]),
                    "y": int(roi_data[1]), 
                    "width": int(roi_data[2]),
                    "height": int(roi_data[3])
                }
            
            # Handle dict format
            if isinstance(roi_data, dict):
                # Check for complete ROI data
                if all(key in roi_data for key in ["x", "y", "width", "height"]):
                    return {
                        "x": int(roi_data["x"]),
                        "y": int(roi_data["y"]),
                        "width": int(roi_data["width"]),
                        "height": int(roi_data["height"])
                    }
                # Handle legacy format [x, y, w, h] stored as dict keys
                elif all(str(i) in roi_data for i in range(4)):
                    return {
                        "x": int(roi_data["0"]),
                        "y": int(roi_data["1"]),
                        "width": int(roi_data["2"]),
                        "height": int(roi_data["3"])
                    }
            
            # Invalid format
            print(f"Warning: Invalid ROI format: {roi_data}")
            return None
            
        except (ValueError, KeyError, TypeError) as e:
            print(f"Warning: ROI normalization error: {e}")
            return None
    
    def create_sample_profile(self, filepath: str) -> bool:
        """
        Create a sample profile for testing purposes.
        
        Args:
            filepath: Path where to save the sample profile
            
        Returns:
            bool: True if successful, False otherwise
        """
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
                "name": "골드 아이템 카운터",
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
                "ocr_roi": None,
                "post_action_delay_ms": 0
            },
            {
                "name": "점수 OCR 카운터",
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
            },
            {
                "name": "포션 클릭",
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
                "ocr_roi": None,
                "post_action_delay_ms": 1000
            }
        ]
        
        return self.save_profile(filepath, sample_triggers)
    
    def get_profile_summary(self, filepath: str) -> Optional[Dict[str, Any]]:
        """
        Get summary information about a profile without fully loading it.
        
        Args:
            filepath: Path to the profile file
            
        Returns:
            Dictionary with profile summary or None if failed
        """
        try:
            if not os.path.exists(filepath):
                return None
                
            with open(filepath, 'r', encoding='utf-8') as f:
                profile_data = json.load(f)
            
            metadata = profile_data.get("profile_metadata", {})
            triggers = profile_data.get("triggers", [])
            
            summary = {
                "name": metadata.get("name", "Unknown Profile"),
                "created_at": metadata.get("created_at", "Unknown"),
                "version": metadata.get("version", "Unknown"),
                "description": metadata.get("description", ""),
                "trigger_count": len(triggers),
                "trigger_names": [t.get("name", "Unknown") for t in triggers],
                "file_size": os.path.getsize(filepath)
            }
            
            return summary
            
        except Exception as e:
            print(f"프로필 요약 정보 로드 오류: {str(e)}")
            return None


# Convenience functions for easy integration
def create_profile_manager():
    """Create and return a new ProfileManager instance"""
    return ProfileManager()


def validate_profile_file(filepath: str) -> bool:
    """
    Validate if a file is a valid profile JSON file.
    
    Args:
        filepath: Path to the file to validate
        
    Returns:
        bool: True if valid profile file, False otherwise
    """
    try:
        manager = ProfileManager()
        triggers = manager.load_profile(filepath)
        return triggers is not None
    except Exception:
        return False


if __name__ == "__main__":
    # Test the ProfileManager functionality
    print("ProfileManager 테스트 시작...")
    
    # Create manager instance
    manager = create_profile_manager()
    
    # Create sample profile
    test_filepath = "test_profile.json"
    
    if manager.create_sample_profile(test_filepath):
        print(f"샘플 프로필 생성 성공: {test_filepath}")
        
        # Load the profile back
        loaded_triggers = manager.load_profile(test_filepath)
        if loaded_triggers:
            print(f"프로필 로드 성공: {len(loaded_triggers)}개 트리거")
            
            # Display profile info
            info = manager.get_current_profile_info()
            print(f"현재 프로필 정보: {info}")
            
            # Get profile summary
            summary = manager.get_profile_summary(test_filepath)
            if summary:
                print(f"프로필 요약: {summary}")
        else:
            print("프로필 로드 실패")
    else:
        print("샘플 프로필 생성 실패")
    
    # Clean up test file
    try:
        os.remove(test_filepath)
        print("테스트 파일 정리 완료")
    except Exception:
        pass
    
    print("ProfileManager 테스트 완료.")