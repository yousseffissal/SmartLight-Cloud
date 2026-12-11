
import threading
import tkinter as tk

import customtkinter as ctk

from PIL import Image, ImageTk
from scripts.terminal_output import camera_log


class Dashboard:

    def __init__(self, root, cameras, camera_manager):

        self.root = root
        self.cameras = cameras
        self.camera_manager = camera_manager

        self.preview_interval = 33
        self.preview_size = camera_manager.preview_size
        self.preview_photo_images = {}
        self.last_preview_sequences = {}

        self.last_preview_status = {}
        self.last_camera_status = {}
        self.closed = False
        self.refresh_after_id = None

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.root.title("Smart Lighting System")
        self.root.geometry("1250x850")
        self.root.minsize(950, 700)
        self.root.configure(fg_color="#10151F")

        self.create_layout()
        self.refresh_dashboard()

    # ==========================================
    # MAIN LAYOUT
    # ==========================================

    def create_layout(self):

        self.main_frame = ctk.CTkFrame(
            self.root,
            fg_color="transparent"
        )

        self.main_frame.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=20
        )

        self.create_header()
        self.create_global_controls()
        self.create_cameras_section()
        self.create_footer()

    # ==========================================
    # HEADER
    # ==========================================

    def create_header(self):

        header = ctk.CTkFrame(
            self.main_frame,
            fg_color="#192231",
            corner_radius=15,
            height=85
        )

        header.pack(fill="x", pady=(0, 20))
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text="SMART LIGHTING SYSTEM",
            font=("Arial", 24, "bold"),
            text_color="#FFFFFF"
        ).pack(
            side="left",
            padx=25
        )

        ctk.CTkLabel(
            header,
            text="CAMERA CONTROL PANEL",
            font=("Arial", 13, "bold"),
            text_color="#8FA3BC"
        ).pack(
            side="right",
            padx=25
        )

    # ==========================================
    # GLOBAL CONTROLS
    # ==========================================

    def create_global_controls(self):

        controls = ctk.CTkFrame(
            self.main_frame,
            fg_color="#192231",
            corner_radius=15
        )

        controls.pack(fill="x", pady=(0, 20))

        ctk.CTkLabel(
            controls,
            text="CAMERA CONTROLS",
            font=("Arial", 16, "bold")
        ).pack(
            anchor="w",
            padx=20,
            pady=(15, 10)
        )

        buttons = ctk.CTkFrame(
            controls,
            fg_color="transparent"
        )

        buttons.pack(
            anchor="w",
            padx=20,
            pady=(0, 15)
        )

        ctk.CTkButton(
            buttons,
            text="START ALL",
            width=130,
            height=38,
            fg_color="#16865B",
            hover_color="#116B48",
            command=self.start_all
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            buttons,
            text="STOP ALL",
            width=130,
            height=38,
            fg_color="#B83D48",
            hover_color="#922E37",
            command=self.stop_all
        ).pack(side="left", padx=10)

    # ==========================================
    # CAMERAS SECTION
    # ==========================================

    def create_cameras_section(self):

        ctk.CTkLabel(
            self.main_frame,
            text="LIVE CAMERA PREVIEW",
            font=("Arial", 19, "bold"),
            text_color="#FFFFFF"
        ).pack(
            anchor="w",
            pady=(0, 12)
        )

        self.cameras_frame = ctk.CTkScrollableFrame(
            self.main_frame,
            fg_color="transparent",
            corner_radius=10
        )

        self.cameras_frame.pack(
            fill="both",
            expand=True
        )

        self.camera_cards = {}

        for index, camera in enumerate(self.cameras):

            camera_id = camera["camera_id"]

            row = index // 2
            column = index % 2

            card = ctk.CTkFrame(
                self.cameras_frame,
                fg_color="#192231",
                corner_radius=15
            )

            card.grid(
                row=row,
                column=column,
                padx=10,
                pady=10,
                sticky="nsew"
            )

            self.cameras_frame.grid_columnconfigure(
                column,
                weight=1
            )

            # Camera title

            ctk.CTkLabel(
                card,
                text=camera_id.upper(),
                font=("Arial", 16, "bold")
            ).pack(
                anchor="w",
                padx=15,
                pady=(15, 8)
            )

            preview = tk.Canvas(
                card,
                width=self.preview_size[0],
                height=self.preview_size[1],
                background="#0D131D",
                highlightthickness=0,
                bd=0
            )

            preview.pack(
                fill="x",
                padx=15,
                pady=5
            )

            image_item = preview.create_image(
                self.preview_size[0] // 2,
                self.preview_size[1] // 2,
                anchor="center"
            )

            placeholder_item = preview.create_text(
                self.preview_size[0] // 2,
                self.preview_size[1] // 2,
                text="CAMERA STOPPED",
                fill="#778397",
                font=("Arial", 16, "bold")
            )

            preview.bind(
                "<Configure>",
                lambda event, canvas=preview, item=image_item: (
                    canvas.coords(
                        item,
                        event.width // 2,
                        event.height // 2
                    )
                )
            )

            self.last_preview_status[camera_id] = "STOPPED"
            self.last_camera_status[camera_id] = "STOPPED"
            self.last_preview_sequences[camera_id] = None

            # Camera status

            status = ctk.CTkLabel(
                card,
                text="● STOPPED",
                text_color="#EF5350",
                font=("Arial", 12, "bold")
            )

            status.pack(
                anchor="w",
                padx=15,
                pady=(8, 5)
            )

            # Camera buttons

            buttons = ctk.CTkFrame(
                card,
                fg_color="transparent"
            )

            buttons.pack(
                fill="x",
                padx=15,
                pady=(5, 15)
            )

            start_button = ctk.CTkButton(
                buttons,
                text="START",
                width=100,
                height=32,
                fg_color="#16865B",
                hover_color="#116B48",
                command=lambda cid=camera_id: self.start_camera(cid)
            )

            start_button.pack(
                side="left",
                padx=(0, 8)
            )

            stop_button = ctk.CTkButton(
                buttons,
                text="STOP",
                width=100,
                height=32,
                fg_color="#B83D48",
                hover_color="#922E37",
                command=lambda cid=camera_id: self.stop_camera(cid)
            )

            stop_button.pack(
                side="left",
                padx=8
            )

            self.camera_cards[camera_id] = {
                "preview": preview,
                "preview_image": image_item,
                "placeholder": placeholder_item,
                "status": status,
                "start_button": start_button,
                "stop_button": stop_button
            }

    # ==========================================
    # FOOTER
    # ==========================================

    def create_footer(self):

        ctk.CTkLabel(
            self.main_frame,
            text="SMART LIGHTING SYSTEM | CAMERA CONTROL",
            font=("Arial", 10),
            text_color="#778397"
        ).pack(pady=(15, 0))

    # ==========================================
    # CAMERA CONTROLS
    # ==========================================

    def start_camera(self, camera_id):

        self.camera_manager.start_camera(camera_id)

    def stop_camera(self, camera_id):

        threading.Thread(
            target=self.camera_manager.stop_camera,
            args=(camera_id,),
            daemon=True,
            name=f"SLS-Stop-{camera_id}"
        ).start()

    def start_all(self):

        self.camera_manager.start()

    def stop_all(self):

        threading.Thread(
            target=self.camera_manager.stop_all,
            daemon=True,
            name="SLS-Stop-All"
        ).start()

    # ==========================================
    # DISPLAY LIVE VIDEO FRAME
    # ==========================================

    def update_preview(self, camera_id, frame):

        image = Image.fromarray(frame)
        camera_image = self.preview_photo_images.get(camera_id)

        if camera_image is None:
            camera_image = ImageTk.PhotoImage(
                image=image,
                master=self.root
            )
            self.preview_photo_images[camera_id] = camera_image
            card = self.camera_cards[camera_id]
            card["preview"].itemconfigure(
                card["preview_image"],
                image=camera_image
            )
            card["preview"].itemconfigure(
                card["placeholder"],
                state="hidden"
            )
        else:
            camera_image.paste(image)

        self.last_preview_status[camera_id] = "RUNNING"

    # ==========================================
    # DISPLAY CAMERA PLACEHOLDER
    # ==========================================

    def show_placeholder(self, camera_id, status):

        if (
            self.last_preview_status.get(camera_id) == status
            and camera_id not in self.preview_photo_images
        ):
            return

        messages = {
            "CONNECTING": "CONNECTING...",
            "STOPPING": "STOPPING...",
            "STOPPED": "CAMERA STOPPED",
            "ERROR": "CONNECTION ERROR",
            "RUNNING": "WAITING FOR VIDEO..."
        }

        card = self.camera_cards[camera_id]
        card["preview"].itemconfigure(
            card["preview_image"],
            image=""
        )
        card["preview"].itemconfigure(
            card["placeholder"],
            text=messages.get(status, "CAMERA OFFLINE"),
            state="normal"
        )

        self.preview_photo_images.pop(camera_id, None)
        self.last_preview_sequences[camera_id] = None
        self.last_preview_status[camera_id] = status

    # ==========================================
    # REFRESH CAMERA PREVIEWS
    # ==========================================

    def refresh_dashboard(self):

        if self.closed:
            return

        self.refresh_after_id = None

        try:

            for camera in self.cameras:

                camera_id = camera["camera_id"]
                card = self.camera_cards[camera_id]

                status = self.camera_manager.get_status(
                    camera_id
                )

                status_colors = {
                    "RUNNING": "#27AE75",
                    "CONNECTING": "#F1C40F",
                    "STOPPED": "#EF5350",
                    "STOPPING": "#F39C12",
                    "ERROR": "#E74C3C"
                }

                if self.last_camera_status[camera_id] != status:
                    card["status"].configure(
                        text=f"● {status}",
                        text_color=status_colors.get(
                            status,
                            "#AAB5C5"
                        )
                    )
                    self.last_camera_status[camera_id] = status

                preview_data = self.camera_manager.get_latest_preview(
                    camera_id
                )

                if preview_data is not None and status == "RUNNING":

                    sequence, frame = preview_data

                    if sequence != self.last_preview_sequences[camera_id]:
                        self.update_preview(camera_id, frame)
                        self.last_preview_sequences[camera_id] = sequence

                else:

                    self.show_placeholder(
                        camera_id,
                        status
                    )

        except Exception as error:

            camera_log(
                f"[WARNING] Dashboard preview refresh failed: {error}"
            )

        finally:
            if not self.closed:
                try:
                    self.refresh_after_id = self.root.after(
                        self.preview_interval,
                        self.refresh_dashboard
                    )
                except tk.TclError:
                    self.closed = True

    # ==========================================
    # CLOSE WINDOW
    # ==========================================

    def set_close_callback(self, callback):

        def close_dashboard():
            self.closed = True

            if self.refresh_after_id is not None:
                try:
                    self.root.after_cancel(self.refresh_after_id)
                except tk.TclError:
                    pass
                self.refresh_after_id = None

            callback()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            close_dashboard
        )
