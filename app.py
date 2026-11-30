"""
HelloBitz Virtual Camera — Unified Zero-OBS Windows Virtual Camera Bridge
Captures any live browser/AI video area at 30 or 60 FPS (720p/1080p) and streams it
directly into a system-wide Windows Virtual Camera usable in Chrome, Facebook,
TikTok, YouTube, Twitch, Zoom, Google Meet, and any other site or app.
"""

import threading
import time
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk
import cv2
import mss
import numpy as np
import pyvirtualcam
from PIL import Image, ImageTk

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")


class RegionSelector(tk.Toplevel):
    """Full-screen translucent overlay for drag-selecting the live video area."""

    def __init__(self, parent, callback):
        super().__init__(parent)
        self.callback = callback
        self.start_x = 0
        self.start_y = 0
        self.rect_id = None

        self.attributes("-fullscreen", True)
        self.attributes("-alpha", 0.32)
        self.attributes("-topmost", True)
        self.configure(bg="black")
        self.config(cursor="crosshair")

        self.canvas = tk.Canvas(self, bg="black", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.canvas.create_text(
            self.winfo_screenwidth() // 2,
            46,
            text="Drag a box around the live video area  (Press ESC to cancel)",
            fill="white",
            font=("Segoe UI", 16, "bold"),
        )

        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.bind("<Escape>", lambda e: self.destroy())

    def on_press(self, event):
        self.start_x = event.x_root
        self.start_y = event.y_root
        if self.rect_id:
            self.canvas.delete(self.rect_id)
        self.rect_id = self.canvas.create_rectangle(
            event.x, event.y, event.x, event.y, outline="#ffffff", width=3
        )

    def on_drag(self, event):
        if self.rect_id:
            self.canvas.coords(
                self.rect_id,
                self.start_x - self.winfo_rootx(),
                self.start_y - self.winfo_rooty(),
                event.x,
                event.y,
            )

    def on_release(self, event):
        x1 = min(self.start_x, event.x_root)
        y1 = min(self.start_y, event.y_root)
        x2 = max(self.start_x, event.x_root)
        y2 = max(self.start_y, event.y_root)
        w = max(64, int(x2 - x1))
        h = max(64, int(y2 - y1))
        self.destroy()
        self.callback({"left": int(x1), "top": int(y1), "width": w, "height": h})


class HelloBitzVirtualCamApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("HelloBitz Virtual Camera")
        self.geometry("560x660")
        self.minsize(520, 620)
        self.configure(fg_color="#050508")

        self.region = None
        self.running = False
        self.worker_thread = None
        self.flip_var = tk.BooleanVar(value=False)
        self.preview_photo = None

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_ui(self):
        # Header
        header = ctk.CTkFrame(self, fg_color="#0c0c12", corner_radius=14, border_width=1, border_color="#1f1f2b")
        header.pack(fill="x", padx=18, pady=(16, 10))

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left", padx=16, pady=12)

        ctk.CTkLabel(
            title_col, text="HELLOBITZ VIRTUAL CAMERA", font=("Segoe UI", 15, "bold"), text_color="#ffffff"
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_col, text="Zero-OBS Live Video to System Webcam Bridge", font=("Segoe UI", 11), text_color="#8b8ca3"
        ).pack(anchor="w")

        self.status_badge = ctk.CTkLabel(
            header,
            text="  ● READY  ",
            font=("Segoe UI", 11, "bold"),
            fg_color="#181824",
            text_color="#d4d4e4",
            corner_radius=999,
            height=28,
        )
        self.status_badge.pack(side="right", padx=16)

        # Preview Panel
        preview_card = ctk.CTkFrame(self, fg_color="#0a0a0f", corner_radius=14, border_width=1, border_color="#1f1f2b")
        preview_card.pack(fill="both", expand=True, padx=18, pady=8)

        self.preview_label = tk.Label(
            preview_card,
            text="1. Open any live face-swap website in your browser\n2. Click 'Select Video Area' below\n3. Click 'Start Virtual Camera'",
            bg="#050508",
            fg="#8b8ca3",
            font=("Segoe UI", 11),
            justify="center",
        )
        self.preview_label.pack(fill="both", expand=True, padx=10, pady=10)

        # Telemetry Row
        stats_row = ctk.CTkFrame(self, fg_color="#0c0c12", corner_radius=12, border_width=1, border_color="#1f1f2b")
        stats_row.pack(fill="x", padx=18, pady=6)

        self.region_lbl = ctk.CTkLabel(stats_row, text="Area: Not Selected", font=("Segoe UI", 11), text_color="#a1a1b5")
        self.region_lbl.pack(side="left", padx=14, pady=8)

        self.fps_lbl = ctk.CTkLabel(stats_row, text="Output: 0 FPS", font=("Segoe UI", 11, "bold"), text_color="#ffffff")
        self.fps_lbl.pack(side="right", padx=14, pady=8)

        # Settings Card
        settings = ctk.CTkFrame(self, fg_color="#0c0c12", corner_radius=14, border_width=1, border_color="#1f1f2b")
        settings.pack(fill="x", padx=18, pady=8)

        row1 = ctk.CTkFrame(settings, fg_color="transparent")
        row1.pack(fill="x", padx=14, pady=(12, 6))

        ctk.CTkLabel(row1, text="Resolution:", font=("Segoe UI", 12), text_color="#d4d4e4").pack(side="left", padx=(0, 8))
        self.res_menu = ctk.CTkOptionMenu(
            row1,
            values=["1280x720 (HD)", "1920x1080 (Full HD)"],
            fg_color="#181824",
            button_color="#2a2a3d",
            width=165,
        )
        self.res_menu.set("1280x720 (HD)")
        self.res_menu.pack(side="left", padx=(0, 14))

        ctk.CTkLabel(row1, text="FPS:", font=("Segoe UI", 12), text_color="#d4d4e4").pack(side="left", padx=(0, 8))
        self.fps_menu = ctk.CTkOptionMenu(
            row1,
            values=["30 FPS", "60 FPS"],
            fg_color="#181824",
            button_color="#2a2a3d",
            width=105,
        )
        self.fps_menu.set("30 FPS")
        self.fps_menu.pack(side="left")

        row2 = ctk.CTkFrame(settings, fg_color="transparent")
        row2.pack(fill="x", padx=14, pady=(4, 12))

        ctk.CTkCheckBox(
            row2,
            text="Mirror / Flip Horizontal",
            variable=self.flip_var,
            font=("Segoe UI", 12),
            fg_color="#ffffff",
            checkmark_color="#000000",
        ).pack(side="left")

        self.device_lbl = ctk.CTkLabel(row2, text="Driver: UnityCapture / Auto", font=("Segoe UI", 11), text_color="#8b8ca3")
        self.device_lbl.pack(side="right")

        # Main Action Buttons
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=18, pady=(8, 16))

        self.select_btn = ctk.CTkButton(
            btn_row,
            text="Select Video Area",
            command=self.open_selector,
            fg_color="#181824",
            hover_color="#262638",
            border_width=1,
            border_color="#323248",
            height=44,
            corner_radius=22,
            font=("Segoe UI", 13, "bold"),
        )
        self.select_btn.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.toggle_btn = ctk.CTkButton(
            btn_row,
            text="▶ Start Virtual Camera",
            command=self.toggle_camera,
            fg_color="#ffffff",
            hover_color="#e4e4e7",
            text_color="#000000",
            height=44,
            corner_radius=22,
            font=("Segoe UI", 13, "bold"),
        )
        self.toggle_btn.pack(side="right", fill="x", expand=True, padx=(8, 0))

    def open_selector(self):
        self.iconify()
        self.after(220, lambda: RegionSelector(self, self.on_region_selected))

    def on_region_selected(self, region):
        self.deiconify()
        self.region = region
        self.region_lbl.configure(text=f"Area: {region['width']}x{region['height']} @ ({region['left']},{region['top']})")

    def toggle_camera(self):
        if self.running:
            self.stop_camera()
        else:
            self.start_camera()

    def start_camera(self):
        if not self.region:
            messagebox.showinfo("Select Video Area", "Click 'Select Video Area' first and drag a box around your live video.")
            return

        res_str = self.res_menu.get()
        out_w, out_h = (1920, 1080) if "1920" in res_str else (1280, 720)
        target_fps = 60 if "60" in self.fps_menu.get() else 30

        self.running = True
        self.toggle_btn.configure(text="■ Stop Camera", fg_color="#dc2626", hover_color="#b91c1c", text_color="#ffffff")
        self.status_badge.configure(text="  ● LIVE  ", fg_color="#14532d", text_color="#86efac")
        self.res_menu.configure(state="disabled")
        self.fps_menu.configure(state="disabled")

        self.worker_thread = threading.Thread(
            target=self._capture_loop, args=(out_w, out_h, target_fps), daemon=True
        )
        self.worker_thread.start()

    def stop_camera(self):
        self.running = False
        self.toggle_btn.configure(text="▶ Start Virtual Camera", fg_color="#ffffff", hover_color="#e4e4e7", text_color="#000000")
        self.status_badge.configure(text="  ● READY  ", fg_color="#181824", text_color="#d4d4e4")
        self.fps_lbl.configure(text="Output: 0 FPS")
        self.res_menu.configure(state="normal")
        self.fps_menu.configure(state="normal")

    def _capture_loop(self, out_w, out_h, target_fps):
        try:
            with mss.mss() as sct, pyvirtualcam.Camera(width=out_w, height=out_h, fps=target_fps) as cam:
                dev_name = cam.device
                self.after(0, lambda: self.device_lbl.configure(text=f"Active: {dev_name}"))

                frame_counter = 0
                fps_timer = time.perf_counter()
                last_preview = 0.0

                while self.running:
                    raw = sct.grab(self.region)
                    # BGRA -> RGB
                    frame = np.asarray(raw, dtype=np.uint8)[:, :, :3][:, :, ::-1]
                    if frame.shape[1] != out_w or frame.shape[0] != out_h:
                        frame = cv2.resize(frame, (out_w, out_h), interpolation=cv2.INTER_LINEAR)
                    if self.flip_var.get():
                        frame = np.ascontiguousarray(frame[:, ::-1, :])

                    cam.send(frame)
                    cam.sleep_until_next_frame()

                    frame_counter += 1
                    now = time.perf_counter()

                    # Update mini preview ~10 times/sec so UI stays ultra-light
                    if now - last_preview >= 0.1:
                        last_preview = now
                        small = cv2.resize(frame, (440, 248), interpolation=cv2.INTER_AREA)
                        img = Image.fromarray(small)
                        self.after(0, self._update_preview, img)

                    if now - fps_timer >= 1.0:
                        actual_fps = int(round(frame_counter / (now - fps_timer)))
                        self.after(0, lambda f=actual_fps: self.fps_lbl.configure(text=f"Output: {f} FPS"))
                        frame_counter = 0
                        fps_timer = now
        except Exception as err:
            msg = str(err)
            self.after(0, self.stop_camera)
            self.after(
                0,
                lambda: messagebox.showerror(
                    "Virtual Camera Driver Error",
                    f"{msg}\n\nMake sure you ran 'Driver\\Install.bat' as Administrator (from your C: drive) once before starting.",
                ),
            )

    def _update_preview(self, pil_img):
        if not self.running:
            return
        self.preview_photo = ImageTk.PhotoImage(image=pil_img)
        self.preview_label.configure(image=self.preview_photo, text="")

    def on_close(self):
        self.running = False
        self.destroy()


if __name__ == "__main__":
    app = HelloBitzVirtualCamApp()
    app.mainloop()
