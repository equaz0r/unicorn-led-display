import time
import math
import machine
import network
import ntptime
from galactic import GalacticUnicorn
from picographics import PicoGraphics, DISPLAY_GALACTIC_UNICORN as DISPLAY
from pimoroni_i2c import PimoroniI2C
from breakout_encoder import BreakoutEncoder
from neokey_lib import create_neokey
from example_code import supercomputer, rainbow, fire, starfield
import random

# Try to import WiFi credentials
try:
    from secrets import WIFI_SSID, WIFI_PASSWORD
    wifi_available = True
except ImportError:
    print("Create secrets.py with your WiFi credentials to get time from NTP")
    wifi_available = False

# Constants
MENU_TIMEOUT = 30  # seconds
DISPLAY_WIDTH = 53
DISPLAY_HEIGHT = 11
DEFAULT_TIME_OFFSET = +1  # Default time offset in hours

# Clock constants
MIDDAY_HUE = 1.1
MIDNIGHT_HUE = 0.8
HUE_OFFSET = -0.1
MIDDAY_SATURATION = 1.0
MIDNIGHT_SATURATION = 1.0
MIDDAY_VALUE = 0.8
MIDNIGHT_VALUE = 0.3

# Menu items
MENU_ITEMS = [
    "Clock",
    "Calendar",
    "Messages",
    "Weather",
    "Energy",
    "Home",
    "Screensaver",
    "Settings",
    "Preview"
]

# NeoKey button states
BUTTON_ENTER = 0
BUTTON_UP = 1
BUTTON_DOWN = 2
BUTTON_BACK = 3

# Button colors (RGB format, 50% brightness)
def scale_color(color, factor):
    return tuple(int(c * factor) for c in color)

BUTTON_COLORS = [
    scale_color((0, 255, 0), 0.5),      # OK/Enter - Green, 50% brightness
    scale_color((0, 200, 255), 0.5),    # Up - Light blue, 50% brightness
    scale_color((0, 0, 128), 0.5),      # Down - Dark blue, 50% brightness
    scale_color((255, 0, 0), 0.5)       # ESC/Cancel - Red, 50% brightness
]

