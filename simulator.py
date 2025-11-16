import random
import logging
from enum import Enum
import time
import math
import sys
import tty
import termios
import select
import shutil
import threading


class Beaufort_scale(Enum):
    """
        Information used in this enum are form this webpage: https://en.wikipedia.org/wiki/Beaufort_scale.
        Values are the speed of the wind in [m/s].
    """
    NO_WIND = 0.0
    CALM = 0.2
    LIGHT_AIR = 1.5
    LIGHT_BREEZE = 3.3
    GENTLE_BREEZE = 5.4
    MODERATE_BREEZE = 7.9
    FRESH_BREEZE = 10.7
    STRONG_BREEZE = 13.8
    MODERATE_GALE = 17.1
    GALE = 20.7
    STRONG_GALE = 24.4
    STORM = 28.4
    VIOLENT_STORM = 32.6
    HURRICANE_FORCE = 32.7

class Simulation_time_steps(Enum):
    VERY_SLOW = 1
    SLOW = 0.6
    NORMAL = 0.3
    FAST = 0.1
    VERY_FAST = 0.01

class Colors(Enum):
    """
        https://en.wikipedia.org/wiki/Escape_character
        \x1b - starts escape sequence

    """
    BLACK_FG = "\x1b[30m"
    RED_FG = "\x1b[31m"
    GREEN_FG = "\x1b[32m"
    YELLOW_FG = "\x1b[33m"
    BLUE_FG = "\x1b[34m"
    MAGENTA_FG = "\x1b[35m"
    CYAN_FG = "\x1b[36m"
    WHITE_FG = "\x1b[37m"
    BLACK_BG = "\x1b[40m"
    RED_BG = "\x1b[41m"
    GREEN_BG = "\x1b[42m"
    YELLOW_BG = "\x1b[43m"
    BLUE_BG = "\x1b[44m"
    MAGNETA_BG = "\x1b[45m"
    CYAN_BG = "\x1b[46m"
    WHITE_BG = "\x1b[47m"
    RESET = "\x1b[0m"


class Action:
    def __init__(self, roll_angle: float = 0, new_angular_velocity: float = 0.0):
        self._roll_angle = roll_angle
        self._angular_velocity = new_angular_velocity

    
class Pilot:
    def __init__(self, correction_rate: float = 1):
        """
            correction_rate - maximum possible angle to change in one simulation step 
        """
        self.correction_rate = correction_rate
        self.left_arrow_time_held = 0.0
        self.right_arrow_time_held = 0.0
        self._stop = False
        self._thread = threading.Thread(target=self._reader)
        self._thread.daemon = True
        self.start = time.time()
    
    def start_thread(self) -> None:
        self._thread.start()

    def _reader(self) -> None:
        while not self._stop:
            ch = sys.stdin.read(1)
            if ch == "\x1b":
                if sys.stdin.read(1) == "[":
                    arrow = sys.stdin.read(1)
                    if arrow == "D":
                        self.left_arrow_time_held += time.time() - self.start
                        self.start = time.time()
                    elif arrow == "C":
                        self.right_arrow_time_held += time.time() - self.start
                        self.start = time.time()

    
    def get_pilot_action(self) -> Action:
        net_time = self.right_arrow_time_held - self.left_arrow_time_held


        self.left_arrow_time_held = 0.0
        self.right_arrow_time_held = 0.0

        roll_angle = self.correction_rate * net_time
        self.start = time.time()

        return Action(roll_angle, 0.0)

    
class Plane:
    """
        Wing area information: https://en.wikipedia.org/wiki/Wing_loading
        Plane information:  https://en.wikipedia.org/wiki/Boeing_757 
        Heavily simplified moment of inertia of the plane: https://en.wikipedia.org/wiki/List_of_moments_of_inertia
        ASCII escape codes: https://en.wikipedia.org/wiki/ANSI_escape_code
    """
    def __init__(self,angular_velocity: float = 0, innitial_orientation: float = 0.0, wing_area: float = 185, wing_length: float = 19, total_mass: float = 60000) -> None:
        self._current_orientation = innitial_orientation
        self._wing_area = wing_area
        self._wing_length = wing_length
        self._moment_of_inertia = (1/12)*total_mass*pow(wing_length*2, 2)
        self._angular_velocity = angular_velocity
        self.flight_recorder = logging.getLogger(__name__)
        logging.basicConfig(filename="flight_recorder.log", level=logging.INFO)

    def get_moment_of_inertia(self) -> float:
        return self._moment_of_inertia
    
    def get_wing_area(self) -> float:
        return self._wing_area
    
    def get_wing_length(self) -> float:
        return self._wing_length
    
    def get_current_orientation(self) -> float:
        return self._current_orientation
    
    def print_current_orientation(self) -> None:
        columns = shutil.get_terminal_size().columns
        if abs(self.get_current_orientation()) < 5:
            print(f"{Colors.GREEN_BG.value}", end="")
        elif abs(self.get_current_orientation()) < 15:
            print(f"{Colors.YELLOW_BG.value}", end="")
        else:
            print(f"{Colors.RED_BG.value}", end="")
        print("\r"+f"Orientation: {self.get_current_orientation():6.2f}°".center(columns), end=f"{Colors.RESET.value}", flush=True)


    def apply_pilot_action(self, action: Action) -> None:
        self.log_pilot_action_to_flight_recorder(action)
        self._current_orientation += action._roll_angle
        self._angular_velocity = action._angular_velocity

    def apply_wind_action(self, action: Action) -> None:
        self._current_orientation += action._roll_angle
        self._angular_velocity = action._angular_velocity

    def log_pilot_action_to_flight_recorder(self, action: Action) -> None:
        self.flight_recorder.info(f"Orientation of the plane: {self.get_current_orientation()} | Pilot applied: roll angle = {action._roll_angle}")


