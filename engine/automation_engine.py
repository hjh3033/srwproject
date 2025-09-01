"""
Core automation engine implementing the main macro loop
Handles screen capture, image recognition, OCR, and action execution
Based on proposal specification 3.3.2 - OCR Integration
"""

import time
import cv2
import numpy as np
import pyautogui
import re
import traceback
from datetime import datetime
from PySide6.QtCore import QThread, Signal
from typing import List, Dict, Any, Optional, Tuple

# Screen capture library
try:
    import bettercam
except ImportError:
    bettercam = None

# OCR libraries for text recognition
try:
    import tesserocr
    from PIL import Image
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    print("Warning: tesserocr 또는 Pillow가 설치되지 않았습니다. OCR 기능이 비활성화됩니다.")


class AutomationEngine(QThread):
    """
    Main automation engine running in separate thread
    Performs continuous screen capture, image recognition, OCR, and action execution
    """
    
    # Qt signals for communication with GUI
    status_update = Signal(str)
    error_occurred = Signal(str)
    item_counted = Signal(str, int)  # trigger_name, count
    
    def __init__(self, state_machine=None):
        super().__init__()
        self.state_machine = state_machine
        self.triggers = []
        self.running = False
        
        # Screen capture setup
        self.camera = None
        self._init_camera()
        
        # Performance settings
        self.loop_delay = 0.01  # 10ms delay between iterations
        
        # OCR initialization
        self.ocr_available = OCR_AVAILABLE
        if self.ocr_available:
            self.status_update.emit("OCR 기능 사용 가능 (tesserocr)")
        else:
            self.status_update.emit("OCR 기능 사용 불가 - tesserocr 설치 필요")
        
    def _init_camera(self):
        """Initialize screen capture camera"""
        if bettercam:
            try:
                self.camera = bettercam.create()
                self.status_update.emit("BetterCam 초기화 완료")
            except Exception as e:
                self.status_update.emit(f"BetterCam 초기화 실패: {e}")
        else:
            self.status_update.emit("BetterCam 사용 불가, PyAutoGUI 사용")
            
    def set_triggers(self, triggers):
        """Update the list of active triggers"""
        self.triggers = [t for t in triggers if t.get('enabled', True)]
    
    def stop(self):
        """Stop the automation engine"""
        self.running = False
        
    def run(self):
        """Main automation loop running in separate thread"""
        try:
            self.running = True
            self.status_update.emit("자동화 엔진 시작")
            
            # Main automation loop with comprehensive error handling
            while self.running:
                try:
                    # Check if we have triggers to process
                    if not self.triggers:
                        time.sleep(0.1)
                        continue
                        
                    # Capture screen
                    screenshot = self._capture_screen()
                    if screenshot is None:
                        continue
                        
                    # Process each trigger
                    for trigger in self.triggers:
                        if not self.running:
                            break
                            
                        self._process_trigger(trigger, screenshot)
                        
                    # Small delay to prevent 100% CPU usage
                    time.sleep(self.loop_delay)
                    
                except Exception as e:
                    # Handle individual loop iteration errors
                    error_details = {
                        'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        'error_type': type(e).__name__,
                        'error_message': str(e),
                        'traceback': traceback.format_exc()
                    }
                    
                    error_msg = (f"자동화 루프 오류가 발생했습니다.\n\n"
                                f"시간: {error_details['timestamp']}\n"
                                f"오류 타입: {error_details['error_type']}\n"
                                f"오류 메시지: {error_details['error_message']}")
                    
                    self.error_occurred.emit(error_msg)
                    
                    # Continue loop after error (don't stop automation)
                    time.sleep(1.0)  # Wait 1 second before retrying
                    
        except Exception as e:
            # Handle critical errors that stop automation
            self.running = False
            error_details = {
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'error_type': type(e).__name__,
                'error_message': str(e),
                'traceback': traceback.format_exc()
            }
            
            error_msg = (f"치명적인 자동화 오류가 발생했습니다.\n\n"
                        f"시간: {error_details['timestamp']}\n"
                        f"오류 타입: {error_details['error_type']}\n"
                        f"오류 메시지: {error_details['error_message']}\n\n"
                        f"자동화가 중지되었습니다.")
            
            self.error_occurred.emit(error_msg)
            
        finally:
            self.running = False
            self.status_update.emit("자동화 엔진 중지")
            
    def _capture_screen(self) -> Optional[np.ndarray]:
        """Capture current screen content"""
        try:
            if self.camera and bettercam:
                # Use BetterCam for high performance capture
                frame = self.camera.grab()
                if frame is not None:
                    # Convert to OpenCV format (BGR)
                    return cv2.cvtColor(np.array(frame), cv2.COLOR_RGB2BGR)
            
            # Fallback to PyAutoGUI
            screenshot = pyautogui.screenshot()
            # Convert PIL to OpenCV format (BGR)
            return cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
            
        except Exception as e:
            self.error_occurred.emit(f"화면 캡처 오류: {str(e)}")
            return None
            
    def _process_trigger(self, trigger: Dict[str, Any], screenshot: np.ndarray):
        """Process a single trigger against the current screenshot"""
        try:
            action_type = trigger.get('action_type', 'click')
            
            if action_type == 'ocr_count':
                # Process OCR-based counting
                self._process_ocr_trigger(trigger, screenshot)
            else:
                # Process traditional image-based triggers
                self._process_image_trigger(trigger, screenshot)
                
        except Exception as e:
            trigger_name = trigger.get('name', 'Unknown')
            error_msg = f"트리거 처리 오류 ({trigger_name}): {str(e)}"
            self.error_occurred.emit(error_msg)
            
    def _process_image_trigger(self, trigger: Dict[str, Any], screenshot: np.ndarray):
        """Process traditional image-based triggers (click, count)"""
        try:
            # Load trigger image path
            trigger_image_path = trigger.get('trigger_image_path', '')
            if not trigger_image_path:
                return
                
            # Load template image
            template = cv2.imread(trigger_image_path)
            if template is None:
                return
                
            # Apply search ROI if specified
            search_area = screenshot
            search_offset = (0, 0)
            
            roi = trigger.get('recognition_settings', {}).get('search_roi')
            if roi:
                x, y, w, h = roi['x'], roi['y'], roi['width'], roi['height']
                search_area = screenshot[y:y+h, x:x+w]
                search_offset = (x, y)
                
            # Perform image matching based on method
            matches = self._find_image_matches(search_area, template, trigger, search_offset)
            
            if matches:
                action_type = trigger.get('action_type', 'click')
                
                if action_type == 'click':
                    self._execute_click_action(trigger, matches)
                elif action_type == 'count':
                    self._execute_count_action(trigger, matches)
                    
        except Exception as e:
            raise Exception(f"이미지 트리거 처리 중 오류: {str(e)}")
            
    def _process_ocr_trigger(self, trigger: Dict[str, Any], screenshot: np.ndarray):
        """Process OCR-based triggers for text recognition and number counting"""
        try:
            if not self.ocr_available:
                return
                
            # Step 1: Find reference image using template matching
            trigger_image_path = trigger.get('trigger_image_path', '')
            if not trigger_image_path:
                return
                
            # Load template image for reference
            template = cv2.imread(trigger_image_path)
            if template is None:
                return
                
            # Apply search ROI if specified for template matching
            search_area = screenshot
            search_offset = (0, 0)
            
            roi = trigger.get('recognition_settings', {}).get('search_roi')
            if roi:
                x, y, w, h = roi['x'], roi['y'], roi['width'], roi['height']
                search_area = screenshot[y:y+h, x:x+w]
                search_offset = (x, y)
                
            # Find template matches
            matches = self._template_matching(search_area, template, 
                                            trigger.get('recognition_settings', {}).get('confidence_threshold', 0.85))
            
            if not matches:
                return
                
            # Step 2: For each match, extract OCR region and read text
            ocr_roi = trigger.get('ocr_roi')
            if not ocr_roi:
                return
                
            total_count = 0
            
            for match in matches:
                try:
                    # Calculate absolute OCR region coordinates based on match position
                    match_x = match['x'] + search_offset[0]
                    match_y = match['y'] + search_offset[1]
                    
                    # OCR ROI is relative to the found template position
                    ocr_x = match_x + ocr_roi['x']
                    ocr_y = match_y + ocr_roi['y']
                    ocr_w = ocr_roi['width']
                    ocr_h = ocr_roi['height']
                    
                    # Ensure coordinates are within screen bounds
                    ocr_x = max(0, min(ocr_x, screenshot.shape[1] - ocr_w))
                    ocr_y = max(0, min(ocr_y, screenshot.shape[0] - ocr_h))
                    ocr_w = min(ocr_w, screenshot.shape[1] - ocr_x)
                    ocr_h = min(ocr_h, screenshot.shape[0] - ocr_y)
                    
                    # Extract OCR region
                    ocr_region = screenshot[ocr_y:ocr_y+ocr_h, ocr_x:ocr_x+ocr_w]
                    
                    if ocr_region.size == 0:
                        continue
                        
                    # Convert to PIL Image for tesserocr
                    ocr_image_pil = Image.fromarray(cv2.cvtColor(ocr_region, cv2.COLOR_BGR2RGB))
                    
                    # Extract text using tesserocr
                    extracted_text = tesserocr.image_to_text(ocr_image_pil).strip()
                    
                    # Parse numbers from extracted text using regex
                    numbers = self._extract_numbers_from_text(extracted_text)
                    
                    # Add to total count
                    for number in numbers:
                        total_count += number
                        
                except Exception as e:
                    # Log individual OCR region errors but continue processing
                    print(f"OCR 영역 처리 오류: {str(e)}")
                    continue
            
            # Step 3: Emit count signal if any numbers were found
            if total_count > 0:
                trigger_name = trigger.get('name', 'OCR Trigger')
                self.item_counted.emit(trigger_name, total_count)
                
                # Apply post-action delay
                delay = trigger.get('post_action_delay_ms', 100) / 1000.0
                time.sleep(delay)
                
        except Exception as e:
            raise Exception(f"OCR 트리거 처리 중 오류: {str(e)}")
            
    def _extract_numbers_from_text(self, text: str) -> List[int]:
        """Extract all numbers from OCR text using regular expressions"""
        try:
            # Find all sequences of digits in the text
            number_pattern = r'\d+'
            matches = re.findall(number_pattern, text)
            
            # Convert to integers
            numbers = []
            for match in matches:
                try:
                    number = int(match)
                    numbers.append(number)
                except ValueError:
                    continue
                    
            return numbers
            
        except Exception as e:
            print(f"숫자 추출 오류: {str(e)}")
            return []
            
    def _find_image_matches(self, screenshot: np.ndarray, template: np.ndarray, 
                           trigger: Dict[str, Any], search_offset: Tuple[int, int] = (0, 0)) -> List[Dict[str, Any]]:
        """Find all matches of template image in screenshot using specified method"""
        try:
            settings = trigger.get('recognition_settings', {})
            method = settings.get('method', 'template')
            threshold = settings.get('confidence_threshold', 0.85)
            
            if method == 'template':
                return self._template_matching(screenshot, template, threshold, search_offset)
            elif method == 'multiscale_template':
                return self._multiscale_template_matching(screenshot, template, settings, search_offset)
            elif method == 'orb':
                return self._orb_matching(screenshot, template, threshold, search_offset)
            else:
                return self._template_matching(screenshot, template, threshold, search_offset)
                
        except Exception as e:
            raise Exception(f"이미지 매칭 중 오류: {str(e)}")
            
    def _template_matching(self, screenshot: np.ndarray, template: np.ndarray, 
                          threshold: float, search_offset: Tuple[int, int] = (0, 0)) -> List[Dict[str, Any]]:
        """Perform basic template matching"""
        try:
            # Convert to grayscale
            screenshot_gray = cv2.cvtColor(screenshot, cv2.COLOR_BGR2GRAY)
            template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
            
            # Perform template matching
            result = cv2.matchTemplate(screenshot_gray, template_gray, cv2.TM_CCOEFF_NORMED)
            
            # Find matches above threshold
            locations = np.where(result >= threshold)
            matches = []
            
            h, w = template_gray.shape
            for pt in zip(*locations[::-1]):  # Switch columns and rows
                confidence = result[pt[1], pt[0]]
                matches.append({
                    'x': pt[0] + w // 2 + search_offset[0],  # Center of match with offset
                    'y': pt[1] + h // 2 + search_offset[1],
                    'confidence': float(confidence)
                })
            
            # Apply non-maximum suppression to remove overlapping detections
            if matches:
                matches = self._non_maximum_suppression(matches, template.shape[:2])
                
            return matches
            
        except Exception as e:
            raise Exception(f"템플릿 매칭 중 오류: {str(e)}")
            
    def _multiscale_template_matching(self, screenshot: np.ndarray, template: np.ndarray, 
                                     settings: Dict[str, Any], search_offset: Tuple[int, int] = (0, 0)) -> List[Dict[str, Any]]:
        """Perform multi-scale template matching for scale-invariant detection"""
        try:
            scale_range = settings.get('multi_scale_range', [0.8, 1.2, 10])
            min_scale, max_scale, steps = scale_range[0], scale_range[1], int(scale_range[2])
            threshold = settings.get('confidence_threshold', 0.85)
            
            all_matches = []
            
            # Generate scale factors
            scale_factors = np.linspace(min_scale, max_scale, steps)
            
            for scale in scale_factors:
                # Resize template
                new_width = int(template.shape[1] * scale)
                new_height = int(template.shape[0] * scale)
                
                if new_width < 10 or new_height < 10:  # Skip very small templates
                    continue
                    
                scaled_template = cv2.resize(template, (new_width, new_height))
                
                # Perform template matching at this scale
                matches = self._template_matching(screenshot, scaled_template, threshold, search_offset)
                
                # Add scale information to matches
                for match in matches:
                    match['scale'] = scale
                    
                all_matches.extend(matches)
            
            # Apply non-maximum suppression across all scales
            if all_matches:
                all_matches = self._non_maximum_suppression(all_matches, template.shape[:2])
                
            return all_matches
            
        except Exception as e:
            raise Exception(f"멀티스케일 매칭 중 오류: {str(e)}")
            
    def _orb_matching(self, screenshot: np.ndarray, template: np.ndarray, 
                     threshold: float, search_offset: Tuple[int, int] = (0, 0)) -> List[Dict[str, Any]]:
        """Perform ORB feature-based matching for rotation-invariant detection"""
        try:
            # Create ORB detector
            orb = cv2.ORB_create(nfeatures=1000)
            
            # Convert to grayscale
            screenshot_gray = cv2.cvtColor(screenshot, cv2.COLOR_BGR2GRAY)
            template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
            
            # Find keypoints and descriptors
            kp1, des1 = orb.detectAndCompute(template_gray, None)
            kp2, des2 = orb.detectAndCompute(screenshot_gray, None)
            
            if des1 is None or des2 is None:
                return []
            
            # Create matcher
            bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
            matches = bf.match(des1, des2)
            
            # Sort matches by distance
            matches = sorted(matches, key=lambda x: x.distance)
            
            # Filter good matches (top 20% or at least 10 matches)
            good_matches = matches[:max(len(matches) // 5, 10)]
            
            if len(good_matches) < 4:  # Need at least 4 points for homography
                return []
            
            # Extract matched keypoints
            src_pts = np.float32([kp1[m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)
            dst_pts = np.float32([kp2[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)
            
            # Find homography
            M, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)
            
            if M is None:
                return []
            
            # Get template corners
            h, w = template_gray.shape
            corners = np.float32([[0, 0], [w, 0], [w, h], [0, h]]).reshape(-1, 1, 2)
            
            # Transform corners to screenshot coordinates
            transformed_corners = cv2.perspectiveTransform(corners, M)
            
            # Calculate center point
            center_x = np.mean(transformed_corners[:, 0, 0]) + search_offset[0]
            center_y = np.mean(transformed_corners[:, 0, 1]) + search_offset[1]
            
            # Calculate confidence based on number of good matches
            confidence = min(len(good_matches) / 50.0, 1.0)  # Normalize to 0-1
            
            if confidence >= threshold:
                return [{
                    'x': int(center_x),
                    'y': int(center_y),
                    'confidence': confidence
                }]
            else:
                return []
                
        except Exception as e:
            # Fallback to template matching if ORB fails
            print(f"ORB 매칭 실패, 템플릿 매칭으로 대체: {str(e)}")
            return self._template_matching(screenshot, template, threshold, search_offset)
            
    def _non_maximum_suppression(self, matches: List[Dict[str, Any]], template_shape: Tuple[int, int]) -> List[Dict[str, Any]]:
        """Remove overlapping detections using non-maximum suppression"""
        if not matches:
            return matches
            
        # Sort by confidence (descending)
        matches = sorted(matches, key=lambda x: x['confidence'], reverse=True)
        
        # Template dimensions for overlap calculation
        template_h, template_w = template_shape
        overlap_threshold = 0.3  # 30% overlap threshold
        
        filtered_matches = []
        
        for current_match in matches:
            is_overlapping = False
            
            for existing_match in filtered_matches:
                # Calculate overlap
                dx = abs(current_match['x'] - existing_match['x'])
                dy = abs(current_match['y'] - existing_match['y'])
                
                # Check if centers are too close (indicating overlap)
                if dx < template_w * overlap_threshold and dy < template_h * overlap_threshold:
                    is_overlapping = True
                    break
            
            if not is_overlapping:
                filtered_matches.append(current_match)
        
        return filtered_matches
        
    def _execute_click_action(self, trigger: Dict[str, Any], matches: List[Dict[str, Any]]):
        """Execute click action on the first match"""
        try:
            if not matches:
                return
                
            match = matches[0]
            coords = trigger.get('click_coordinates', {})
            
            # Use custom coordinates if specified, otherwise use match center
            x = coords.get('x', match['x'])
            y = coords.get('y', match['y'])
            
            # Perform click
            pyautogui.click(x, y)
            
            # Apply post-action delay
            delay = trigger.get('post_action_delay_ms', 500) / 1000.0
            time.sleep(delay)
            
        except Exception as e:
            raise Exception(f"클릭 실행 중 오류: {str(e)}")
            
    def _execute_count_action(self, trigger: Dict[str, Any], matches: List[Dict[str, Any]]):
        """Execute count action and emit signal with count"""
        try:
            count = len(matches)
            if count > 0:
                trigger_name = trigger.get('name', 'Unknown')
                self.item_counted.emit(trigger_name, count)
                
                # Apply post-action delay
                delay = trigger.get('post_action_delay_ms', 0) / 1000.0
                if delay > 0:
                    time.sleep(delay)
                    
        except Exception as e:
            raise Exception(f"카운트 실행 중 오류: {str(e)}")


# Factory function for creating automation system
def create_automation_system(state_machine=None):
    """Create and return a new AutomationEngine instance"""
    return AutomationEngine(state_machine)


if __name__ == "__main__":
    # Test the AutomationEngine
    print("AutomationEngine 테스트 시작...")
    
    engine = AutomationEngine()
    print(f"OCR 사용 가능: {engine.ocr_available}")
    
    # Test OCR text extraction
    if engine.ocr_available:
        test_text = "Score: 12345 Points: 67890"
        numbers = engine._extract_numbers_from_text(test_text)
        print(f"추출된 숫자: {numbers}")
    
    print("AutomationEngine 테스트 완료.")