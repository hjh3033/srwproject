"""
Profile management system for macro automation
Handles loading, saving, and managing trigger profiles with associated images
"""

import json
import os
import shutil
import uuid
from pathlib import Path
from typing import List, Dict, Optional
import cv2
import numpy as np


class ProfileManager:
    """Manages macro profiles with trigger definitions and associated images"""
    
    def __init__(self, profiles_dir: str = "profiles"):
        """
        Initialize profile manager
        
        Args:
            profiles_dir: Directory to store all profile data
        """
        self.profiles_dir = Path(profiles_dir)
        self.profiles_dir.mkdir(exist_ok=True)
        
    def save_profile(self, profile_name: str, triggers: List[Dict]) -> bool:
        """
        Save a profile with triggers and associated images
        
        Args:
            profile_name: Name of the profile to save
            triggers: List of trigger dictionaries
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Create profile directory
            profile_dir = self.profiles_dir / profile_name
            profile_dir.mkdir(exist_ok=True)
            
            # Create images subdirectory
            images_dir = profile_dir / "images"
            images_dir.mkdir(exist_ok=True)
            
            # Process triggers and save images
            processed_triggers = []
            for i, trigger in enumerate(triggers):
                processed_trigger = trigger.copy()
                
                # Save trigger image if present
                trigger_image = trigger.get('trigger_image')
                if trigger_image is not None:
                    image_filename = f"trigger_{i:03d}.png"
                    image_path = images_dir / image_filename
                    
                    # Save image (assuming numpy array)
                    if isinstance(trigger_image, np.ndarray):
                        cv2.imwrite(str(image_path), trigger_image)
                        processed_trigger['trigger_image_path'] = f"images/{image_filename}"
                    
                # Remove the actual image data from JSON
                processed_trigger.pop('trigger_image', None)
                processed_triggers.append(processed_trigger)
            
            # Save profile JSON
            profile_data = {
                "profile_name": profile_name,
                "created_at": self._get_timestamp(),
                "triggers": processed_triggers
            }
            
            profile_file = profile_dir / "profile.json"
            with open(profile_file, 'w', encoding='utf-8') as f:
                json.dump(profile_data, f, ensure_ascii=False, indent=2)
                
            return True
            
        except Exception as e:
            print(f"프로필 저장 오류: {e}")
            return False
            
    def load_profile(self, profile_name: str) -> Optional[Dict]:
        """
        Load a profile with all trigger data and images
        
        Args:
            profile_name: Name of the profile to load
            
        Returns:
            Dict: Profile data with loaded images, or None if failed
        """
        try:
            profile_dir = self.profiles_dir / profile_name
            profile_file = profile_dir / "profile.json"
            
            if not profile_file.exists():
                return None
                
            # Load profile JSON
            with open(profile_file, 'r', encoding='utf-8') as f:
                profile_data = json.load(f)
                
            # Load trigger images
            for trigger in profile_data.get('triggers', []):
                image_path = trigger.get('trigger_image_path')
                if image_path:
                    full_image_path = profile_dir / image_path
                    if full_image_path.exists():
                        # Load image as numpy array
                        trigger_image = cv2.imread(str(full_image_path))
                        trigger['trigger_image'] = trigger_image
                        
            return profile_data
            
        except Exception as e:
            print(f"프로필 로드 오류: {e}")
            return None
            
    def list_profiles(self) -> List[str]:
        """
        Get list of available profile names
        
        Returns:
            List[str]: List of profile names
        """
        try:
            profiles = []
            for item in self.profiles_dir.iterdir():
                if item.is_dir():
                    profile_file = item / "profile.json"
                    if profile_file.exists():
                        profiles.append(item.name)
            return sorted(profiles)
        except Exception:
            return []
            
    def delete_profile(self, profile_name: str) -> bool:
        """
        Delete a profile and all associated files
        
        Args:
            profile_name: Name of the profile to delete
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            profile_dir = self.profiles_dir / profile_name
            if profile_dir.exists():
                shutil.rmtree(profile_dir)
                return True
            return False
        except Exception as e:
            print(f"프로필 삭제 오류: {e}")
            return False
            
    def export_profile(self, profile_name: str, export_path: str) -> bool:
        """
        Export a profile to a zip file or directory
        
        Args:
            profile_name: Name of the profile to export
            export_path: Path to export the profile to
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            profile_dir = self.profiles_dir / profile_name
            if not profile_dir.exists():
                return False
                
            # Create archive
            shutil.make_archive(export_path, 'zip', profile_dir)
            return True
            
        except Exception as e:
            print(f"프로필 내보내기 오류: {e}")
            return False
            
    def import_profile(self, archive_path: str, profile_name: str = None) -> bool:
        """
        Import a profile from a zip file
        
        Args:
            archive_path: Path to the profile archive
            profile_name: Optional name for the imported profile
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            if profile_name is None:
                profile_name = Path(archive_path).stem
                
            profile_dir = self.profiles_dir / profile_name
            
            # Extract archive
            shutil.unpack_archive(archive_path, profile_dir)
            
            return True
            
        except Exception as e:
            print(f"프로필 가져오기 오류: {e}")
            return False
            
    def validate_profile(self, profile_data: Dict) -> List[str]:
        """
        Validate profile data structure and return any issues
        
        Args:
            profile_data: Profile data to validate
            
        Returns:
            List[str]: List of validation issues (empty if valid)
        """
        issues = []
        
        if not isinstance(profile_data, dict):
            issues.append("프로필 데이터가 유효한 딕셔너리가 아닙니다")
            return issues
            
        if 'triggers' not in profile_data:
            issues.append("프로필에 트리거 목록이 없습니다")
            return issues
            
        triggers = profile_data['triggers']
        if not isinstance(triggers, list):
            issues.append("트리거는 리스트 형태여야 합니다")
            return issues
            
        for i, trigger in enumerate(triggers):
            if not isinstance(trigger, dict):
                issues.append(f"트리거 {i}이 유효한 딕셔너리가 아닙니다")
                continue
                
            # Check required fields
            required_fields = ['name', 'action_type']
            for field in required_fields:
                if field not in trigger:
                    issues.append(f"트리거 {i}에 필수 필드 '{field}'가 없습니다")
                    
            # Check action type
            action_type = trigger.get('action_type')
            if action_type not in ['click', 'count']:
                issues.append(f"트리거 {i}의 action_type이 유효하지 않습니다: {action_type}")
                
        return issues
        
    def _get_timestamp(self) -> str:
        """Get current timestamp as string"""
        from datetime import datetime
        return datetime.now().isoformat()
        
    def create_sample_profile(self) -> bool:
        """Create a sample profile for testing purposes"""
        try:
            sample_triggers = [
                {
                    "name": "샘플 클릭 트리거",
                    "enabled": True,
                    "action_type": "click",
                    "click_coordinates": {"x": 500, "y": 300},
                    "recognition_settings": {
                        "method": "template_matching",
                        "confidence_threshold": 0.85,
                        "search_roi": None,
                        "multi_scale": False
                    },
                    "post_action_delay_ms": 500
                },
                {
                    "name": "샘플 카운트 트리거",
                    "enabled": True,
                    "action_type": "count",
                    "click_coordinates": {"x": 0, "y": 0},
                    "recognition_settings": {
                        "method": "template_matching",
                        "confidence_threshold": 0.80,
                        "search_roi": None,
                        "multi_scale": True
                    },
                    "post_action_delay_ms": 0
                }
            ]
            
            return self.save_profile("샘플_프로필", sample_triggers)
            
        except Exception as e:
            print(f"샘플 프로필 생성 오류: {e}")
            return False