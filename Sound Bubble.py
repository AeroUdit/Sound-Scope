
"""
TWO-SPEAKER PHASE INTERFERENCE EXPERIMENT
Creative A100 - MF0380

Features:
1. Select 0 or 180 degree phase difference.
2. Adjust frequency.
3. Adjust playback duration.
4. Adjust assumed air temperature.
5. Display wavelength and frequency.
6. Display three waveform graphs.
7. Keep graphs visible during playback.

Required libraries:
numpy, sounddevice, matplotlib
"""

import tkinter as tk
from tkinter import ttk, messagebox

import numpy as np
import sounddevice as sd

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# ============================================================
# DEFAULT SETTINGS
# ============================================================

AMPLITUDE = 0.05
FADE_SECONDS = 0.02

DEFAULT_FREQUENCY = 500.0
DEFAULT_DURATION = 10.0
DEFAULT_TEMPERATURE = 20.0


# ============================================================
# MAIN APPLICATION
# ============================================================

class PhaseExperimentApp:

    def __init__(self, root):

        self.root = root

        self.root.title(
            "Two-Speaker Phase Interference Experiment"
        )

        self.root.geometry("1050x850")
        self.root.minsize(800, 650)

        self.playback_active = False

        self.sample_rate = None
        self.output_device = None
        self.output_device_name = "Default output"

        self._build_controls()
        self._build_graph()
        self._set_default_audio_device()

        self.update_graph(show_error=False)

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close_app
        )

    # ========================================================
    # USER CONTROLS
    # ========================================================

    def _build_controls(self):

        settings = ttk.LabelFrame(
            self.root,
            text="Experiment settings",
            padding=10
        )

        settings.pack(
            side=tk.TOP,
            fill=tk.X,
            padx=10,
            pady=10
        )

        # FREQUENCY

        ttk.Label(
            settings,
            text="Frequency (Hz):"
        ).grid(row=0, column=0, padx=5, pady=5)

        self.frequency_entry = ttk.Entry(
            settings,
            width=12
        )

        self.frequency_entry.insert(
            0,
            str(DEFAULT_FREQUENCY)
        )

        self.frequency_entry.grid(
            row=0, column=1, padx=5, pady=5
        )

        # DURATION

        ttk.Label(
            settings,
            text="Duration (seconds):"
        ).grid(row=0, column=2, padx=5, pady=5)

        self.duration_entry = ttk.Entry(
            settings,
            width=12
        )

        self.duration_entry.insert(
            0,
            str(DEFAULT_DURATION)
        )

        self.duration_entry.grid(
            row=0, column=3, padx=5, pady=5
        )

        # TEMPERATURE

        ttk.Label(
            settings,
            text="Air temperature (°C):"
        ).grid(row=0, column=4, padx=5, pady=5)

        self.temperature_entry = ttk.Entry(
            settings,
            width=10
        )

        self.temperature_entry.insert(
            0,
            str(DEFAULT_TEMPERATURE)
        )

        self.temperature_entry.grid(
            row=0, column=5, padx=5, pady=5
        )

        # PHASE SELECTION

        ttk.Label(
            settings,
            text="Phase difference:"
        ).grid(row=1, column=0, padx=5, pady=5)

        self.phase_var = tk.IntVar(value=0)

        ttk.Radiobutton(
            settings,
            text="0° (in phase)",
            variable=self.phase_var,
            value=0,
            command=self.update_graph
        ).grid(row=1, column=1, padx=5)

        ttk.Radiobutton(
            settings,
            text="180° (inverted)",
            variable=self.phase_var,
            value=180,
            command=self.update_graph
        ).grid(row=1, column=2, padx=5)

        # UPDATE GRAPH BUTTON

        self.update_button = ttk.Button(
            settings,
            text="Update graph",
            command=self.update_graph
        )

        self.update_button.grid(
            row=1, column=3, padx=5, pady=5
        )

        # PLAY BUTTON

        self.play_button = ttk.Button(
            settings,
            text="Play selected experiment",
            command=self.play_experiment
        )

        self.play_button.grid(
            row=1,
            column=4,
            columnspan=2,
            padx=5,
            pady=5,
            sticky="ew"
        )

        # ACOUSTIC INFORMATION

        self.info_label = ttk.Label(
            settings,
            text="",
            justify=tk.LEFT
        )

        self.info_label.grid(
            row=2,
            column=0,
            columnspan=6,
            sticky="w",
            padx=5,
            pady=8
        )

        # STATUS

        self.status_label = ttk.Label(
            self.root,
            text="Ready. Set a low listening volume before playback.",
            anchor="w"
        )

        self.status_label.pack(
            side=tk.TOP,
            fill=tk.X,
            padx=14,
            pady=5
        )

    # ========================================================
    # GRAPH CONFIGURATION
    # ========================================================

    def _build_graph(self):

        graph_frame = ttk.Frame(self.root)

        graph_frame.pack(
            side=tk.TOP,
            fill=tk.BOTH,
            expand=True,
            padx=10,
            pady=5
        )

        self.figure = Figure(
            figsize=(9, 6),
            dpi=100,
            constrained_layout=True
        )

        self.ax_left = self.figure.add_subplot(3, 1, 1)

        self.ax_right = self.figure.add_subplot(
            3, 1, 2,
            sharex=self.ax_left
        )

        self.ax_sum = self.figure.add_subplot(
            3, 1, 3,
            sharex=self.ax_left
        )

        self.canvas = FigureCanvasTkAgg(
            self.figure,
            master=graph_frame
        )

        self.canvas.get_tk_widget().pack(
            fill=tk.BOTH,
            expand=True
        )

    # ========================================================
    # AUDIO DEVICE CONFIGURATION
    # ========================================================

    def _set_default_audio_device(self):

        try:

            self.output_device = sd.default.device[1]

            if (
                self.output_device is None
                or self.output_device < 0
            ):

                self.output_device = None

            info = sd.query_devices(
                self.output_device,
                "output"
            )

            self.output_device_name = info["name"]

            if int(info["max_output_channels"]) < 2:

                raise RuntimeError(
                    "The default output device does not provide "
                    "two output channels."
                )

            self.sample_rate = int(
                round(info["default_samplerate"])
            )

            sd.check_output_settings(
                device=self.output_device,
                channels=2,
                samplerate=self.sample_rate,
                dtype="float32"
            )

        except Exception as exc:

            self.sample_rate = None

            messagebox.showerror(
                "Stereo audio output not available",

                "Could not prepare a two-channel audio output.\n\n"

                f"Details: {exc}\n\n"

                "In Windows, select Speakers (Realtek Audio) "
                "as the default output device, then restart "
                "this program."
            )

    # ========================================================
    # READ AND VALIDATE SETTINGS
    # ========================================================

    def _read_settings(self):

        try:

            frequency = float(
                self.frequency_entry.get()
            )

            duration = float(
                self.duration_entry.get()
            )

            temperature = float(
                self.temperature_entry.get()
            )

        except ValueError:

            raise ValueError(
                "Frequency, duration and temperature "
                "must be valid numbers."
            )

        if not 20.0 <= frequency <= 10000.0:

            raise ValueError(
                "Frequency must be between "
                "20 and 10,000 Hz."
            )

        if not 0.2 <= duration <= 60.0:

            raise ValueError(
                "Duration must be between "
                "0.2 and 60 seconds."
            )

        if not -20.0 <= temperature <= 50.0:

            raise ValueError(
                "Air temperature must be between "
                "-20 and 50 °C."
            )

        phase_degrees = int(
            self.phase_var.get()
        )

        return (
            frequency,
            duration,
            temperature,
            phase_degrees
        )

    # ========================================================
    # UPDATE GRAPHS AND WAVELENGTH
    # ========================================================

    def update_graph(self, show_error=True):

        try:

            (
                frequency,
                duration,
                temperature,
                phase_degrees

            ) = self._read_settings()

        except ValueError as exc:

            if show_error:

                messagebox.showerror(
                    "Invalid experiment settings",
                    str(exc)
                )

            return False

        # SPEED OF SOUND

        speed_of_sound = (
            331.3 + 0.606 * temperature
        )

        # WAVELENGTH

        wavelength = (
            speed_of_sound / frequency
        )

        # CONVERT PHASE TO RADIANS

        phase_radians = np.deg2rad(
            phase_degrees
        )

        # SHOW TEN PERIODS, MAXIMUM 20 MS

        plot_duration = min(
            10.0 / frequency,
            0.020
        )

        plot_time = np.linspace(
            0.0,
            plot_duration,
            2000,
            endpoint=False
        )

        # LEFT SPEAKER WAVE

        left_wave = np.sin(
            2.0 * np.pi * frequency * plot_time
        )

        # RIGHT SPEAKER WAVE

        right_wave = np.sin(
            2.0 * np.pi * frequency * plot_time
            + phase_radians
        )

        # THEORETICAL PRESSURE AT MIDPOINT

        midpoint_sum = (
            left_wave + right_wave
        )

        time_ms = plot_time * 1000.0

        # CLEAR PREVIOUS GRAPHS

        self.ax_left.clear()
        self.ax_right.clear()
        self.ax_sum.clear()

        # GRAPH 1: LEFT SPEAKER

        self.ax_left.plot(
            time_ms,
            left_wave
        )

        self.ax_left.set_title(
            "Left speaker waveform"
        )

        self.ax_left.set_ylabel(
            "Relative amplitude"
        )

        self.ax_left.set_ylim(
            -1.15,
            1.15
        )

        self.ax_left.grid(
            True,
            alpha=0.3
        )

        # GRAPH 2: RIGHT SPEAKER

        self.ax_right.plot(
            time_ms,
            right_wave
        )

        self.ax_right.set_title(
            f"Right speaker waveform "
            f"({phase_degrees}° relative phase)"
        )

        self.ax_right.set_ylabel(
            "Relative amplitude"
        )

        self.ax_right.set_ylim(
            -1.15,
            1.15
        )

        self.ax_right.grid(
            True,
            alpha=0.3
        )

        # GRAPH 3: COMBINED PRESSURE

        self.ax_sum.plot(
            time_ms,
            midpoint_sum
        )

        self.ax_sum.set_title(
            "Ideal combined pressure at the exact midpoint"
        )

        self.ax_sum.set_xlabel(
            "Time (milliseconds)"
        )

        self.ax_sum.set_ylabel(
            "Relative pressure"
        )

        self.ax_sum.set_ylim(
            -2.15,
            2.15
        )

        self.ax_sum.grid(
            True,
            alpha=0.3
        )

        # GRAPH TITLE

        self.figure.suptitle(

            f"{frequency:g} Hz | "
            f"Wavelength: {wavelength:.4f} m "
            f"({wavelength * 100:.2f} cm) | "
            f"Phase: {phase_degrees}° | "
            f"Playback duration: {duration:g} s",

            fontsize=11
        )

        # DISPLAY CALCULATED PROPERTIES

        self.info_label.config(

            text=(

                f"Speed of sound (estimated): "
                f"{speed_of_sound:.2f} m/s     "

                f"Wavelength: "
                f"{wavelength:.4f} m "
                f"({wavelength * 100:.2f} cm)     "

                f"Playback duration: {duration:g} s     "

                f"Audio sample rate: "
                f"{self.sample_rate if self.sample_rate else 'unavailable'} Hz     "

                f"Output: {self.output_device_name}"
            )
        )

        self.canvas.draw_idle()

        return True

    # ========================================================
    # PLAY SELECTED EXPERIMENT
    # ========================================================

    def play_experiment(self):

        if self.playback_active:

            return

        if not self.update_graph(
            show_error=True
        ):

            return

        if self.sample_rate is None:

            messagebox.showerror(
                "Audio output unavailable",

                "A stereo audio output could not be prepared. "
                "Set Speakers (Realtek Audio) as the Windows "
                "default output and restart the program."
            )

            return

        (
            frequency,
            duration,
            _temperature,
            phase_degrees

        ) = self._read_settings()

        # CREATE TIME ARRAY

        number_of_samples = int(
            round(duration * self.sample_rate)
        )

        time_values = (
            np.arange(number_of_samples, dtype=np.float64)
            / self.sample_rate
        )

        phase_radians = np.deg2rad(
            phase_degrees
        )

        # LEFT AUDIO SIGNAL

        left_signal = (
            AMPLITUDE *
            np.sin(
                2.0 * np.pi * frequency * time_values
            )
        )

        # RIGHT AUDIO SIGNAL

        right_signal = (
            AMPLITUDE *
            np.sin(
                2.0 * np.pi * frequency * time_values
                + phase_radians
            )
        )

        # FADE IN AND FADE OUT

        fade_samples = min(
            int(round(self.sample_rate * FADE_SECONDS)),
            number_of_samples // 2
        )

        envelope = np.ones(
            number_of_samples,
            dtype=np.float64
        )

        if fade_samples > 0:

            fade = np.linspace(
                0.0,
                1.0,
                fade_samples,
                endpoint=False
            )

            envelope[:fade_samples] = fade

            envelope[-fade_samples:] = fade[::-1]

        left_signal *= envelope
        right_signal *= envelope

        # COMBINE INTO STEREO ARRAY

        stereo_audio = np.column_stack(
            (
                left_signal,
                right_signal
            )
        ).astype(np.float32)

        # START NON-BLOCKING PLAYBACK

        try:

            sd.play(
                stereo_audio,
                samplerate=self.sample_rate,
                device=self.output_device,
                blocking=False
            )

        except Exception as exc:

            messagebox.showerror(
                "Playback error",
                str(exc)
            )

            return

        self.playback_active = True

        self.play_button.config(
            state=tk.DISABLED
        )

        self.status_label.config(

            text=(
                f"Playing {frequency:g} Hz "
                f"at {phase_degrees}° "
                f"for {duration:g} seconds. "
                f"Graph remains visible."
            )
        )

        self.root.after(
            100,
            self._check_playback
        )

    # ========================================================
    # CHECK WHEN PLAYBACK FINISHES
    # ========================================================

    def _check_playback(self):

        if not self.playback_active:

            return

        try:

            stream = sd.get_stream()

            still_playing = (
                stream is not None
                and stream.active
            )

        except Exception:

            still_playing = False

        if still_playing:

            self.root.after(
                100,
                self._check_playback
            )

        else:

            self.playback_active = False

            self.play_button.config(
                state=tk.NORMAL
            )

            self.status_label.config(

                text=(
                    "Playback finished. "
                    "Change settings and run another trial, "
                    "or record your measurements."
                )
            )

    # ========================================================
    # CLOSE APPLICATION
    # ========================================================

    def close_app(self):

        try:

            sd.stop()

        except Exception:

            pass

        self.root.destroy()


# ============================================================
# RUN APPLICATION
# ============================================================

def main():

    root = tk.Tk()

    PhaseExperimentApp(root)

    root.mainloop()


if __name__ == "__main__":

    main()
