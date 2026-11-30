from pathlib import Path
import time
import tkinter as tk
from tkinter import messagebox

import pygame


SONG_PATH = Path(__file__).with_name("poison_blooms.mp3")


class SongPlayer:
    def __init__(self, root):
        self.root = root
        self.position = 0.0
        self.started_at = None
        self.playing = False
        self.paused = False
        self.finished = False
        self.update_job = None

        root.title("Song Player")
        root.resizable(False, False)

        self.status = tk.StringVar(value="Ready")
        tk.Label(root, textvariable=self.status, width=34).pack(pady=(12, 4))

        self.elapsed = tk.StringVar(value="Elapsed: 00:00")
        tk.Label(root, textvariable=self.elapsed).pack(pady=4)

        controls = tk.Frame(root)
        controls.pack(padx=12, pady=12)

        buttons = [
            ("Back 10 sec", lambda: self.seek(-10)),
            ("Restart", self.restart),
            ("Play / Resume", self.play),
            ("Pause", self.pause),
            ("Forward 10 sec", lambda: self.seek(10)),
            ("Stop", self.stop),
        ]
        for label, command in buttons:
            tk.Button(controls, text=label, command=command).pack(
                side=tk.LEFT, padx=3
            )

        root.protocol("WM_DELETE_WINDOW", self.close)
        self.update_job = root.after(100, self.update_display)

    def current_position(self):
        if self.playing and not self.paused and self.started_at is not None:
            return self.position + time.monotonic() - self.started_at
        return self.position

    def start_from(self, position, pause_after=False):
        try:
            pygame.mixer.music.play(loops=0, start=position)
        except pygame.error as error:
            self.playing = False
            self.paused = False
            self.started_at = None
            self.status.set(f"Could not start playback: {error}")
            return

        self.position = position
        self.playing = True
        self.paused = False
        self.finished = False
        self.started_at = time.monotonic()

        if pause_after:
            pygame.mixer.music.pause()
            self.paused = True
            self.started_at = None
            self.status.set("Paused")
        else:
            self.status.set("Playing")

    def play(self):
        if self.paused:
            pygame.mixer.music.unpause()
            self.paused = False
            self.started_at = time.monotonic()
            self.status.set("Playing")
        elif not self.playing:
            self.start_from(0 if self.finished else self.position)

    def pause(self):
        if self.playing and not self.paused:
            self.position = self.current_position()
            pygame.mixer.music.pause()
            self.paused = True
            self.started_at = None
            self.status.set("Paused")

    def seek(self, seconds):
        position = max(0.0, self.current_position() + seconds)
        was_paused = self.paused
        self.start_from(position, pause_after=was_paused)

    def restart(self):
        self.start_from(0.0, pause_after=self.paused)

    def stop(self):
        pygame.mixer.music.stop()
        self.position = 0.0
        self.started_at = None
        self.playing = False
        self.paused = False
        self.finished = False
        self.status.set("Stopped")

    def update_display(self):
        if self.playing and not self.paused:
            if not pygame.mixer.music.get_busy():
                self.position = self.current_position()
                self.started_at = None
                self.playing = False
                self.finished = True
                self.status.set("Finished")

        seconds = int(self.current_position())
        minutes, seconds = divmod(seconds, 60)
        self.elapsed.set(f"Elapsed: {minutes:02}:{seconds:02}")
        self.update_job = self.root.after(100, self.update_display)

    def close(self):
        if self.update_job is not None:
            self.root.after_cancel(self.update_job)
        pygame.mixer.music.stop()
        pygame.mixer.quit()
        self.root.destroy()


def main():
    root = tk.Tk()

    if not SONG_PATH.is_file():
        messagebox.showerror(
            "Song not found",
            f"Put {SONG_PATH.name} in the same folder as this script.",
            parent=root,
        )
        root.destroy()
        return

    try:
        pygame.mixer.init()
        pygame.mixer.music.load(str(SONG_PATH))
        pygame.mixer.music.set_volume(0.4)
    except pygame.error as error:
        messagebox.showerror("Audio error", str(error), parent=root)
        pygame.mixer.quit()
        root.destroy()
        return

    SongPlayer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
