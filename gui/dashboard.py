
import threading

import customtkinter as ctk
import cv2

from PIL import Image


class Dashboard:

    def __init__(self, root, cameras, camera_manager):

        self.root = root
        self.cameras = cameras
        self.camera_manager = camera_manager

        self.preview_interval = 100
        self.preview_size = (480, 270)

        self.preview_images = {}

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

            # Live preview

            preview = ctk.CTkLabel(
                card,
                text="CAMERA OFFLINE",
                width=self.preview_size[0],
                height=self.preview_size[1],
                fg_color="#0D131D",
                corner_radius=10,
                text_color="#778397",
                font=("Arial", 16, "bold")
            )

            preview.pack(
                fill="x",
                padx=15,
                pady=5
            )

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
    # REFRESH CAMERA PREVIEWS
    # ==========================================

    def refresh_dashboard(self):

        for camera in self.cameras:

            camera_id = camera["camera_id"]
            card = self.camera_cards[camera_id]

            status = self.camera_manager.get_status(camera_id)

            status_colors = {
                "RUNNING": "#27AE75",
                "CONNECTING": "#F1C40F",
                "STOPPED": "#EF5350",
                "STOPPING": "#F39C12",
                "ERROR": "#E74C3C"
            }

            card["status"].configure(
                text=f"● {status}",
                text_color=status_colors.get(
                    status,
                    "#AAB5C5"
                )
            )

            frame = self.camera_manager.get_latest_frame(
                camera_id
            )

            if frame is None:

                if status == "CONNECTING":
                    placeholder = "CONNECTING..."
                elif status == "ERROR":
                    placeholder = "CAMERA ERROR"
                elif status == "STOPPING":
                    placeholder = "STOPPING..."
                else:
                    placeholder = "CAMERA OFFLINE"

                card["preview"].configure(
                    image=None,
                    text=placeholder
                )

                self.preview_images.pop(camera_id, None)

                continue

            # Convert OpenCV BGR to RGB.

            frame_rgb = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB
            )

            image = Image.fromarray(frame_rgb)

            image.thumbnail(self.preview_size)

            camera_image = ctk.CTkImage(
                light_image=image,
                dark_image=image,
                size=image.size
            )

            self.preview_images[camera_id] = camera_image

            card["preview"].configure(
                image=camera_image,
                text=""
            )

        self.root.after(
            self.preview_interval,
            self.refresh_dashboard
        )

    # ==========================================
    # CLOSE WINDOW
    # ==========================================

    def set_close_callback(self, callback):

        self.root.protocol(
            "WM_DELETE_WINDOW",
            callback
        )