class DisplaySystem:
    def __init__(self):
        # Overclock to 200MHz
        machine.freq(200000000)
        
        # Initialize display
        self.galactic = GalacticUnicorn()
        self.graphics = PicoGraphics(DISPLAY)
        self.brightness = 0.5
        
        # Initialize I2C
        print("Initializing I2C...")
        self.i2c = machine.I2C(0, scl=machine.Pin(5), sda=machine.Pin(4), freq=100000)
        
        # Initialize encoder
        print("Initializing encoder...")
        self.encoder = BreakoutEncoder(self.i2c)
        self.encoder.set_brightness(1.0)
        
        # Initialize NeoKey
        print("Initializing NeoKey...")
        self.neokey = create_neokey()
        
        # Set initial button colors
        for i, color in enumerate(BUTTON_COLORS):
            self.neokey.set_colour(i, color)
        self.neokey.show()
        
        # Initialize RTC
        self.rtc = machine.RTC()
        self.last_second = None
        
        # Add debounce tracking
        self.last_press_time = 0
        self.debounce_ms = 50  # 50ms debounce time
        
        # Track button states
        self.button_states = [False] * 4
        
        # Initialize other display properties
        self.pen_black = self.graphics.create_pen(0, 0, 0)
        self.pen_white = self.graphics.create_pen(255, 255, 255)
        self.pen_red = self.graphics.create_pen(255, 0, 0)
        self.pen_green = self.graphics.create_pen(0, 255, 0)
        self.pen_blue = self.graphics.create_pen(0, 0, 255)
        self.pen_yellow = self.graphics.create_pen(255, 255, 0)
        self.pen_purple = self.graphics.create_pen(255, 0, 255)
        self.pen_cyan = self.graphics.create_pen(0, 255, 255)
        self.pen_orange = self.graphics.create_pen(255, 165, 0)
        self.pen_pink = self.graphics.create_pen(255, 192, 203)
        self.pen_brown = self.graphics.create_pen(165, 42, 42)
        self.pen_gray = self.graphics.create_pen(128, 128, 128)
        self.pen_light_gray = self.graphics.create_pen(211, 211, 211)
        self.pen_dark_gray = self.graphics.create_pen(64, 64, 64)
        self.pen_light_blue = self.graphics.create_pen(173, 216, 230)
        self.pen_light_green = self.graphics.create_pen(144, 238, 144)
        self.pen_light_red = self.graphics.create_pen(255, 182, 193)
        self.pen_light_yellow = self.graphics.create_pen(255, 255, 224)
        self.pen_light_purple = self.graphics.create_pen(230, 230, 250)
        self.pen_light_cyan = self.graphics.create_pen(224, 255, 255)
        self.pen_light_orange = self.graphics.create_pen(255, 218, 185)
        self.pen_light_pink = self.graphics.create_pen(255, 228, 225)
        self.pen_light_brown = self.graphics.create_pen(210, 180, 140)
        self.pen_light_gray_blue = self.graphics.create_pen(176, 196, 222)
        self.pen_light_gray_green = self.graphics.create_pen(152, 251, 152)
        self.pen_light_gray_red = self.graphics.create_pen(255, 160, 122)
        self.pen_light_gray_yellow = self.graphics.create_pen(255, 250, 205)
        self.pen_light_gray_purple = self.graphics.create_pen(230, 230, 250)
        self.pen_light_gray_cyan = self.graphics.create_pen(224, 255, 255)
        self.pen_light_gray_orange = self.graphics.create_pen(255, 218, 185)
        self.pen_light_gray_pink = self.graphics.create_pen(255, 228, 225)
        self.pen_light_gray_brown = self.graphics.create_pen(210, 180, 140)
        
        # Initialize menu state
        self.current_menu = 0
        self.last_menu_change = time.ticks_ms()
        self.menu_active = False  # Start with clock display
        self.parameter_mode = False
        self.current_parameter = 0
        
        # Default parameter values
        self.default_parameters = {
            "Brightness": 0.5,    # Overall display brightness (0.0-1.0)
            "Contrast": 0.5,      # Text contrast (0.0-1.0)
            "Saturation": 0.5,    # Background color saturation (0.0-1.0)
            "Hue": 0.5,          # Background color hue offset (-0.5 to 0.5)
            "TimeOffset": 1,      # Time offset in hours (-12 to +12)
            "Invert": False       # Display inversion (True/False)
        }
        
        # Initialize display parameters with default values
        self.parameters = self.default_parameters.copy()
        
        # Store original clock constants for reference
        self.original_constants = {
            "MIDDAY_HUE": MIDDAY_HUE,
            "MIDNIGHT_HUE": MIDNIGHT_HUE,
            "MIDDAY_SATURATION": MIDDAY_SATURATION,
            "MIDNIGHT_SATURATION": MIDNIGHT_SATURATION
        }
        
        # Date display state
        self.showing_date = False
        self.date_display_start = 0
        self.DATE_DISPLAY_DURATION = 5000  # 5 seconds in milliseconds
        
        # Initialize time
        self.current_time = None
        self.time_offset = DEFAULT_TIME_OFFSET
        if wifi_available:
            self.sync_time()
        else:
            # Set a default time if no WiFi
            self.rtc.datetime((2024, 1, 1, 0, 0, 0, 0, 0))
        
        # Set font to bitmap8 for better visibility
        self.graphics.set_font("bitmap8")
        
        # Calculate fixed positions for time display
        self.TIME_WIDTH = 8  # Width of each digit in bitmap8 font
        self.SPACE_WIDTH = 4  # Width of space character
        self.COLON_WIDTH = 4  # Width of colon
        self.DAY_WIDTH = 12  # Width of day abbreviation (MON, TUE, etc.)
        
        # Calculate total width of time display
        self.TOTAL_TIME_WIDTH = (
            self.TIME_WIDTH * 6 +  # 6 digits for HH:MM:SS
            self.COLON_WIDTH * 2 +  # 2 colons
            self.SPACE_WIDTH +      # Space before day
            self.DAY_WIDTH          # Day abbreviation
        )
        
        # Calculate total width of date display
        self.TOTAL_DATE_WIDTH = (
            self.TIME_WIDTH * 6 +  # 6 digits for DD/MM/YY
            self.COLON_WIDTH * 2   # 2 slashes
        )
        
        # Calculate starting X position to center the display
        self.TIME_START_X = (DISPLAY_WIDTH - self.TOTAL_TIME_WIDTH) // 2
        self.DATE_START_X = (DISPLAY_WIDTH - self.TOTAL_DATE_WIDTH) // 2
        
        # Y position for text (centered vertically)
        self.TEXT_Y = 2
        
        # Set encoder LED to white by default
        self.encoder.set_led(255, 255, 255)
        
        self.encoder_position = 0  # Track encoder position for relative movement
        
        self.screensavers = [
            {"name": "SUPERCMPTR", "init": supercomputer.init, "draw": supercomputer.draw, "module": supercomputer},
            {"name": "RAINBOW", "init": rainbow.init, "draw": rainbow.draw, "module": rainbow},
            {"name": "FIRE", "init": fire.init, "draw": fire.draw, "module": fire},
            {"name": "STARFIELD", "init": starfield.init, "draw": starfield.draw, "module": starfield},
        ]
        self.screensaver_mode = False
        self.current_screensaver = 0
        self.screensaver_last_switch = 0  # Timestamp for screensaver debounce
        
        # Add settings menu state tracking
        self.settings_edit_mode = False
        self.settings_preview_mode = False
        self.settings_preview_start = 0
        self.settings_preview_duration = 3000  # 3 seconds
        self.settings_blink_state = False
        self.settings_blink_last = 0
        self.settings_blink_interval = 500  # 500ms blink interval
        self.default_flash_state = False
        self.default_flash_count = 0
        self.default_flash_last = 0
        self.default_flash_interval = 200  # 200ms for faster flash
        self.default_flash_duration = 1000  # 1 second total for two flashes
        
        # Add sleep mode tracking
        self.sleep_mode = False
        self.sleep_brightness = 0.05
        self.previous_brightness = 0.5
        
        # Add button state tracking for built-in buttons
        self.last_button_states = {
            'A': False,
            'B': False,
            'C': False,
            'D': False,
            'LUX_UP': False,
            'LUX_DOWN': False,
            'VOL_UP': False,
            'VOL_DOWN': False,
            'SLEEP': False
        }
        
        # Add button repeat tracking
        self.button_repeat_delay = 500  # 500ms initial delay
        self.button_repeat_interval = 100  # 100ms between repeats
        self.button_repeat_timers = {
            'UP': 0,
            'DOWN': 0,
            'LUX_UP': 0,
            'LUX_DOWN': 0,
            'VOL_UP': 0,
            'VOL_DOWN': 0
        }
        self.button_repeat_states = {
            'UP': False,
            'DOWN': False,
            'LUX_UP': False,
            'LUX_DOWN': False,
            'VOL_UP': False,
            'VOL_DOWN': False
        }
    
    def handle_builtin_buttons(self):
        """Handle built-in Unicorn buttons"""
        current_time = time.ticks_ms()
        
        # Handle A, B, C, D buttons (mapped to OK, UP, DOWN, BACK)
        if self.galactic.is_pressed(GalacticUnicorn.SWITCH_A):
            if not self.last_button_states['A']:
                self.last_button_states['A'] = True
                # Simulate OK button press
                self.handle_neokey_press(BUTTON_ENTER)
        else:
            self.last_button_states['A'] = False
            
        if self.galactic.is_pressed(GalacticUnicorn.SWITCH_B):
            if not self.last_button_states['B']:
                self.last_button_states['B'] = True
                self.button_repeat_timers['UP'] = current_time
                self.button_repeat_states['UP'] = True
                # Simulate UP button press
                self.handle_neokey_press(BUTTON_UP)
            elif self.button_repeat_states['UP']:
                if time.ticks_diff(current_time, self.button_repeat_timers['UP']) > self.button_repeat_delay:
                    if time.ticks_diff(current_time, self.button_repeat_timers['UP']) % self.button_repeat_interval < 10:
                        self.handle_neokey_press(BUTTON_UP)
        else:
            self.last_button_states['B'] = False
            self.button_repeat_states['UP'] = False
            
        if self.galactic.is_pressed(GalacticUnicorn.SWITCH_C):
            if not self.last_button_states['C']:
                self.last_button_states['C'] = True
                self.button_repeat_timers['DOWN'] = current_time
                self.button_repeat_states['DOWN'] = True
                # Simulate DOWN button press
                self.handle_neokey_press(BUTTON_DOWN)
            elif self.button_repeat_states['DOWN']:
                if time.ticks_diff(current_time, self.button_repeat_timers['DOWN']) > self.button_repeat_delay:
                    if time.ticks_diff(current_time, self.button_repeat_timers['DOWN']) % self.button_repeat_interval < 10:
                        self.handle_neokey_press(BUTTON_DOWN)
        else:
            self.last_button_states['C'] = False
            self.button_repeat_states['DOWN'] = False
            
        if self.galactic.is_pressed(GalacticUnicorn.SWITCH_D):
            if not self.last_button_states['D']:
                self.last_button_states['D'] = True
                # Simulate BACK button press
                self.handle_neokey_press(BUTTON_BACK)
        else:
            self.last_button_states['D'] = False
        
        # Handle LUX +/- buttons
        if self.galactic.is_pressed(GalacticUnicorn.SWITCH_BRIGHTNESS_UP):
            if not self.last_button_states['LUX_UP']:
                self.last_button_states['LUX_UP'] = True
                self.button_repeat_timers['LUX_UP'] = current_time
                self.button_repeat_states['LUX_UP'] = True
                # Increase brightness by 0.01, up to 1.0
                new_brightness = min(1.0, self.parameters["Brightness"] + 0.01)
                self.parameters["Brightness"] = new_brightness
                self.update_all_led_brightness()
            elif self.button_repeat_states['LUX_UP']:
                if time.ticks_diff(current_time, self.button_repeat_timers['LUX_UP']) > self.button_repeat_delay:
                    if time.ticks_diff(current_time, self.button_repeat_timers['LUX_UP']) % self.button_repeat_interval < 10:
                        new_brightness = min(1.0, self.parameters["Brightness"] + 0.01)
                        self.parameters["Brightness"] = new_brightness
                        self.update_all_led_brightness()
        else:
            self.last_button_states['LUX_UP'] = False
            self.button_repeat_states['LUX_UP'] = False
            
        if self.galactic.is_pressed(GalacticUnicorn.SWITCH_BRIGHTNESS_DOWN):
            if not self.last_button_states['LUX_DOWN']:
                self.last_button_states['LUX_DOWN'] = True
                self.button_repeat_timers['LUX_DOWN'] = current_time
                self.button_repeat_states['LUX_DOWN'] = True
                # Decrease brightness by 0.01, down to 0.0
                new_brightness = max(0.0, self.parameters["Brightness"] - 0.01)
                self.parameters["Brightness"] = new_brightness
                self.update_all_led_brightness()
            elif self.button_repeat_states['LUX_DOWN']:
                if time.ticks_diff(current_time, self.button_repeat_timers['LUX_DOWN']) > self.button_repeat_delay:
                    if time.ticks_diff(current_time, self.button_repeat_timers['LUX_DOWN']) % self.button_repeat_interval < 10:
                        new_brightness = max(0.0, self.parameters["Brightness"] - 0.01)
                        self.parameters["Brightness"] = new_brightness
                        self.update_all_led_brightness()
        else:
            self.last_button_states['LUX_DOWN'] = False
            self.button_repeat_states['LUX_DOWN'] = False
        
        # Handle VOL +/- buttons (reserved for future use)
        if self.galactic.is_pressed(GalacticUnicorn.SWITCH_VOLUME_UP):
            if not self.last_button_states['VOL_UP']:
                self.last_button_states['VOL_UP'] = True
                self.button_repeat_timers['VOL_UP'] = current_time
                self.button_repeat_states['VOL_UP'] = True
                # Reserved for future volume control
                pass
            elif self.button_repeat_states['VOL_UP']:
                if time.ticks_diff(current_time, self.button_repeat_timers['VOL_UP']) > self.button_repeat_delay:
                    if time.ticks_diff(current_time, self.button_repeat_timers['VOL_UP']) % self.button_repeat_interval < 10:
                        # Reserved for future volume control
                        pass
        else:
            self.last_button_states['VOL_UP'] = False
            self.button_repeat_states['VOL_UP'] = False
            
        if self.galactic.is_pressed(GalacticUnicorn.SWITCH_VOLUME_DOWN):
            if not self.last_button_states['VOL_DOWN']:
                self.last_button_states['VOL_DOWN'] = True
                self.button_repeat_timers['VOL_DOWN'] = current_time
                self.button_repeat_states['VOL_DOWN'] = True
                # Reserved for future volume control
                pass
            elif self.button_repeat_states['VOL_DOWN']:
                if time.ticks_diff(current_time, self.button_repeat_timers['VOL_DOWN']) > self.button_repeat_delay:
                    if time.ticks_diff(current_time, self.button_repeat_timers['VOL_DOWN']) % self.button_repeat_interval < 10:
                        # Reserved for future volume control
                        pass
        else:
            self.last_button_states['VOL_DOWN'] = False
            self.button_repeat_states['VOL_DOWN'] = False
        
        # Handle SLEEP button (Zzz)
        if self.galactic.is_pressed(GalacticUnicorn.SWITCH_SLEEP):
            if not self.last_button_states['SLEEP']:
                self.last_button_states['SLEEP'] = True
                if self.screensaver_mode:
                    # Second press: exit screensaver and enter sleep mode
                    self.screensaver_mode = False
                    self.sleep_mode = True
                    self.previous_brightness = self.parameters["Brightness"]
                    self.parameters["Brightness"] = self.sleep_brightness
                    self.update_all_led_brightness()
                elif self.sleep_mode:
                    # Third press: exit sleep mode and restore brightness
                    self.sleep_mode = False
                    self.parameters["Brightness"] = self.previous_brightness
                    self.update_all_led_brightness()
                else:
                    # First press: enter random screensaver
                    self.enter_screensaver_mode()
        else:
            self.last_button_states['SLEEP'] = False

    def handle_neokey_press(self, button):
        """Handle a single NeoKey button press"""
        current_time = time.ticks_ms()
        if time.ticks_diff(current_time, self.last_press_time) < self.debounce_ms:
            return
            
        # Use full brightness for button press highlight
        self.neokey.set_colour(button, (255, 255, 255))
        self.neokey.show()
        
        if self.screensaver_mode:
            if button == BUTTON_BACK:
                self.screensaver_mode = False
            if button == BUTTON_UP:
                handler = getattr(self.screensavers[self.current_screensaver]["module"], "handle_up", None)
                if callable(handler):
                    handler()
            if button == BUTTON_DOWN:
                handler = getattr(self.screensavers[self.current_screensaver]["module"], "handle_down", None)
                if callable(handler):
                    handler()
        # Show date when OK or ESC is pressed on clock screen
        elif not self.menu_active and not self.screensaver_mode and (button == BUTTON_ENTER or button == BUTTON_BACK):
            self.showing_date = True
            self.date_display_start = time.ticks_ms()
            self.last_second = None  # Force redraw
        # Handle parameter mode controls
        elif self.parameter_mode:
            if button == BUTTON_UP:
                if self.settings_edit_mode:
                    self.handle_parameter_change(1)  # Increase value
                else:
                    self.current_parameter = (self.current_parameter - 1) % (len(self.parameters) + 1)
            elif button == BUTTON_DOWN:
                if self.settings_edit_mode:
                    self.handle_parameter_change(-1)  # Decrease value
                else:
                    self.current_parameter = (self.current_parameter + 1) % (len(self.parameters) + 1)
            elif button == BUTTON_BACK:
                if self.settings_edit_mode:
                    self.settings_edit_mode = False
                else:
                    self.parameter_mode = False
                    self.current_parameter = 0
            elif button == BUTTON_ENTER:
                if self.settings_edit_mode:
                    # Save the current value and exit edit mode
                    self.settings_edit_mode = False
                else:
                    # Enter edit mode
                    self.settings_edit_mode = True
                    self.settings_blink_state = True
                    self.settings_blink_last = current_time
                    
                    # If DEFAULT is selected, apply it immediately
                    if self.current_parameter == len(self.parameters):
                        self.reset_parameters_to_default()
                        self.settings_edit_mode = False
                        # Start the green flash effect
                        self.default_flash_state = True
                        self.default_flash_count = 2  # Two flashes
                        self.default_flash_last = current_time
        # Main menu up/down/esc/ok
        elif self.menu_active and not self.screensaver_mode:
            if button == BUTTON_UP:
                self.current_menu = (self.current_menu - 1) % len(MENU_ITEMS)
                self.last_menu_change = time.ticks_ms()
            elif button == BUTTON_DOWN:
                self.current_menu = (self.current_menu + 1) % len(MENU_ITEMS)
                self.last_menu_change = time.ticks_ms()
            elif button == BUTTON_BACK:
                self.menu_active = False
                self.parameter_mode = False
            elif button == BUTTON_ENTER:
                if MENU_ITEMS[self.current_menu].upper() == "PREVIEW":
                    self.settings_preview_mode = True
                    self.settings_preview_start = current_time
                else:
                    self.handle_menu_action()
        
        # Reset LED on release with current brightness
        scaled_color = tuple(int(c * self.parameters["Brightness"]) for c in BUTTON_COLORS[button])
        self.neokey.set_colour(button, scaled_color)
        self.neokey.show()
        self.last_press_time = current_time

    def handle_neokey(self):
        """Handle NeoKey button presses"""
        current_time = time.ticks_ms()
        if time.ticks_diff(current_time, self.last_press_time) < self.debounce_ms:
            return
        reading = self.neokey.read_btns()
        if reading != -1:
            for i in range(4):
                current_state = (reading >> i) & 1
                if current_state != self.button_states[i]:
                    if current_state:  # Button pressed
                        if i == BUTTON_UP:
                            self.button_repeat_timers['UP'] = current_time
                            self.button_repeat_states['UP'] = True
                        elif i == BUTTON_DOWN:
                            self.button_repeat_timers['DOWN'] = current_time
                            self.button_repeat_states['DOWN'] = True
                        self.handle_neokey_press(i)
                    else:  # Button released
                        if i == BUTTON_UP:
                            self.button_repeat_states['UP'] = False
                        elif i == BUTTON_DOWN:
                            self.button_repeat_states['DOWN'] = False
                    self.button_states[i] = current_state
                elif current_state:  # Button held down
                    if i == BUTTON_UP and self.button_repeat_states['UP']:
                        if time.ticks_diff(current_time, self.button_repeat_timers['UP']) > self.button_repeat_delay:
                            if time.ticks_diff(current_time, self.button_repeat_timers['UP']) % self.button_repeat_interval < 10:
                                self.handle_neokey_press(i)
                    elif i == BUTTON_DOWN and self.button_repeat_states['DOWN']:
                        if time.ticks_diff(current_time, self.button_repeat_timers['DOWN']) > self.button_repeat_delay:
                            if time.ticks_diff(current_time, self.button_repeat_timers['DOWN']) % self.button_repeat_interval < 10:
                                self.handle_neokey_press(i)

    def sync_time(self):
        if not wifi_available:
            return

        wlan = network.WLAN(network.STA_IF)
        wlan.active(True)
        wlan.config(pm=0xa11140)
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)

        max_wait = 100
        while max_wait > 0:
            if wlan.status() < 0 or wlan.status() >= 3:
                break
            max_wait -= 1
            print('waiting for connection...')
            time.sleep(0.2)
            self.update_display()

        if max_wait > 0:
            print("Connected")
            try:
                ntptime.settime()
                print("Time set")
            except OSError:
                pass

        wlan.disconnect()
        wlan.active(False)
    
    def draw_seconds_bar(self, x, y, second):
        """Draw a 4x9 bar: 1px black border, 2px wide fill. Rows 1-6 fill white for 10s segments, row 7 blinks yellow for seconds."""
        width = 4
        height = 9
        
        # Handle display inversion
        if self.parameters["Invert"]:
            border_color = self.pen_white
            fill_color = self.pen_black
            blink_color = (0, 0, 0)  # Black for blinking in inverted mode
        else:
            border_color = self.pen_black
            fill_color = self.pen_white
            blink_color = (255, 192, 0)  # Yellow for blinking in normal mode
        
        # Draw full box (border and inside)
        for dx in range(width):
            for dy in range(height):
                self.graphics.set_pen(border_color)
                self.graphics.pixel(x + dx, y + dy)
        
        # Fill progress rows (rows 1-6, y+1 to y+6)
        # Map seconds to rows: 00-09 -> row 6, 10-19 -> row 5, ..., 50-59 -> row 1
        row_map = [6, 5, 4, 3, 2, 1]
        sec_ranges = [(0,9), (10,19), (20,29), (30,39), (40,49), (50,59)]
        for idx, (start, end) in enumerate(sec_ranges):
            if second >= start:
                row = row_map[idx]
                for fill_x in [x+1, x+2]:
                    self.graphics.set_pen(fill_color)
                    self.graphics.pixel(fill_x, y + row)
        
        # Blinking row (row 7, y+7)
        for fill_x in [x+1, x+2]:
            if second % 2 == 0:
                self.graphics.set_pen(self.graphics.create_pen(*blink_color))
                self.graphics.pixel(fill_x, y + 7)
            else:
                self.graphics.set_pen(border_color)
                self.graphics.pixel(fill_x, y + 7)

    def draw_clock(self):
        year, month, day, wd, hour, minute, second, _ = self.rtc.datetime()
        
        if second != self.last_second or self.showing_date:
            # Apply time offset
            hour = (hour + int(self.parameters["TimeOffset"])) % 24
            time_through_day = (((hour * 60) + minute) * 60) + second
            percent_through_day = time_through_day / 86400
            percent_to_midday = 1.0 - ((math.cos(percent_through_day * math.pi * 2) + 1) / 2)

            # Apply parameter adjustments to colors
            hue_offset = (self.parameters["Hue"] - 0.5) * 0.4  # Scale to ±0.2 range
            saturation_multiplier = 0.5 + self.parameters["Saturation"]  # Scale to 0.5-1.5 range
            
            hue = ((MIDDAY_HUE - MIDNIGHT_HUE) * percent_to_midday) + MIDNIGHT_HUE + hue_offset
            sat = ((MIDDAY_SATURATION - MIDNIGHT_SATURATION) * percent_to_midday + MIDNIGHT_SATURATION) * saturation_multiplier
            val = ((MIDDAY_VALUE - MIDNIGHT_VALUE) * percent_to_midday) + MIDNIGHT_VALUE

            self.gradient_background(hue, sat, val,
                                  hue + HUE_OFFSET, sat, val)

            if self.showing_date:
                # Check if date display duration has elapsed
                if time.ticks_diff(time.ticks_ms(), self.date_display_start) > self.DATE_DISPLAY_DURATION:
                    self.showing_date = False
                    # Immediately draw the clock after date display ends
                    self.last_second = None  # Force redraw
                    # Draw clock below
                else:
                    # Format date as DD/MM/YY and center dynamically
                    date_str = f"{day:02d}/{month:02d}/{year%100:02d}"
                    self.graphics.set_font("bitmap8")
                    date_width = self.graphics.measure_text(date_str, 1)
                    date_x = (DISPLAY_WIDTH - date_width) // 2
                    self.outline_text(date_str, date_x, self.TEXT_Y)
                    self.last_second = second
                    return  # Only draw date this frame
            # Draw clock as usual
            days = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
            time_str = f"{hour:02d}:{minute:02d}"
            day_str = days[wd-1]
            self.graphics.set_font("bitmap8")
            time_width = self.graphics.measure_text(time_str, 1)
            bar_width = 4 + 2  # 4 pixels bar + 2 pixels space
            day_width = self.graphics.measure_text(day_str, 1)
            total_width = time_width + bar_width + day_width
            x0 = (DISPLAY_WIDTH - total_width) // 2
            y = self.TEXT_Y
            self.outline_text(time_str, x0, y)
            bar_x = x0 + time_width + 1
            bar_y = y - 1
            self.draw_seconds_bar(bar_x, bar_y, second)
            day_x = bar_x + 4 + 2
            self.outline_text(day_str, day_x, y)
            self.last_second = second
    
    def draw_menu(self):
        self.graphics.set_pen(self.pen_black)
        self.graphics.clear()
        # Use the smallest available font
        try:
            self.graphics.set_font("bitmap4")
            font_height = 4
        except:
            self.graphics.set_font("bitmap6")
            font_height = 6
        line_spacing = font_height + 2  # Add extra space to prevent overlap
        max_lines = DISPLAY_HEIGHT // line_spacing
        
        if self.parameter_mode:
            param_names = list(self.parameters.keys())
            total_items = len(param_names) + 1  # +1 for DEFAULT option
            sel = self.current_parameter
            # Calculate scroll window
            start = max(0, min(sel - max_lines // 2, total_items - max_lines))
            end = min(start + max_lines, total_items)
            y_offset = (DISPLAY_HEIGHT - (end - start) * line_spacing) // 2
            y = y_offset
            
            # Draw parameters
            for idx in range(start, min(end, len(param_names))):
                param_name = param_names[idx].upper()
                param_value = self.parameters[param_names[idx]]
                # Format value based on parameter type
                if param_name == "BRIGHTNESS":
                    value_str = f"{param_value:.2f}"
                elif param_name == "CONTRAST":
                    value_str = f"{param_value:.2f}"
                elif param_name == "SATURATION":
                    value_str = f"{param_value:.2f}"
                elif param_name == "HUE":
                    value_str = f"{param_value:.2f}"
                elif param_name == "TIMEOFFSET":
                    value_str = f"{int(param_value):+d}"  # Show with + or - sign
                elif param_name == "INVERT":
                    value_str = "ON" if param_value else "OFF"
                else:
                    value_str = f"{param_value:.2f}"
                
                # Ensure text fits on screen by truncating if necessary
                display_text = f"{param_name}:{value_str}"
                if self.graphics.measure_text(display_text, 1) > DISPLAY_WIDTH - 2:  # Leave 2px margin
                    display_text = f"{param_name[:4]}:{value_str}"
                
                # Handle selection and edit mode highlighting
                if idx == sel:
                    if self.settings_edit_mode:
                        # Blink the value in edit mode
                        current_time = time.ticks_ms()
                        if time.ticks_diff(current_time, self.settings_blink_last) > self.settings_blink_interval:
                            self.settings_blink_state = not self.settings_blink_state
                            self.settings_blink_last = current_time
                        
                        if self.settings_blink_state:
                            self.graphics.set_pen(self.pen_white)
                        else:
                            self.graphics.set_pen(self.pen_yellow)
                    else:
                        self.graphics.set_pen(self.pen_yellow)
                else:
                    self.graphics.set_pen(self.pen_white)
                
                self.graphics.text(display_text, 0, y, -1, 1)
                y += line_spacing
            
            # Draw DEFAULT option if it's in the visible range
            if sel >= len(param_names) and sel < total_items:
                if len(param_names) >= start and len(param_names) < end:
                    if sel == len(param_names):
                        current_time = time.ticks_ms()
                        # Handle default flash effect
                        if self.default_flash_count > 0:
                            if time.ticks_diff(current_time, self.default_flash_last) > self.default_flash_interval:
                                self.default_flash_state = not self.default_flash_state
                                self.default_flash_last = current_time
                                if not self.default_flash_state:
                                    self.default_flash_count -= 1
                            
                            if self.default_flash_state:
                                self.graphics.set_pen(self.pen_green)
                            else:
                                self.graphics.set_pen(self.pen_yellow)
                        elif self.settings_edit_mode:
                            # Blink DEFAULT in edit mode
                            if time.ticks_diff(current_time, self.settings_blink_last) > self.settings_blink_interval:
                                self.settings_blink_state = not self.settings_blink_state
                                self.settings_blink_last = current_time
                            
                            if self.settings_blink_state:
                                self.graphics.set_pen(self.pen_white)
                            else:
                                self.graphics.set_pen(self.pen_yellow)
                        else:
                            self.graphics.set_pen(self.pen_yellow)
                    else:
                        self.graphics.set_pen(self.pen_white)
                    self.graphics.text("DEFAULT", 0, y, -1, 1)
        else:
            total_items = len(MENU_ITEMS)
            sel = self.current_menu
            start = max(0, min(sel - max_lines // 2, total_items - max_lines))
            end = min(start + max_lines, total_items)
            y_offset = (DISPLAY_HEIGHT - (end - start) * line_spacing) // 2
            y = y_offset
            for idx in range(start, end):
                item = MENU_ITEMS[idx].upper()
                if idx == sel:
                    self.graphics.set_pen(self.pen_yellow)
                else:
                    self.graphics.set_pen(self.pen_white)
                self.graphics.text(item, 0, y, -1, 1)
                y += line_spacing
    
    def handle_encoder(self):
        if self.screensaver_mode:
            if self.encoder.get_interrupt_flag():
                now = time.ticks_ms()
                if time.ticks_diff(now, self.screensaver_last_switch) < 100:
                    self.encoder.clear_interrupt_flag()
                    return
                count = self.encoder.read()
                self.encoder.clear_interrupt_flag()
                # Cycle through screensavers
                if count > self.encoder_position:
                    self.current_screensaver = (self.current_screensaver + 1) % len(self.screensavers)
                elif count < self.encoder_position:
                    self.current_screensaver = (self.current_screensaver - 1) % len(self.screensavers)
                self.encoder_position = count
                self.screensavers[self.current_screensaver]["init"]()
                self.screensaver_last_switch = now
        else:
            if self.encoder.get_interrupt_flag():
                count = self.encoder.read()
                self.encoder.clear_interrupt_flag()
                if not self.menu_active:
                    self.menu_active = True
                    self.current_menu = 0
                    self.last_menu_change = time.ticks_ms()
                    self.encoder_position = 0  # Reset position when entering menu
                    return
                
                # Use encoder position for relative movement
                delta = count - self.encoder_position
                if delta != 0:
                    if self.parameter_mode:
                        if self.settings_edit_mode:
                            # In edit mode, use encoder to change values
                            self.handle_parameter_change(delta)
                        else:
                            # In parameter selection mode, use encoder to navigate
                            self.current_parameter = (self.current_parameter + delta) % (len(self.parameters) + 1)
                            self.last_menu_change = time.ticks_ms()
                    else:
                        # In main menu, use encoder to navigate
                        self.current_menu = (self.current_menu + delta) % len(MENU_ITEMS)
                        self.last_menu_change = time.ticks_ms()
                    self.encoder_position = count
                # Encoder LED stays white, no color cycling
    
    def handle_menu_action(self):
        action = MENU_ITEMS[self.current_menu].upper()
        if action == "SCREENSAVER":
            self.enter_screensaver_mode()
        elif action == "CLOCK":
            self.menu_active = False
            self.parameter_mode = False
        elif action == "SETTINGS":
            self.parameter_mode = True
            self.current_parameter = 0
        elif action == "PREVIEW":
            self.settings_preview_mode = True
            self.settings_preview_start = time.ticks_ms()
        else:
            print(f"Action selected: {action}")
    
    def handle_parameter_change(self, direction):
        if self.parameter_mode:
            param_names = list(self.parameters.keys())
            total_items = len(param_names) + 1  # +1 for DEFAULT option
            
            # Handle DEFAULT option
            if self.current_parameter == len(param_names):
                if direction > 0:  # Moving down from DEFAULT
                    self.current_parameter = 0
                else:  # Moving up to DEFAULT
                    self.current_parameter = len(param_names) - 1
                return
            
            param_name = param_names[self.current_parameter]
            old_value = self.parameters[param_name]
            
            # Handle different parameter types
            if param_name == "TimeOffset":
                # Time offset changes in whole hours, -12 to +12
                new_value = old_value + direction
                self.parameters[param_name] = max(-12, min(12, new_value))
            elif param_name == "Invert":
                # Toggle between True and False
                self.parameters[param_name] = not old_value
            else:
                # Other parameters change in 0.01 increments, 0.0 to 1.0
                # Round to 2 decimal places to avoid floating point errors
                new_value = round(old_value + (direction * 0.01), 2)
                self.parameters[param_name] = max(0.0, min(1.0, new_value))
            
            # If brightness parameter changed, update all LED brightnesses
            if param_name == "Brightness":
                self.update_all_led_brightness()
            
            # Format the value for display
            if param_name == "TimeOffset":
                value_str = f"{int(self.parameters[param_name]):+d}"
            elif param_name == "Invert":
                value_str = "ON" if self.parameters[param_name] else "OFF"
            else:
                value_str = f"{self.parameters[param_name]:.2f}"
            
            print(f"{param_name}: {value_str}")
    
    def check_timeout(self):
        if self.menu_active and time.ticks_diff(time.ticks_ms(), self.last_menu_change) > (MENU_TIMEOUT * 1000):
            self.menu_active = False
            self.parameter_mode = False
    
    def update_display(self):
        # Apply brightness setting
        self.galactic.set_brightness(self.parameters["Brightness"])
        self.galactic.update(self.graphics)
    
    def run(self):
        while True:
            if self.screensaver_mode:
                self.screensavers[self.current_screensaver]["draw"]()
                self.update_display()
                time.sleep(0.01)
                self.handle_encoder()
                try:
                    self.handle_neokey()
                except OSError as e:
                    print("NeoKey I2C error in main loop:", e)
                self.handle_builtin_buttons()
                continue
            
            # Handle preview mode
            if self.settings_preview_mode:
                current_time = time.ticks_ms()
                if time.ticks_diff(current_time, self.settings_preview_start) > self.settings_preview_duration:
                    self.settings_preview_mode = False
                else:
                    self.draw_clock()
                    self.update_display()
                    time.sleep(0.01)
                    continue
            
            # Handle encoder input
            self.handle_encoder()
            # Handle NeoKey input
            try:
                self.handle_neokey()
            except OSError as e:
                print("NeoKey I2C error in main loop:", e)
            # Handle built-in buttons
            self.handle_builtin_buttons()
            # Check for timeout
            self.check_timeout()
            # Draw appropriate display
            if self.menu_active:
                self.draw_menu()
            else:
                self.draw_clock()
            # Update display
            self.update_display()
            # Small delay to prevent overwhelming the system
            time.sleep(0.01)

    def from_hsv(self, h, s, v):
        """Convert HSV to RGB color values"""
        i = math.floor(h * 6.0)
        f = h * 6.0 - i
        v *= 255.0
        p = v * (1.0 - s)
        q = v * (1.0 - f * s)
        t = v * (1.0 - (1.0 - f) * s)

        i = int(i) % 6
        if i == 0:
            return int(v), int(t), int(p)
        if i == 1:
            return int(q), int(v), int(p)
        if i == 2:
            return int(p), int(v), int(t)
        if i == 3:
            return int(p), int(q), int(v)
        if i == 4:
            return int(t), int(p), int(v)
        if i == 5:
            return int(v), int(p), int(q)

    def gradient_background(self, start_hue, start_sat, start_val, end_hue, end_sat, end_val):
        """Create a gradient background using HSV colors"""
        half_width = DISPLAY_WIDTH // 2
        for x in range(0, half_width):
            hue = ((end_hue - start_hue) * (x / half_width)) + start_hue
            sat = ((end_sat - start_sat) * (x / half_width)) + start_sat
            val = ((end_val - start_val) * (x / half_width)) + start_val
            colour = self.from_hsv(hue, sat, val)
            self.graphics.set_pen(self.graphics.create_pen(int(colour[0]), int(colour[1]), int(colour[2])))
            for y in range(0, DISPLAY_HEIGHT):
                self.graphics.pixel(x, y)
                self.graphics.pixel(DISPLAY_WIDTH - x - 1, y)

        colour = self.from_hsv(end_hue, end_sat, end_val)
        self.graphics.set_pen(self.graphics.create_pen(int(colour[0]), int(colour[1]), int(colour[2])))
        for y in range(0, DISPLAY_HEIGHT):
            self.graphics.pixel(half_width, y)

    def outline_text(self, text, x, y):
        """Draw text with an outline for better visibility"""
        # Calculate contrast adjustment
        contrast = self.parameters["Contrast"]
        # Scale contrast from 0.0-1.0 to 0.5-1.5 range
        contrast_multiplier = 0.5 + contrast
        
        # Handle display inversion
        if self.parameters["Invert"]:
            # Swap black and white for inverted display
            outline_pen = self.graphics.create_pen(255, 255, 255)  # White outline
            text_pen = self.graphics.create_pen(0, 0, 0)  # Black text
        else:
            # Normal display
            outline_pen = self.pen_black
            text_pen = self.graphics.create_pen(
                int(255 * contrast_multiplier),
                int(255 * contrast_multiplier),
                int(255 * contrast_multiplier)
            )
        
        # Draw outline
        self.graphics.set_pen(outline_pen)
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx != 0 or dy != 0:  # Skip the center position
                    self.graphics.text(text, x + dx, y + dy, -1, 1)
        
        # Draw text
        self.graphics.set_pen(text_pen)
        self.graphics.text(text, x, y, -1, 1)

    # Placeholder for future encoder gradient
    def encoder_gradient(self, value):
        """Return (r, g, b) for a value 0-100, e.g. red to green."""
        # Example: linear gradient from red (0) to green (100)
        r = int(255 * (1 - value / 100))
        g = int(255 * (value / 100))
        b = 0
        return (r, g, b)

    def enter_screensaver_mode(self):
        self.screensaver_mode = True
        self.current_screensaver = random.randint(0, len(self.screensavers) - 1)
        # Set up graphics for the screensaver modules BEFORE calling init
        supercomputer.graphics = self.graphics
        rainbow.graphics = self.graphics
        fire.graphics = self.graphics
        starfield.graphics = self.graphics
        self.screensavers[self.current_screensaver]["init"]()
        time.sleep(0.05)  # Short delay to let hardware settle after switching

    def update_all_led_brightness(self):
        """Update brightness of all LEDs based on the brightness parameter"""
        brightness = self.parameters["Brightness"]
        
        # Update NeoKey button colors
        for i, color in enumerate(BUTTON_COLORS):
            # Scale the original color by the brightness parameter
            scaled_color = tuple(int(c * brightness) for c in color)
            self.neokey.set_colour(i, scaled_color)
        self.neokey.show()
        
        # Update encoder LED brightness
        self.encoder.set_brightness(brightness)

    def reset_parameters_to_default(self):
        """Reset all parameters to their default values"""
        self.parameters = self.default_parameters.copy()
        self.update_all_led_brightness()  # Update LED brightnesses
        self.last_second = None  # Force redraw

# Create and run the display system
display_system = DisplaySystem()
display_system.run() 