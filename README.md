# Terminal_Flight_Simulator

## Overview

This project implements a terminal-based real-time flight roll-stability simulator. It models the interaction between an aircraft's orientation, pilot control inputs, and stochastic wind disturbances using simplified but physically motivated equations. The simulation uses ANSI escape sequences to render colored, dynamic terminal output and captures pilot input asynchronously through raw keyboard reading.

---

The simulation incorporates several theoretical components:

- Rigid body rotational dynamics to approximate roll-axis motion.
- Wind drag and moment generation computed from the drag equation.
- Moment of inertia approximation for an aircraft.
- Randomized environmental modeling using Gaussian distributions for wind speed and direction.
- Asynchronous pilot input handling through a non-blocking input thread.
- Event logging to a flight recorder log file.

---

The code is structured in modular classes representing the aircraft, environment, pilot, and simulation engine, each encapsulating relevant data and behavior. Built-in Python libraries—such as random, math, threading, logging, and low-level input modules (sys, tty, termios, select)—are used to achieve deterministic updates, randomness, logging, and non-blocking keyboard input.

---

## Features

- Real-time aircraft roll simulation with configurable update rates.
- Stochastic wind model based on Gaussian noise applied to the Beaufort scale.
- Simplified aerodynamic drag calculation generating roll moments.
- Asynchronous keyboard input using non-blocking raw terminal mode.
- ANSI color-coded orientation feedback.
- Flight recorder logging to `flight_recorder.log`.

---

## Code Structure

### `Beaufort_scale`
Enumeration defining mean wind speeds in meters per second. Used as parameters for wind speed and variability.

### `Simulation_time_steps`
Enumeration defining discrete simulation time steps corresponding to different update speeds.

### `Colors`
Enumeration of ANSI escape sequences used for colored terminal output.

### `Action`
Data container representing a roll angle change and angular velocity update applied either by the pilot or the environment.

### `Pilot`
Handles user input asynchronously by running a dedicated thread that monitors left and right arrow key presses. Converts accumulated keypress time into correction roll angles.

### `Plane`
Maintains aircraft state including roll orientation, angular velocity, wing geometry, and moment of inertia (computed using a simplified rigid-body formula). Applies both pilot and wind actions and logs pilot actions through the standard `logging` module.

### `Environment`
Generates wind speed and direction using Gaussian distributions. Computes drag force using the standard drag equation:

$$
F = \frac{1}{2} \rho v^{2} C_{d} A
$$

The resulting aerodynamic moment is used to compute angular acceleration and roll action applied to the plane.

### `Simulation`
Controls the simulation loop, terminal rendering, startup procedure, and termination on user interruption. Integrates pilot and wind actions at fixed time steps.

---

## Theoretical Background

- **Drag Equation**: Used to compute the wind force exerted on the wing surface.
- **Angular Dynamics**: Angular acceleration is calculated as torque divided by moment of inertia.
- **Gaussian Wind Model**: Uses the standard normal distribution from the `random` module to represent natural variability in wind.
- **Rigid Body Approximation**: The aircraft’s moment of inertia around the roll axis is estimated using a simplified formula for a uniform beam.

---

## Dependencies

This project uses only Python built-in libraries:

- `random` for Gaussian wind modeling
- `logging` for flight recorder output
- `math` for trigonometric and mathematical operations
- `threading` for asynchronous input handling
- `sys`, `tty`, `termios`, `select` for raw terminal keyboard input
- `shutil` for terminal size retrieval
- `time` for simulation timing

---


## Running the Simulation

1. Ensure the script is executed in a Unix-like terminal (Linux or macOS) that supports raw terminal mode and ANSI colors.
2. Run the script: python3 simulator.py
3. Press `ENTER` to begin.
4. Use the left and right arrow keys to apply corrective roll input.
5. Press `CTRL+C` to end the simulation.

Upon completion, the terminal will report the simulation duration and cause of simulation ending.

## Notes

- The simulator focuses solely on roll-axis dynamics and does not attempt to model full 3D flight physics.
- Terminal input handling relies on low-level system calls and may not work on Windows terminals without additional compatibility layers.
