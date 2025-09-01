"""
Automation engine implementation with threading model
Based on proposal specification 2.2.2 - Threading Model
Enhanced with detailed automation logic from specification 2.2.1

This module implements the core automation logic that runs independently
from the GUI thread using PySide6's QThread and signal-slot mechanism.
Includes screen capture, image matching, and action execution.
"""

import time
import os
import cv2
import numpy as np
import pyautogui
from PySide6.QtCore import QObject, QThread, Signal, Slot

# Import BetterCam with fallback handling
try:
    import bettercam
    BETTERCAM_AVAILABLE = True
except ImportError:
    BETTERCAM_AVAILABLE = False
    print("Warning: BetterCam not available, falling back to PyAutoGUI for screen capture")


class AutomationEngine(QObject):
    """
    Core automation engine that handles screen capture, image matching,
    and action execution in a separate thread.
    """
    
    # Signals for communicating with GUI thread
    status_updated = Signal(str)  # Emits status messages
    item_counted = Signal(str, int)  # Emits item name and count
    error_occurred = Signal(str)  # Emits error messages
    
    def __init__(self):
        super().__init__()
        self.is_running = False
        self.triggers = []  # List of trigger configurations
        
        # Initialize screen capture system
        self.camera = None
        self.screenshot = None
        self._initialize_capture_system()
        
    def set_triggers(self, triggers):
        """Set the list of triggers to process"""
        self.triggers = triggers
        
    def start_automation(self):
        """Start the automation process"""
        self.is_running = True
        self.status_updated.emit("자동화 시작됨")
        
    def stop_automation(self):
        """Stop the automation process"""
        self.is_running = False
        self.status_updated.emit("자동화 중지됨")
        
    def _initialize_capture_system(self):
        """Initialize screen capture system (BetterCam or fallback)"""
        try:
            if BETTERCAM_AVAILABLE:
                self.camera = bettercam.create()
                self.status_updated.emit("BetterCam 초기화 완료")
            else:
                self.camera = None
                self.status_updated.emit("PyAutoGUI 화면 캡처 사용")
        except Exception as e:
            self.camera = None
            self.status_updated.emit(f"화면 캡처 초기화 오류: {str(e)}")
        
    @Slot()
    def run(self):
        """
        Main automation loop that runs in separate thread.
        Enhanced with comprehensive error handling per specification 3.2.
        """
        import traceback
        
        try:
            self.status_updated.emit("자동화 엔진 실행 중...")
            
            # Hardcoded trigger list for testing (as requested)
            # TODO: Replace with dynamic trigger loading from GUI
            hardcoded_triggers = [
                {
                    'name': '확인 버튼',
                    'image_path': 'triggers/ok_button.png',
                    'click_coordinates': {'x': 500, 'y': 300},
                    'action_type': 'click',
                    'confidence_threshold': 0.8
                },
                {
                    'name': '골드 아이템',
                    'image_path': 'triggers/gold_item.png', 
                    'click_coordinates': {'x': 0, 'y': 0},
                    'action_type': 'count',
                    'confidence_threshold': 0.8
                },
                {
                    'name': '포션',
                    'image_path': 'triggers/potion.png',
                    'click_coordinates': {'x': 600, 'y': 400},
                    'action_type': 'click', 
                    'confidence_threshold': 0.75
                }
            ]
            
            # Load trigger images into memory
            loaded_triggers = self._load_trigger_images(hardcoded_triggers)
            
            iteration_count = 0
            
            # Main automation loop wrapped in comprehensive error handling
            try:
                while self.is_running:
                    iteration_count += 1
                    
                    # Step 1: Screen capture using BetterCam or PyAutoGUI
                    screenshot = self._capture_screen()
                    
                    if screenshot is None:
                        time.sleep(0.1)
                        continue
                    
                    # Step 2: Process each trigger with image matching
                    for trigger in loaded_triggers:
                        if not self.is_running:
                            break
                        self._process_trigger_with_matching(trigger, screenshot)
                    
                    # Status update every 100 iterations (~10 seconds)
                    if iteration_count % 100 == 0:
                        self.status_updated.emit(f"자동화 실행 중... (반복: {iteration_count})")
                    
                    # Step 3: Small delay to prevent 100% CPU usage
                    time.sleep(0.1)  # 100ms delay as requested
                    
            except Exception as e:
                # Critical error occurred in main loop - stop automation
                self.is_running = False
                
                # Generate detailed error information with traceback
                error_details = {
                    'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                    'iteration': iteration_count,
                    'error_type': type(e).__name__,
                    'error_message': str(e),
                    'traceback': traceback.format_exc(),
                    'triggers_count': len(loaded_triggers),
                    'system_info': {
                        'python_version': __import__('sys').version,
                        'opencv_version': cv2.__version__ if 'cv2' in globals() else 'Unknown'
                    }
                }
                
                # Create comprehensive error message
                error_msg = (
                    f"치명적인 자동화 오류가 발생했습니다.\n\n"
                    f"시간: {error_details['timestamp']}\n"
                    f"반복 횟수: {error_details['iteration']}\n"
                    f"오류 타입: {error_details['error_type']}\n"
                    f"오류 메시지: {error_details['error_message']}\n\n"
                    f"상세 오류 정보:\n{error_details['traceback']}"
                )
                
                # Emit error signal with detailed information
                self.error_occurred.emit(error_msg)
                
                # Log error for debugging
                self.status_updated.emit(f"자동화 중단됨: {error_details['error_type']}")
                
        except Exception as initialization_error:
            # Error occurred during initialization
            self.is_running = False
            init_error_msg = (
                f"자동화 엔진 초기화 오류:\n"
                f"시간: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"오류: {str(initialization_error)}\n"
                f"Traceback:\n{traceback.format_exc()}"
            )
            self.error_occurred.emit(init_error_msg)
            
        finally:
            # Ensure clean shutdown
            self.is_running = False
            self.status_updated.emit("자동화 엔진 종료됨")
            
    def _capture_screen(self):
        """
        Capture current screen content using BetterCam or PyAutoGUI fallback.
        Returns numpy array of screenshot or None if failed.
        """
        try:
            if BETTERCAM_AVAILABLE and self.camera is not None:
                # Use BetterCam for high-performance capture
                frame = self.camera.grab()
                if frame is not None:
                    # Convert to numpy array and BGR color format for OpenCV
                    screenshot = np.array(frame)
                    if len(screenshot.shape) == 3:
                        # Convert RGB to BGR for OpenCV compatibility
                        screenshot = cv2.cvtColor(screenshot, cv2.COLOR_RGB2BGR)
                    return screenshot
                    
            # Fallback to PyAutoGUI
            pil_screenshot = pyautogui.screenshot()
            # Convert PIL to numpy array
            screenshot = np.array(pil_screenshot)
            # Convert RGB to BGR for OpenCV
            screenshot = cv2.cvtColor(screenshot, cv2.COLOR_RGB2BGR)
            return screenshot
            
        except Exception as e:
            self.error_occurred.emit(f"화면 캡처 실패: {str(e)}")
            return None
    
    def _load_trigger_images(self, trigger_list):
        """
        Load trigger images from file paths into memory.
        Returns list of triggers with loaded image data.
        """
        loaded_triggers = []
        
        for trigger in trigger_list:
            try:
                image_path = trigger.get('image_path', '')
                
                # Check if image file exists
                if os.path.exists(image_path):
                    # Load image using OpenCV
                    trigger_image = cv2.imread(image_path, cv2.IMREAD_COLOR)
                    
                    if trigger_image is not None:
                        # Add image data to trigger
                        trigger_copy = trigger.copy()
                        trigger_copy['image_data'] = trigger_image
                        loaded_triggers.append(trigger_copy)
                        self.status_updated.emit(f"트리거 이미지 로드됨: {trigger['name']}")
                    else:
                        self.status_updated.emit(f"이미지 로드 실패: {image_path}")
                else:
                    # Image file doesn't exist - create placeholder for testing
                    self.status_updated.emit(f"이미지 파일 없음: {image_path} (테스트 모드)")
                    trigger_copy = trigger.copy()
                    trigger_copy['image_data'] = None  # Will skip matching
                    loaded_triggers.append(trigger_copy)
                    
            except Exception as e:
                self.error_occurred.emit(f"트리거 이미지 로드 오류 ({trigger.get('name', 'Unknown')}): {str(e)}")
        
        return loaded_triggers
        
    def _process_trigger_with_matching(self, trigger, screenshot):
        """
        Process a single trigger against current screenshot using cv2.matchTemplate.
        Enhanced with ROI support and multi-instance detection per specification 3.1.2.
        """
        try:
            trigger_name = trigger.get('name', 'Unknown Trigger')
            action_type = trigger.get('action_type', 'click')
            recognition_settings = trigger.get('recognition_settings', {})
            confidence_threshold = recognition_settings.get('confidence_threshold', 0.8)
            search_roi = recognition_settings.get('search_roi', None)
            trigger_image = trigger.get('image_data')
            
            # Skip if no image data (file doesn't exist)
            if trigger_image is None:
                return
                
            # Apply ROI if specified - crop the search area
            search_area = screenshot
            roi_offset = {'x': 0, 'y': 0}  # Track offset for coordinate adjustment
            
            if search_roi is not None:
                roi_x = search_roi.get('x', 0)
                roi_y = search_roi.get('y', 0)
                roi_width = search_roi.get('width', screenshot.shape[1])
                roi_height = search_roi.get('height', screenshot.shape[0])
                
                # Validate ROI bounds
                roi_x = max(0, min(roi_x, screenshot.shape[1] - 1))
                roi_y = max(0, min(roi_y, screenshot.shape[0] - 1))
                roi_width = min(roi_width, screenshot.shape[1] - roi_x)
                roi_height = min(roi_height, screenshot.shape[0] - roi_y)
                
                # Crop screenshot to ROI
                search_area = screenshot[roi_y:roi_y + roi_height, roi_x:roi_x + roi_width]
                roi_offset = {'x': roi_x, 'y': roi_y}
                
                self.status_updated.emit(f"ROI 적용: {trigger_name} ({roi_x},{roi_y},{roi_width},{roi_height})")
            
            # Convert to grayscale for template matching
            if len(search_area.shape) == 3:
                search_area_gray = cv2.cvtColor(search_area, cv2.COLOR_BGR2GRAY)
            else:
                search_area_gray = search_area
                
            if len(trigger_image.shape) == 3:
                trigger_gray = cv2.cvtColor(trigger_image, cv2.COLOR_BGR2GRAY)
            else:
                trigger_gray = trigger_image
            
            # Check if trigger image is larger than search area
            if (trigger_gray.shape[0] > search_area_gray.shape[0] or 
                trigger_gray.shape[1] > search_area_gray.shape[1]):
                self.status_updated.emit(f"트리거 이미지가 검색 영역보다 큽니다: {trigger_name}")
                return
            
            # Choose matching method based on trigger settings
            method = recognition_settings.get('method', 'template')
            
            if method == 'template':
                matches = self._template_matching(search_area_gray, trigger_gray, confidence_threshold, roi_offset)
            elif method == 'multiscale_template':
                multi_scale_range = recognition_settings.get('multi_scale_range', [0.8, 1.2, 10])
                matches = self._multiscale_template_matching(search_area_gray, trigger_gray, confidence_threshold, roi_offset, multi_scale_range)
            elif method == 'orb':
                matches = self._orb_matching(search_area, trigger_image, confidence_threshold, roi_offset)
            else:
                self.status_updated.emit(f"알 수 없는 매칭 방법: {method}, 기본 템플릿 매칭 사용")
                matches = self._template_matching(search_area_gray, trigger_gray, confidence_threshold, roi_offset)
            
            if matches:
                # Found matches - execute action based on type
                if action_type == 'click':
                    # Use first (highest confidence) match for clicking
                    self._execute_click_action(trigger, matches[0])
                elif action_type == 'count':
                    # Count ALL matches for counting
                    self._execute_count_action(trigger, len(matches))
                    
        except Exception as e:
            self.error_occurred.emit(f"트리거 처리 오류 ({trigger_name}): {str(e)}")
            
    def _execute_click_action(self, trigger, match_data):
        """Execute click action for matched trigger - enhanced for ROI support"""
        try:
            trigger_name = trigger.get('name', 'Unknown')
            
            # Use specified coordinates or match location
            click_coords = trigger.get('click_coordinates', {})
            
            # If coordinates are specified, use them; otherwise use match center
            if click_coords.get('x', 0) != 0 or click_coords.get('y', 0) != 0:
                click_x = click_coords.get('x', 0)
                click_y = click_coords.get('y', 0)
            else:
                # Use center of matched template
                click_x = match_data.get('x', 0)
                click_y = match_data.get('y', 0)
            
            # Get confidence for logging
            confidence = match_data.get('confidence', 0.0)
            
            # Perform click using PyAutoGUI
            pyautogui.click(click_x, click_y)
            
            self.status_updated.emit(
                f"클릭 실행: {trigger_name} at ({click_x}, {click_y}) "
                f"[신뢰도: {confidence:.2f}]"
            )
            
            # Add post-action delay from trigger settings
            delay_ms = trigger.get('post_action_delay_ms', 500)
            time.sleep(delay_ms / 1000.0)
            
        except Exception as e:
            self.error_occurred.emit(f"클릭 실행 오류: {str(e)}")
            
    def _execute_count_action(self, trigger, match_count):
        """Execute count action for matched trigger - enhanced for multi-instance detection"""
        try:
            trigger_name = trigger.get('name', 'Unknown')
            
            # Only emit signal if matches were found
            if match_count > 0:
                # Emit count signal to GUI
                self.item_counted.emit(trigger_name, match_count)
                
                self.status_updated.emit(
                    f"아이템 카운트: {trigger_name} - {match_count}개 발견"
                )
            
        except Exception as e:
            self.error_occurred.emit(f"카운트 실행 오류: {str(e)}")
            
    def _template_matching(self, search_area_gray, trigger_gray, confidence_threshold, roi_offset):
        """
        Standard template matching implementation.
        """
        try:
            # Perform template matching using OpenCV
            result = cv2.matchTemplate(search_area_gray, trigger_gray, cv2.TM_CCOEFF_NORMED)
            
            # Find ALL locations where confidence exceeds threshold
            locations = np.where(result >= confidence_threshold)
            
            # Convert to (x, y) coordinates and adjust for ROI offset
            matches = []
            template_height, template_width = trigger_gray.shape
            
            for y, x in zip(locations[0], locations[1]):
                # Adjust coordinates for ROI offset
                absolute_x = x + roi_offset['x']
                absolute_y = y + roi_offset['y']
                
                # Store match with confidence score
                confidence = result[y, x]
                matches.append({
                    'x': absolute_x + template_width // 2,  # Center of template
                    'y': absolute_y + template_height // 2,
                    'confidence': float(confidence),
                    'template_x': absolute_x,  # Top-left corner
                    'template_y': absolute_y
                })
            
            # Sort matches by confidence (highest first)
            matches.sort(key=lambda m: m['confidence'], reverse=True)
            return matches
            
        except Exception as e:
            self.error_occurred.emit(f"템플릿 매칭 오류: {str(e)}")
            return []
            
    def _multiscale_template_matching(self, search_area_gray, trigger_gray, confidence_threshold, roi_offset, multi_scale_range):
        """
        Multi-scale template matching implementation per specification 3.1.2-3.
        Performs template matching at multiple scales and returns best matches.
        """
        try:
            start_scale, end_scale, steps = multi_scale_range
            all_matches = []
            
            # Generate scale factors
            scale_factors = np.linspace(start_scale, end_scale, steps)
            
            for scale in scale_factors:
                # Resize template according to scale
                new_width = int(trigger_gray.shape[1] * scale)
                new_height = int(trigger_gray.shape[0] * scale)
                
                # Skip if resized template is too large or too small
                if (new_width <= 0 or new_height <= 0 or 
                    new_width > search_area_gray.shape[1] or 
                    new_height > search_area_gray.shape[0]):
                    continue
                
                # Resize template
                scaled_template = cv2.resize(trigger_gray, (new_width, new_height))
                
                # Perform template matching
                result = cv2.matchTemplate(search_area_gray, scaled_template, cv2.TM_CCOEFF_NORMED)
                
                # Find locations that exceed threshold
                locations = np.where(result >= confidence_threshold)
                
                # Process matches for this scale
                for y, x in zip(locations[0], locations[1]):
                    # Adjust coordinates for ROI offset
                    absolute_x = x + roi_offset['x']
                    absolute_y = y + roi_offset['y']
                    
                    # Store match with confidence score and scale info
                    confidence = result[y, x]
                    all_matches.append({
                        'x': absolute_x + new_width // 2,  # Center of template
                        'y': absolute_y + new_height // 2,
                        'confidence': float(confidence),
                        'template_x': absolute_x,
                        'template_y': absolute_y,
                        'scale': scale,
                        'width': new_width,
                        'height': new_height
                    })
            
            # Sort all matches by confidence (highest first)
            all_matches.sort(key=lambda m: m['confidence'], reverse=True)
            
            # Remove overlapping matches (Non-Maximum Suppression)
            filtered_matches = self._non_maximum_suppression(all_matches, overlap_threshold=0.3)
            
            return filtered_matches
            
        except Exception as e:
            self.error_occurred.emit(f"멀티스케일 템플릿 매칭 오류: {str(e)}")
            return []
            
    def _orb_matching(self, search_area, trigger_image, confidence_threshold, roi_offset):
        """
        ORB feature-based matching implementation per specification 3.1.2-4.
        Uses ORB feature detector with BFMatcher for robust matching.
        """
        try:
            # Create ORB detector
            orb = cv2.ORB_create(nfeatures=500)
            
            # Convert images to grayscale if needed
            if len(search_area.shape) == 3:
                search_gray = cv2.cvtColor(search_area, cv2.COLOR_BGR2GRAY)
            else:
                search_gray = search_area
                
            if len(trigger_image.shape) == 3:
                template_gray = cv2.cvtColor(trigger_image, cv2.COLOR_BGR2GRAY)
            else:
                template_gray = trigger_image
            
            # Detect keypoints and compute descriptors
            kp1, des1 = orb.detectAndCompute(template_gray, None)
            kp2, des2 = orb.detectAndCompute(search_gray, None)
            
            if des1 is None or des2 is None:
                return []
            
            # Create BFMatcher object
            bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
            
            # Match descriptors using KNN
            try:
                matches = bf.knnMatch(des1, des2, k=2)
            except cv2.error:
                return []
            
            # Apply Lowe's ratio test
            good_matches = []
            for match_pair in matches:
                if len(match_pair) == 2:
                    m, n = match_pair
                    if m.distance < 0.7 * n.distance:
                        good_matches.append(m)
            
            # Calculate match quality based on number of good matches
            min_good_matches = max(10, len(kp1) * 0.1)  # At least 10 or 10% of template keypoints
            
            if len(good_matches) >= min_good_matches:
                # Calculate center of matched region
                template_points = np.float32([kp1[m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)
                search_points = np.float32([kp2[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)
                
                # Find homography if we have enough points
                if len(good_matches) >= 4:
                    try:
                        homography, mask = cv2.findHomography(template_points, search_points, cv2.RANSAC, 5.0)
                        
                        if homography is not None:
                            # Get template corners
                            h, w = template_gray.shape
                            corners = np.float32([[0, 0], [w, 0], [w, h], [0, h]]).reshape(-1, 1, 2)
                            
                            # Transform corners to search image space
                            transformed_corners = cv2.perspectiveTransform(corners, homography)
                            
                            # Calculate center of transformed template
                            center_x = np.mean(transformed_corners[:, 0, 0])
                            center_y = np.mean(transformed_corners[:, 0, 1])
                            
                            # Adjust for ROI offset
                            absolute_x = int(center_x) + roi_offset['x']
                            absolute_y = int(center_y) + roi_offset['y']
                            
                            # Calculate confidence based on inliers ratio
                            inliers = np.sum(mask)
                            confidence = min(1.0, (inliers / len(good_matches)) * (len(good_matches) / min_good_matches))
                            
                            if confidence >= confidence_threshold:
                                return [{
                                    'x': absolute_x,
                                    'y': absolute_y,
                                    'confidence': float(confidence),
                                    'method': 'orb',
                                    'good_matches': len(good_matches),
                                    'inliers': int(inliers)
                                }]
                                
                    except cv2.error as e:
                        self.status_updated.emit(f"Homography 계산 실패: {str(e)}")
                
                # Fallback: use average of good match positions
                if len(good_matches) > 0:
                    avg_x = np.mean([kp2[m.trainIdx].pt[0] for m in good_matches])
                    avg_y = np.mean([kp2[m.trainIdx].pt[1] for m in good_matches])
                    
                    # Adjust for ROI offset
                    absolute_x = int(avg_x) + roi_offset['x']
                    absolute_y = int(avg_y) + roi_offset['y']
                    
                    # Calculate confidence based on number of good matches
                    confidence = min(1.0, len(good_matches) / min_good_matches)
                    
                    if confidence >= confidence_threshold:
                        return [{
                            'x': absolute_x,
                            'y': absolute_y,
                            'confidence': float(confidence),
                            'method': 'orb',
                            'good_matches': len(good_matches)
                        }]
            
            return []
            
        except Exception as e:
            self.error_occurred.emit(f"ORB 매칭 오류: {str(e)}")
            return []
            
    def _non_maximum_suppression(self, matches, overlap_threshold=0.3):
        """
        Apply non-maximum suppression to remove overlapping detections.
        """
        if not matches:
            return []
            
        # Sort by confidence
        matches = sorted(matches, key=lambda x: x['confidence'], reverse=True)
        
        kept = []
        for current in matches:
            # Check if current match overlaps significantly with any kept match
            should_keep = True
            
            for kept_match in kept:
                # Calculate overlap based on distance
                dx = current['x'] - kept_match['x']
                dy = current['y'] - kept_match['y']
                distance = np.sqrt(dx*dx + dy*dy)
                
                # If matches are too close, skip the lower confidence one
                overlap_distance = min(current.get('width', 50), current.get('height', 50)) * overlap_threshold
                if distance < overlap_distance:
                    should_keep = False
                    break
            
            if should_keep:
                kept.append(current)
        
        return kept


class WorkerThread(QThread):
    """
    Worker thread that manages the AutomationEngine in a separate thread.
    Handles the lifecycle of the automation engine and provides thread safety.
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Create automation engine instance
        self.automation_engine = AutomationEngine()
        
        # Move automation engine to this thread
        self.automation_engine.moveToThread(self)
        
        # Connect thread lifecycle to engine
        self.started.connect(self.automation_engine.run)
        
    def start_automation(self, triggers):
        """
        Start automation with given triggers.
        
        Args:
            triggers: List of trigger configurations
        """
        # Set triggers and start the automation engine
        self.automation_engine.set_triggers(triggers)
        self.automation_engine.start_automation()
        
        # Start the thread if not already running
        if not self.isRunning():
            self.start()
            
    def stop_automation(self):
        """Stop automation and clean up thread"""
        # Stop the automation engine
        self.automation_engine.stop_automation()
        
        # Wait for thread to finish with timeout
        if not self.wait(3000):  # 3 second timeout
            # Force terminate if thread doesn't stop gracefully
            self.terminate()
            self.wait()
            
    def get_engine(self):
        """Get reference to the automation engine for signal connections"""
        return self.automation_engine
        
    def run(self):
        """
        Thread's main execution method.
        Starts the event loop for this thread.
        """
        # Execute the thread's event loop
        # The automation engine's run method will be called via signal-slot
        self.exec()


# Convenience functions for easy integration
def create_automation_system():
    """
    Create and return a configured automation system.
    
    Returns:
        WorkerThread: Configured worker thread with automation engine
    """
    return WorkerThread()


def example_usage():
    """
    Example of how to use the automation engine with threading.
    This function demonstrates the basic usage pattern.
    """
    from PySide6.QtWidgets import QApplication
    import sys
    
    # Create application
    app = QApplication(sys.argv)
    
    # Create worker thread and automation engine
    worker_thread = create_automation_system()
    engine = worker_thread.get_engine()
    
    # Connect signals to handle updates
    engine.status_updated.connect(lambda msg: print(f"Status: {msg}"))
    engine.item_counted.connect(lambda name, count: print(f"Item counted: {name} x{count}"))
    engine.error_occurred.connect(lambda error: print(f"Error: {error}"))
    
    # Example trigger configuration
    sample_triggers = [
        {
            'name': 'Sample Trigger 1',
            'action_type': 'click',
            'enabled': True
        },
        {
            'name': 'Sample Counter',
            'action_type': 'count',
            'enabled': True
        }
    ]
    
    # Start automation
    worker_thread.start_automation(sample_triggers)
    
    # Run for a short time then stop
    from PySide6.QtCore import QTimer
    
    def stop_after_delay():
        print("Stopping automation...")
        worker_thread.stop_automation()
        app.quit()
    
    # Stop after 5 seconds
    QTimer.singleShot(5000, stop_after_delay)
    
    # Start event loop
    return app.exec()


if __name__ == "__main__":
    # Run example when script is executed directly
    example_usage()