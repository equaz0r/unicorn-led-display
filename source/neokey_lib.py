from machine import Pin, I2C
from time import sleep

# Constants
NEOKEY_ADDR = 0x30  # Default I2C address for NeoKey
PINS_BREAKOUT_GARDEN = {"sda": 4, "scl": 5}

# Seesaw chip registers
SEESAW_STATUS_BASE = 0x00
SEESAW_GPIO_BASE = 0x01
SEESAW_NEOPIXEL_BASE = 0x0E

SEESAW_GPIO_DIRSET_BULK = 0x02
SEESAW_GPIO_DIRCLR_BULK = 0x03
SEESAW_GPIO_BULK = 0x04
SEESAW_GPIO_BULK_SET = 0x05
SEESAW_GPIO_BULK_CLR = 0x06
SEESAW_GPIO_BULK_TOGGLE = 0x07
SEESAW_GPIO_INTENSET = 0x08
SEESAW_GPIO_INTENCLR = 0x09
SEESAW_GPIO_INTFLAG = 0x0A
SEESAW_GPIO_PULLENSET = 0x0B
SEESAW_GPIO_PULLENCLR = 0x0C

SEESAW_STATUS_HW_ID = 0x01
SEESAW_STATUS_VERSION = 0x02
SEESAW_STATUS_OPTIONS = 0x03
SEESAW_STATUS_TEMP = 0x04
SEESAW_STATUS_SWRST = 0x7F

# NeoPixel registers
SEESAW_NEOPIXEL_PIN = 0x01
SEESAW_NEOPIXEL_SPEED = 0x02
SEESAW_NEOPIXEL_BUF_LENGTH = 0x03
SEESAW_NEOPIXEL_BUF = 0x04
SEESAW_NEOPIXEL_SHOW = 0x05

