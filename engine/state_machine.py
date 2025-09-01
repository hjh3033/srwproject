"""
State machine implementation for macro automation system
Uses python-statemachine for robust state management
"""

from statemachine import StateMachine, State
from PySide6.QtCore import QObject, Signal


class MacroStateMachine(StateMachine, QObject):
    """
    Finite State Machine for managing macro automation states
    Ensures predictable state transitions and prevents invalid operations
    """
    
    # Define states
    idle = State(initial=True)
    configuring = State()
    running = State()
    paused = State()
    error = State()
    
    # Define transitions
    start_configuring = idle.to(configuring)
    finish_configuring = configuring.to(idle)
    cancel_configuring = configuring.to(idle)
    
    start_macro = idle.to(running)
    pause_macro = running.to(paused)
    resume_macro = paused.to(running)
    stop_macro = (running | paused).to(idle)
    
    error_occurred = (running | paused | configuring).to(error)
    recover_from_error = error.to(idle)
    
    # Qt signals for GUI updates
    state_changed = Signal(str)
    
    def __init__(self):
        StateMachine.__init__(self)
        QObject.__init__(self)
        
        # Connect state change events to signal emission
        self.add_transition_observer(self._on_state_change)
        
    def _on_state_change(self, transition, source, target):
        """Emit Qt signal when state changes"""
        self.state_changed.emit(target.id)
        
    def get_current_state(self):
        """Get the current state as a string"""
        return self.current_state.id
        
    def can_start_macro(self):
        """Check if macro can be started from current state"""
        return self.current_state == self.idle
        
    def can_configure(self):
        """Check if configuration can be started from current state"""
        return self.current_state == self.idle
        
    def is_running(self):
        """Check if macro is currently running"""
        return self.current_state == self.running
        
    def is_paused(self):
        """Check if macro is currently paused"""
        return self.current_state == self.paused
        
    def is_active(self):
        """Check if macro is either running or paused"""
        return self.current_state in (self.running, self.paused)