class Environment:
    """
        Drag force of the wind is calculated using formula: Fd = 1/2*pv^2*Cd*A based on this webpage: https://en.wikipedia.org/wiki/Drag_(physics).
        Drag coefficient source: https://en.wikipedia.org/wiki/Drag_coefficient
        Notation:
        p - density of the fluid. Pure, dry air has a density of 1.293 kg m^3 at a temperature of 273 K and a pressure of 101.325 kPa.
        v - the speed of the object relative to the fluid.
        Cd - is the drag coefficient - a dimensionless number.
        A -  the cross sectional area.
    """
    def __init__(self, mean_wind_speed: Beaufort_scale = Beaufort_scale.NO_WIND, standard_deviation_of_wind_speed: Beaufort_scale = Beaufort_scale.CALM, air_density: float = 1.293) -> None:
        self._mean_wind_speed = mean_wind_speed
        self._standard_deviation_of_wind_speed = standard_deviation_of_wind_speed
        self._mean_wind_direction = 0
        self._standard_deviation_wind_direction = 360
        self._p = air_density
        self._Cd = 0.04

    def get_wind_speed(self) -> float:
        return abs(random.gauss(self._mean_wind_speed.value, 2*self._standard_deviation_of_wind_speed.value))
    
    def get_wind_direction(self)-> float:
        return abs(random.gauss(self._mean_wind_direction, 2*self._standard_deviation_wind_direction))
    
    def get_wind_force(self, plane: Plane) -> float:
        return 0.5*self._p*pow(self.get_wind_speed(), 2)*self._Cd*plane.get_wing_area()
    
    def get_wind_action(self, plane: Plane, time_step: float) -> Action:
        moment = self.get_wind_force(plane) * math.sin(self.get_wind_direction() - plane.get_current_orientation()) * plane.get_wing_length()
        moment_of_inertia = plane.get_moment_of_inertia()
        angular_acceleration = moment / moment_of_inertia
        angular_velocity = plane._angular_velocity + angular_acceleration*time_step
        correction_coefficient = 2000
        return Action(roll_angle=angular_velocity*time_step*correction_coefficient)
    
class Simulation:
    """
        Unicode for arrows: https://en.wikipedia.org/wiki/Arrow_(symbol)
    """
    def __init__(self,simulation_time_step: Simulation_time_steps = Simulation_time_steps.NORMAL, pilot: Pilot = Pilot(), plane: Plane = Plane(), env: Environment = Environment()):
        self.pilot = pilot
        self.plane = plane
        self.env = env
        self._simulation_time_step = simulation_time_step.value

    def wait_for_starting(self) -> None:
        file_descriptor = sys.stdin.fileno()
        old_settings = termios.tcgetattr(file_descriptor)

        tty.setcbreak(file_descriptor)

        try:
            while True:
                if select.select([sys.stdin], [], [], 0)[0]:
                    character = sys.stdin.read(1)
                    if character in ('\n', '\r'):
                        break
        finally:
                termios.tcsetattr(file_descriptor, termios.TCSADRAIN, old_settings)
    
    def start(self) -> None:
        columns = shutil.get_terminal_size().columns
        text = "| Flight Simulator |"
        print(f"{Colors.CYAN_BG.value}{text:=^{columns}}")
        print("\r"+"Welcome in the flight simulator. Use \u2190 \u2192 to stear the plane. Press \u21B5ENTER to start.".center(columns), end="", flush=True)
        self.wait_for_starting()
        for i in reversed(range(5)):
            print("\r"+f"Simulation starts in {i}".center(columns), end="", flush=True)
            time.sleep(1)
        _start_time = time.time()
        _simulation_duration = 0
        old_settings = termios.tcgetattr(sys.stdin)
        tty.setcbreak(sys.stdin)
        self.pilot.start_thread()
        while True:
            try:
                self.plane.print_current_orientation()
                env_action = self.env.get_wind_action(self.plane, self._simulation_time_step)
                self.plane.apply_wind_action(env_action)
                pilot_action = self.pilot.get_pilot_action()
                self.plane.apply_pilot_action(pilot_action)
                time.sleep(self._simulation_time_step)
            except KeyboardInterrupt:
                _simulation_duration = time.time() - _start_time
                termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
                break
        print(f"{Colors.CYAN_BG.value}\r"+"Simulation was ended by the user.".center(columns))
        print(f"Simulation time: {_simulation_duration:.2f} s".center(columns))
        print("Flight report logged to flight_recorder.log".center(columns), end=f"{Colors.RESET.value}\n")
    


if __name__=="__main__":
    sim = Simulation(env=Environment(standard_deviation_of_wind_speed=Beaufort_scale.MODERATE_BREEZE))
    sim.start()