class NeoKey:    
    def __init__(self, i2c=None, sda_pin=4, scl_pin=5):
        """Initialize NeoKey with optional I2C bus or pins"""
        if i2c is None:
            self.i2c = I2C(0, sda=Pin(sda_pin), scl=Pin(scl_pin))
        else:
            self.i2c = i2c
            
        # Initialize brightness to 100%
        self._brightness = 1.0
        
        # reset
        self.sw_reset()
        sleep(0.01)
        # check chip id
        chip = self.get_chip_id()
        if chip != 85:
            raise RuntimeError("Could not find the chip ID that was expected(85). Found: " + str(chip))
        # set gpio pins 4 - 7 and interrupt enable for now
        gpio = [0, 0, 0, 0b11110000]        
        self.write_neokey(SEESAW_GPIO_BASE, [SEESAW_GPIO_DIRCLR_BULK] + gpio)
        self.write_neokey(SEESAW_GPIO_BASE, [SEESAW_GPIO_PULLENSET] + gpio)
        self.write_neokey(SEESAW_GPIO_BASE, [SEESAW_GPIO_BULK_SET] + gpio)
        sleep(0.01)
        self.write_neokey(SEESAW_GPIO_BASE, [SEESAW_GPIO_INTENSET] + gpio)
        # set neopixel details
        self.write_neokey(SEESAW_NEOPIXEL_BASE, [SEESAW_NEOPIXEL_PIN, 3])
        self.write_neokey(SEESAW_NEOPIXEL_BASE, [SEESAW_NEOPIXEL_BUF_LENGTH, 0, 12])        
        self.neo_buffer = [
            SEESAW_NEOPIXEL_BUF, 0, 0,
            0, 0, 0,
            0, 0, 0,
            0, 0, 0,
            0, 0, 0
            ]
        self.show()
    
    @property
    def brightness(self):
        """Get the current brightness level (0.0 to 1.0)"""
        return self._brightness
    
    @brightness.setter
    def brightness(self, value):
        """Set the brightness level (0.0 to 1.0)"""
        if not 0.0 <= value <= 1.0:
            raise ValueError("Brightness must be between 0.0 and 1.0")
        self._brightness = value
        # Update all LEDs with new brightness
        self.show()
             
    def write_neokey(self, base, lstbytes):
        """Write to a register"""
        self.i2c.writeto(NEOKEY_ADDR, bytes([base] + lstbytes))
    
    def read_neokey(self, n):
        """Read from a register"""
        return self.i2c.readfrom(NEOKEY_ADDR, n)
    
    def sw_reset(self):
        """Software reset the chip"""
        self.write_neokey(SEESAW_STATUS_BASE, [SEESAW_STATUS_SWRST, 0xFF])
    
    def get_chip_id(self):
        """Get the chip ID"""
        self.write_neokey(SEESAW_STATUS_BASE, [SEESAW_STATUS_HW_ID])
        sleep(0.001)
        return self.read_neokey(1)[0]
    
    def set_colour(self, p, rgb):
        """Set a single LED color (RGB format) with brightness adjustment"""
        r, g, b = rgb
        # Apply brightness
        r = int(r * self._brightness)
        g = int(g * self._brightness)
        b = int(b * self._brightness)
        # neokey pixels are GRB
        self.neo_buffer[p * 3 + 3] = g
        self.neo_buffer[p * 3 + 4] = r
        self.neo_buffer[p * 3 + 5] = b
    
    def show(self):
        """Update the LEDs"""
        self.write_neokey(SEESAW_NEOPIXEL_BASE, self.neo_buffer)
        self.write_neokey(SEESAW_NEOPIXEL_BASE, [SEESAW_NEOPIXEL_SHOW])
    
    def read_keystates(self):
        """Read all button states"""
        self.write_neokey(SEESAW_GPIO_BASE, [SEESAW_GPIO_BULK])
        sleep(0.001)
        keys = self.read_neokey(4)
        pattern = keys[3] ^ 255
        return pattern >> 4
    
    def read_btns(self):
        """Check for button changes, returns -1 if no change"""
        self.write_neokey(SEESAW_GPIO_BASE, [SEESAW_GPIO_INTFLAG])
        sleep(0.001)
        ints = self.read_neokey(4)
        ints = ints[3] >> 4
        if ints != 0:
            self.write_neokey(SEESAW_GPIO_BASE, [SEESAW_GPIO_BULK])
            sleep(0.001)
            keys = self.read_neokey(4)
            pattern = keys[3] ^ 255
            return pattern >> 4
        else:
            return -1
    
    def set_all_colors(self, rgb):
        """Set all LEDs to the same color"""
        for i in range(4):
            self.set_colour(i, rgb)
        self.show()
    
    def turn_all_off(self):
        """Turn all LEDs off"""
        self.set_all_colors((0, 0, 0))
    
    def run_test_sequence(self):
        """Run a test sequence to verify all LEDs and buttons work"""
        print("\nStarting test sequence...")
        
        # Turn all LEDs off
        print("Step 1: Turning all LEDs off")
        self.turn_all_off()
        sleep(1)
        
        # Light up buttons in sequence with different colors
        colors = [
            ("green", (0, 255, 0)),
            ("red", (255, 0, 0)),
            ("blue", (0, 0, 255)),
            ("yellow", (255, 255, 0))
        ]
        
        for color_name, rgb in colors:
            print(f"\nLighting up buttons in sequence with {color_name}")
            for i in range(4):
                print(f"Lighting button {i+1} {color_name}")
                self.set_colour(i, rgb)
                self.show()
                sleep(0.5)
            sleep(1)
        
        # Turn all LEDs off
        print("\nTurning all LEDs off")
        self.turn_all_off()
        sleep(1)
        
        print("\nTest sequence complete")
        print("Press buttons to test them")
        print("Press Ctrl+C to exit")
        
        # Monitor buttons
        last_states = [False] * 4
        while True:
            reading = self.read_btns()
            if reading != -1:
                for i in range(4):
                    current_state = (reading >> i) & 1
                    if current_state != last_states[i]:
                        if current_state:
                            print(f"Button {i+1} pressed")
                        else:
                            print(f"Button {i+1} released")
                    last_states[i] = current_state

def create_neokey(sda_pin=4, scl_pin=5):
    """Helper function to create a NeoKey instance"""
    return NeoKey(sda_pin=sda_pin, scl_pin=scl_pin)

# Example usage:
if __name__ == "__main__":
    try:
        # Create NeoKey instance
        nkey = create_neokey()
        
        # Set brightness to 50%
        nkey.brightness = 0.5
        
        # Run test sequence
        nkey.run_test_sequence()
        
    except KeyboardInterrupt:
        print("\nTest ended")
    except Exception as e:
        print(f"Fatal error: {e}") 