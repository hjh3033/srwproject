"""
Screen overlay for user-friendly trigger creation
Based on proposal specification 2.1.2 - Trigger Creation Workflow

This module provides a full-screen overlay that allows users to select
screen regions for trigger image capture through mouse drag selection.
"""

import sys
from PySide6.QtWidgets import QWidget, QApplication
from PySide6.QtCore import Qt, Signal, QRect, QPoint
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QPixmap
import pyautogui


class ScreenOverlay(QWidget):
    """
    Full-screen transparent overlay for interactive screen region selection.
    Allows users to drag-select rectangular areas for trigger image capture.
    """
    
    # Signal emitted when user completes region selection
    region_selected = Signal(QRect)  # Emits the selected rectangle coordinates
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Initialize selection state
        self.start_point = QPoint()
        self.end_point = QPoint()
        self.is_selecting = False
        self.screen_pixmap = None
        
        self._setup_overlay()
        self._capture_screen()
        
    def _setup_overlay(self):
        """Configure overlay window properties"""
        # Set window flags for frameless, always-on-top overlay
        self.setWindowFlags(
            Qt.FramelessWindowHint |           # Remove window frame
            Qt.WindowStaysOnTopHint |          # Always stay on top
            Qt.Tool |                          # Prevent taskbar appearance
            Qt.WindowDoesNotAcceptFocus        # Don't steal focus but still receive mouse events
        )
        
        # Set window attributes for proper mouse handling
        self.setAttribute(Qt.WA_TranslucentBackground, False)  # Ensure solid background for mouse events
        self.setAttribute(Qt.WA_NoSystemBackground, False)     # Allow system background
        
        # Set window to full screen
        self.showFullScreen()
        
        # Enable mouse tracking for smooth drag selection
        self.setMouseTracking(True)
        
        # Set cursor to crosshair for selection mode
        self.setCursor(Qt.CrossCursor)
        
        # Set background color instead of opacity to ensure mouse events work
        self.setStyleSheet("background-color: rgba(0, 0, 0, 100);")  # Semi-transparent black
        
    def _capture_screen(self):
        """Capture the current screen content as background"""
        try:
            # Capture full screen using pyautogui
            screenshot = pyautogui.screenshot()
            
            # Convert PIL image to QPixmap
            screenshot.save('temp_screenshot.png')  # Temporary save
            self.screen_pixmap = QPixmap('temp_screenshot.png')
            
            # Clean up temporary file
            import os
            try:
                os.remove('temp_screenshot.png')
            except:
                pass
                
        except Exception as e:
            print(f"Screen capture error: {e}")
            self.screen_pixmap = None
    
    def paintEvent(self, event):
        """Custom paint event to draw screen background and selection rectangle"""
        painter = QPainter(self)
        
        try:
            # Fill entire screen with semi-transparent background
            painter.fillRect(self.rect(), QColor(0, 0, 0, 80))  # Dark semi-transparent background
            
            # Draw captured screen as background (dimmed) if available
            if self.screen_pixmap:
                painter.setOpacity(0.3)
                painter.drawPixmap(self.rect(), self.screen_pixmap)
                painter.setOpacity(1.0)
            
            # Draw selection rectangle if user is selecting
            if self.is_selecting and not self.start_point.isNull() and not self.end_point.isNull():
                selection_rect = QRect(self.start_point, self.end_point).normalized()
                
                # Clear the selection area (make it more visible)
                painter.fillRect(selection_rect, QColor(255, 255, 255, 50))  # Light overlay in selection
                
                # Draw selection rectangle border
                selection_pen = QPen(QColor(255, 0, 0, 255), 3, Qt.SolidLine)  # Thick red border
                painter.setPen(selection_pen)
                painter.drawRect(selection_rect)
                
                # Draw corner handles for visual feedback
                self._draw_corner_handles(painter, selection_rect)
                
            # Always draw instructions text
            self._draw_instructions(painter)
                
        except Exception as e:
            print(f"Paint event error: {e}")
            
    def _draw_instructions(self, painter):
        """Draw instruction text on the overlay"""
        painter.setPen(QPen(QColor(255, 255, 255, 255), 2))  # White text
        font = painter.font()
        font.setPointSize(16)
        font.setBold(True)
        painter.setFont(font)
        
        # Draw instruction text at the top center
        text = "마우스를 드래그하여 트리거 영역을 선택하세요. ESC키로 취소할 수 있습니다."
        text_rect = painter.boundingRect(self.rect(), Qt.AlignTop | Qt.AlignHCenter, text)
        text_rect.moveTop(50)  # Move down from top
        
        # Draw background for text
        painter.fillRect(text_rect.adjusted(-10, -5, 10, 5), QColor(0, 0, 0, 180))
        
        # Draw the text
        painter.drawText(text_rect, Qt.AlignCenter, text)
            
    def _draw_corner_handles(self, painter, rect):
        """Draw corner handles on selection rectangle"""
        handle_size = 6
        handle_brush = QBrush(QColor(255, 0, 0, 255))  # Red handles
        painter.setBrush(handle_brush)
        painter.setPen(Qt.NoPen)
        
        # Top-left handle
        painter.drawRect(rect.topLeft().x() - handle_size//2, 
                        rect.topLeft().y() - handle_size//2, 
                        handle_size, handle_size)
        
        # Top-right handle
        painter.drawRect(rect.topRight().x() - handle_size//2, 
                        rect.topRight().y() - handle_size//2, 
                        handle_size, handle_size)
        
        # Bottom-left handle
        painter.drawRect(rect.bottomLeft().x() - handle_size//2, 
                        rect.bottomLeft().y() - handle_size//2, 
                        handle_size, handle_size)
        
        # Bottom-right handle
        painter.drawRect(rect.bottomRight().x() - handle_size//2, 
                        rect.bottomRight().y() - handle_size//2, 
                        handle_size, handle_size)
    
    def mousePressEvent(self, event):
        """Handle mouse press event to start selection"""
        print(f"Mouse press detected: {event.button()}, position: {event.position().toPoint()}")
        if event.button() == Qt.LeftButton:
            self.start_point = event.position().toPoint()
            self.end_point = self.start_point
            self.is_selecting = True
            print(f"Selection started at: {self.start_point}")
            self.update()  # Trigger repaint
            
    def mouseMoveEvent(self, event):
        """Handle mouse move event to update selection rectangle"""
        if self.is_selecting and event.buttons() & Qt.LeftButton:
            self.end_point = event.position().toPoint()
            self.update()  # Trigger repaint
            
    def mouseReleaseEvent(self, event):
        """Handle mouse release event to complete selection"""
        if event.button() == Qt.LeftButton and self.is_selecting:
            self.end_point = event.position().toPoint()
            
            # Create normalized rectangle from selection points
            selection_rect = QRect(self.start_point, self.end_point).normalized()
            
            # Clean up selection state immediately
            self.is_selecting = False
            
            # Only emit signal if selection has meaningful size
            if selection_rect.width() > 10 and selection_rect.height() > 10:
                # Emit the selected region coordinates
                self.region_selected.emit(selection_rect)
            
            # Force immediate cleanup and close
            self._cleanup_overlay()
            
    def keyPressEvent(self, event):
        """Handle key press events"""
        # Allow Escape key to cancel selection
        if event.key() == Qt.Key_Escape:
            self._cleanup_overlay()
        else:
            super().keyPressEvent(event)
    
    def _cleanup_overlay(self):
        """Perform thorough cleanup of the overlay"""
        # Reset all state
        self.is_selecting = False
        self.start_point = QPoint()
        self.end_point = QPoint()
        
        # Clear screen pixmap to free memory
        self.screen_pixmap = None
        
        # Restore parent window if it was hidden
        self._restore_parent_window()
        
        # Remove all window flags and restore normal state
        self.setWindowFlags(Qt.Widget)
        
        # Hide, close, and force deletion
        self.hide()
        self.close()
        
        # Process events to ensure cleanup
        from PySide6.QtWidgets import QApplication
        QApplication.processEvents()
        
        # Force immediate deletion
        self.deleteLater()
    
    def _restore_parent_window(self):
        """Restore the parent window that was hidden during overlay creation"""
        try:
            from PySide6.QtWidgets import QApplication
            
            # Try to find the main window from QApplication
            app = QApplication.instance()
            if app:
                # Look for MainWindow instances
                for widget in app.allWidgets():
                    # Check if it's a MainWindow (has specific attributes we know exist)
                    if (hasattr(widget, 'screen_overlay') and 
                        hasattr(widget, 'automation_engine') and
                        hasattr(widget, 'current_triggers')):
                        # This is likely our MainWindow
                        if not widget.isVisible():
                            widget.show()
                            widget.raise_()
                            widget.activateWindow()
                        break
                        
        except Exception as e:
            print(f"Error restoring parent window: {e}")
    
    def show_selection_overlay(self):
        """Public method to show the overlay and start selection process"""
        self.show()
        self.raise_()
        self.activateWindow()


def test_overlay():
    """Test function for the screen overlay"""
    app = QApplication(sys.argv)
    
    def on_region_selected(rect):
        print(f"Selected region: x={rect.x()}, y={rect.y()}, "
              f"width={rect.width()}, height={rect.height()}")
        app.quit()
    
    # Create and show overlay
    overlay = ScreenOverlay()
    overlay.region_selected.connect(on_region_selected)
    overlay.show_selection_overlay()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    test_overlay()