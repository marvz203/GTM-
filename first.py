import customtkinter as ctk
from paths import resource_path, user_data_path
from login import LoginPage
from forms import FormsPage
from data_window import DataPage
from prescription import PrescriptionPage
from medicine_page import MedicinePage
from settings_page import SettingsPage
from report_page import ReportPage
from customtkinter import CTkImage
import mysql.connector
import os, sys, feedparser, hashlib, re, shutil, subprocess, tempfile, zipfile
from tkcalendar import Calendar
import calendar
from datetime import datetime, timedelta
from PIL import Image, ImageDraw, ImageFilter, ImageTk
import requests
from io import BytesIO
from tkinter import Tk
import webbrowser
from tkinter import messagebox
from bs4 import BeautifulSoup
import socket
import threading
import random
# Default appearance
ctk.set_appearance_mode("dark")

# Keep this version in sync with the executable's GitHub release tag.
APP_VERSION = (1, 1, 0)
APP_DISPLAY_VERSION = f"Version {APP_VERSION[0]}.{APP_VERSION[1]}"
GITHUB_RELEASES_API = "https://api.github.com/repos/marvz203/GTM-/releases?per_page=20"
UPDATE_EXECUTABLE_NAME = "GTM_System.exe"

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.running = True
        self.refresh_callbacks = []
        self.after_ids = [] 
        self.news_loaded = False
        self.withdraw()
        
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        try:
            self.conn = mysql.connector.connect(
                host="localhost",
                user="root",
                password="root123",
                database="clinic_db",
                autocommit=True
            )
            self.cursor = self.conn.cursor()
        except mysql.connector.Error as e:
            messagebox.showerror("Database Error", f"Failed to connect to database:\n{e}")
            
            return
        self.cursor = self.conn.cursor()
        self.login_window = LoginPage(self)
    
    def on_closing(self):
        self.running = False
        
        for after_id in self.after_ids:
            try:
                self.after_cancel(after_id)
            except:
                pass
        self.after_ids.clear()
        self.destroy()
         
    def build_ui(self):
        self.deiconify()
        self.configure(cursor="hand2")
        self.title("GTM CLINIC")

        try:
            self.iconbitmap(resource_path("Image", "GTM_logo.ico"))
        except Exception as e:
            print(f"Icon load error: {e}")
            
        os
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
   
        self.sidebar_btn_font = ctk.CTkFont(family="Poppins", size=20, weight="bold")
        self.sidebar_btn_style = { "width": 200, "height": 64, "corner_radius": 0, "anchor": "w", "fg_color": "transparent", "text_color": ("black", "white"), "hover_color": "#1f6aa5", "border_width": 0, "font": self.sidebar_btn_font, }
        # ----------------- Sidebar ----------------- #
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_columnconfigure(0, weight=1)
        self.sidebar.grid_rowconfigure(9, weight=1)
   
        image = Image.open(resource_path("Image", "GTM logo.png"))
   
        self.version_label = ctk.CTkLabel(
            self.sidebar,
            text=APP_DISPLAY_VERSION,
            font=ctk.CTkFont(family="Poppins", size=12),
            text_color=("gray30", "gray70")
        )
        self.version_label.grid(row=0, column=0, pady=(8, 0))

        self.logo_image = CTkImage(light_image=image, dark_image=image, size=(200, 200))
        self.logo_label = ctk.CTkLabel( self.sidebar, image=self.logo_image, text="")
        self.logo_label.grid(row=1, column=0, padx=0, pady=0, sticky="nsew")
        # ----------------- Main Frame ----------------- #
        self.main_frame = ctk.CTkFrame(self, corner_radius=10)
        self.main_frame.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)
     
        self.pages = {}
       #Para HOme
        self.create_home_page()
        self.pages["Home"] = self.home_frame
        
        # ----------------- Sidebar Buttons ----------------- #
        self.home_btn = ctk.CTkButton( self.sidebar, text=" 🏠  Home", command=lambda: self.show_page("Home"), **self.sidebar_btn_style )
        self.home_btn.grid(row=2, column=0, sticky="ew")

        self.forms_btn = ctk.CTkButton( self.sidebar, text="📝 Forms", command=lambda: self.show_page("Forms"), **self.sidebar_btn_style )
        self.forms_btn.grid(row=3, column=0, sticky="ew")

        self.data_btn = ctk.CTkButton( self.sidebar, text="📊 Data Patient", command=lambda: self.show_page("User_Data"), **self.sidebar_btn_style )
        self.data_btn.grid(row=4, column=0, sticky="ew")

        self.medicine_btn = ctk.CTkButton( self.sidebar, text="💊 Prescription", command=lambda: self.show_page("Prescription"), **self.sidebar_btn_style )
        self.medicine_btn.grid(row=5, column=0, sticky="ew")

        self.medicine_only_btn = ctk.CTkButton(self.sidebar,text="💊 Medicine",command=lambda: self.show_page("Medicine"),**self.sidebar_btn_style )
        self.medicine_only_btn.grid(row=6, column=0, sticky="ew")
        
        self.report_btn = ctk.CTkButton( self.sidebar, text="📊 Report & Analytics", command=lambda: self.show_page("Report"), **self.sidebar_btn_style )
        self.report_btn.grid(row=7, column=0, sticky="ew")  

        # ----------------- Simple Theme Button ----------------- #
        self.is_dark_mode = ctk.get_appearance_mode() == "Dark"

        self.theme_btn = ctk.CTkButton( self.sidebar, text=self.get_next_theme_text(), command=self.toggle_theme_simple, width=200, height=50, corner_radius=0, anchor="w", fg_color="transparent", text_color=("black", "white"), hover_color="#1f6aa5", font=self.sidebar_btn_font, )
        self.theme_btn.grid(row=8, column=0, sticky="ew")
        
        self.logout_btn = ctk.CTkButton( self.sidebar, text="➜] Logout", command=self.logout, width=200, height=50, corner_radius=0, anchor="w", fg_color="transparent", text_color=("black", "white"), hover_color="#aa2e2e", font=self.sidebar_btn_font )
        self.logout_btn.grid(row=10, column=0, sticky="ew")
        
        # Default ang Home
        self.show_page("Home")
        if "--update-failed" in sys.argv[1:]:
            self.after(500, self.show_update_rollback_error)
        self.after(1500, self.check_for_updates)
    
    # ----------------- Theme Functions ----------------- #
    def get_next_theme_text(self):
        """Show the theme that will be applied when clicking."""
        if self.is_dark_mode:
            return "🌞 Light Mode"  # Dark currently, next is Light
        else:
            return "🌙 Dark Mode"  # Light currently, next is Dark

    def toggle_theme_simple(self):
        """Simple theme switch with icon showing next theme."""
        self.is_dark_mode = not self.is_dark_mode
        ctk.set_appearance_mode("Dark" if self.is_dark_mode else "Light")
        self.theme_btn.configure(text=self.get_next_theme_text())

    @staticmethod
    def parse_version(version_text):
        match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)(?:[-+].*)?", str(version_text).strip(), re.IGNORECASE)
        if not match:
            return None
        return tuple(int(part) for part in match.groups())

    def check_for_updates(self):
        def check():
            try:
                response = requests.get(
                    GITHUB_RELEASES_API,
                    headers={"Accept": "application/vnd.github+json"},
                    timeout=(5, 15)
                )
                response.raise_for_status()
                releases = response.json()
                if not isinstance(releases, list):
                    raise ValueError("GitHub returned an invalid releases response.")

                available = []
                for release in releases:
                    if release.get("draft"):
                        continue

                    version = self.parse_version(release.get("tag_name", ""))
                    if version is None or version <= APP_VERSION:
                        continue

                    expected_zip_name = f"GTM_System_{release.get('tag_name', '')}.zip"
                    assets = release.get("assets", [])
                    asset = next(
                        (
                            item
                            for preferred_name in (expected_zip_name, UPDATE_EXECUTABLE_NAME)
                            for item in assets
                            if item.get("name") == preferred_name
                        ),
                        None
                    )
                    digest = asset.get("digest", "") if asset else ""
                    if (
                        asset
                        and re.fullmatch(r"sha256:[0-9a-fA-F]{64}", digest)
                        and 1024 * 1024 <= asset.get("size", 0) <= 200 * 1024 * 1024
                        and asset.get("browser_download_url", "").startswith(
                            "https://github.com/marvz203/GTM-/releases/download/"
                        )
                    ):
                        available.append((version, release, asset))

                if available:
                    version, release, asset = max(available, key=lambda item: item[0])
                    self.after(0, self.show_update_available, version, release, asset)
            except (requests.RequestException, ValueError, TypeError) as error:
                self.after(0, self.show_update_check_error, error)

        threading.Thread(target=check, daemon=True).start()

    def show_update_check_error(self, error):
        if not self.winfo_exists():
            return
        print(f"Update check failed: {error}")
        self.version_label.configure(text=f"{APP_DISPLAY_VERSION} (update check failed)")

    def show_update_available(self, version, release, asset):
        if not self.winfo_exists():
            return

        version_text = ".".join(str(part) for part in version)
        dialog = ctk.CTkToplevel(self)
        dialog.title("Update Available")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()
        ctk.CTkLabel( dialog, text=f"There is new Version Available\n\nVersion {version_text}", font=ctk.CTkFont(size=18, weight="bold"), justify="center" ).pack(padx=30, pady=(25, 20))

        buttons = ctk.CTkFrame(dialog, fg_color="transparent")
        buttons.pack(pady=(0, 20))
        ctk.CTkButton( buttons, text="OK", width=100, command=lambda: self.begin_update(dialog, version_text, release, asset) ).pack(side="left", padx=8)
        ctk.CTkButton( buttons, text="Later", width=100, fg_color="gray", hover_color="#666666", command=dialog.destroy ).pack(side="left", padx=8)

    def begin_update(self, dialog, version_text, release, asset):
        dialog.destroy()
        progress = ctk.CTkToplevel(self)
        progress.title("Updating")
        progress.resizable(False, False)
        progress.transient(self)
        progress.grab_set()
        ctk.CTkLabel( progress, text=f"Downloading and verifying Version {version_text}...", font=ctk.CTkFont(size=15, weight="bold") ).pack(padx=30, pady=(25, 15))
        progress_bar = ctk.CTkProgressBar(progress, mode="indeterminate", width=300)
        progress_bar.pack(padx=30, pady=(0, 25))
        progress_bar.start()

        threading.Thread( target=self.download_and_install_update, args=(progress, release, asset), daemon=True ).start()

    def download_and_install_update(self, progress, release, asset):
        staged_path = None
        extraction_dir = None
        try:
            if not getattr(sys, "frozen", False):
                raise RuntimeError(
                    "This app is running from Python source. Automatic updates require the "
                    "packaged GTM_System.exe. Close this window and launch the packaged executable."
                )

            executable_path = os.path.abspath(sys.executable)

            update_dir = user_data_path("updates")
            staged_path = os.path.join(update_dir, f"{asset['name']}.download")
            expected_digest = asset["digest"].split(":", 1)[1].lower()
            expected_size = asset["size"]
            hasher = hashlib.sha256()
            received = 0

            with requests.get(
                asset["browser_download_url"],
                stream=True,
                headers={"Accept": "application/octet-stream"},
                timeout=(10, 60)
            ) as response:
                response.raise_for_status()
                final_url = response.url
                if not (
                    final_url.startswith("https://github.com/")
                    or final_url.startswith("https://release-assets.githubusercontent.com/")
                ):
                    raise ValueError("The installer download redirected to an untrusted host.")

                with open(staged_path, "wb") as installer:
                    for chunk in response.iter_content(chunk_size=256 * 1024):
                        if not chunk:
                            continue
                        received += len(chunk)
                        if received > expected_size:
                            raise ValueError("The downloaded installer is larger than the published asset.")
                        hasher.update(chunk)
                        installer.write(chunk)

            if received != expected_size or hasher.hexdigest() != expected_digest:
                raise ValueError("The update size or SHA-256 digest does not match the GitHub release.")

            helper_path = os.path.join(update_dir, "install_update.cmd")
            log_path = os.path.join(update_dir, "install_update.log")
            pid = os.getpid()
            if asset["name"].endswith(".zip"):
                with zipfile.ZipFile(staged_path) as bundle:
                    entries = bundle.infolist()
                    if len(entries) > 10000 or sum(item.file_size for item in entries) > 1024 * 1024 * 1024:
                        raise ValueError("The update archive exceeds the allowed size limits.")
                    for item in entries:
                        archive_name = item.filename.replace("\\", "/")
                        if (
                            archive_name.startswith("/")
                            or re.match(r"^[A-Za-z]:", archive_name)
                            or ".." in archive_name.split("/")
                        ):
                            raise ValueError("The update archive contains an unsafe file path.")

                    extraction_dir = tempfile.mkdtemp(prefix="gtm-update-", dir=update_dir)
                    bundle.extractall(extraction_dir)

                bundle_candidates = []
                for root, directories, files in os.walk(extraction_dir):
                    if UPDATE_EXECUTABLE_NAME in files and "_internal" in directories:
                        bundle_candidates.append(root)
                if len(bundle_candidates) != 1:
                    raise ValueError("The update archive must contain one complete GTM System application folder.")

                new_bundle_dir = bundle_candidates[0]
                with open(os.path.join(new_bundle_dir, UPDATE_EXECUTABLE_NAME), "rb") as executable:
                    if executable.read(2) != b"MZ":
                        raise ValueError("The update archive does not contain a valid Windows executable.")

                app_dir = os.path.dirname(executable_path)
                app_parent = os.path.dirname(app_dir)
                app_name = os.path.basename(app_dir)
                backup_name = f"{app_name}.update-backup-{pid}"
                backup_dir = os.path.join(app_parent, backup_name)
                batch_paths = [app_dir, new_bundle_dir, backup_dir, extraction_dir, staged_path, log_path]
                batch_paths = [path.replace("%", "%%") for path in batch_paths]
                app_dir, new_bundle_dir, backup_dir, extraction_dir, staged_path, log_path = batch_paths
                script = (
                    "@echo off\r\n"
                    "setlocal\r\n"
                    f'>"{log_path}" echo Starting bundle update\r\n'
                    ":wait_for_app\r\n"
                    f'tasklist /FI "PID eq {pid}" /NH | findstr /C:"{pid}" >nul\r\n'
                    "if not errorlevel 1 (timeout /t 1 /nobreak >nul & goto wait_for_app)\r\n"
                    f'ren "{app_dir}" "{backup_name}" >>"{log_path}" 2>&1\r\n'
                    "if errorlevel 1 goto rename_failed\r\n"
                    f'robocopy "{new_bundle_dir}" "{app_dir}" /E /R:2 /W:1 >>"{log_path}" 2>&1\r\n'
                    "if errorlevel 8 goto restore_bundle\r\n"
                    f'if not exist "{app_dir}\\{UPDATE_EXECUTABLE_NAME}" goto missing_new_executable\r\n'
                    f'start "" "{app_dir}\\{UPDATE_EXECUTABLE_NAME}"\r\n'
                    f'rmdir /S /Q "{backup_dir}"\r\n'
                    f'rmdir /S /Q "{extraction_dir}"\r\n'
                    f'del /Q "{staged_path}"\r\n'
                    f'del /Q "{log_path}"\r\n'
                    'del /Q "%~f0"\r\n'
                    "exit /b 0\r\n"
                    ":missing_new_executable\r\n"
                    f'echo The copied bundle is missing {UPDATE_EXECUTABLE_NAME}.>>"{log_path}"\r\n'
                    ":restore_bundle\r\n"
                    f'if exist "{app_dir}" rmdir /S /Q "{app_dir}" >>"{log_path}" 2>&1\r\n'
                    f'ren "{backup_dir}" "{app_name}" >>"{log_path}" 2>&1\r\n'
                    "if errorlevel 1 echo Could not restore the previous application folder.>>\""
                    f'{log_path}"\r\n'
                    "goto update_failed\r\n"
                    ":rename_failed\r\n"
                    f'echo Could not rename the current application folder.>>"{log_path}"\r\n'
                    ":update_failed\r\n"
                    f'start "" "{app_dir}\\{UPDATE_EXECUTABLE_NAME}" --update-failed\r\n'
                    f'rmdir /S /Q "{extraction_dir}"\r\n'
                    f'del /Q "{staged_path}"\r\n'
                    'del /Q "%~f0"\r\n'
                )
            else:
                with open(staged_path, "rb") as installer:
                    if installer.read(2) != b"MZ":
                        raise ValueError("The downloaded file is not a valid Windows executable.")

                backup_path = executable_path + ".update-backup"
                batch_paths = [executable_path, staged_path, backup_path, log_path]
                batch_paths = [path.replace("%", "%%") for path in batch_paths]
                app_path, download_path, backup_path, log_path = batch_paths
                script = (
                    "@echo off\r\n"
                    "setlocal\r\n"
                    f'>"{log_path}" echo Starting executable update\r\n'
                    ":wait_for_app\r\n"
                    f'tasklist /FI "PID eq {pid}" /NH | findstr /C:"{pid}" >nul\r\n'
                    "if not errorlevel 1 (timeout /t 1 /nobreak >nul & goto wait_for_app)\r\n"
                    f'copy /Y "{app_path}" "{backup_path}" >>"{log_path}" 2>&1\r\n'
                    "if errorlevel 1 goto update_failed\r\n"
                    f'copy /Y "{download_path}" "{app_path}" >>"{log_path}" 2>&1\r\n'
                    "if errorlevel 1 goto restore_backup\r\n"
                    f'start "" "{app_path}"\r\n'
                    f'del /Q "{download_path}"\r\n'
                    f'del /Q "{backup_path}"\r\n'
                    f'del /Q "{log_path}"\r\n'
                    'del /Q "%~f0"\r\n'
                    "exit /b 0\r\n"
                    ":restore_backup\r\n"
                    f'copy /Y "{backup_path}" "{app_path}" >>"{log_path}" 2>&1\r\n'
                    ":update_failed\r\n"
                    f'start "" "{app_path}" --update-failed\r\n'
                    f'del /Q "{download_path}"\r\n'
                    'del /Q "%~f0"\r\n'
                )
            with open(helper_path, "w", encoding="utf-8", newline="") as helper:
                helper.write(script)

            subprocess.Popen(
                ["cmd.exe", "/c", "start", "", "/min", helper_path],
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
            self.after(0, self.finish_update_and_exit, progress)
        except (OSError, requests.RequestException, ValueError, KeyError, RuntimeError, zipfile.BadZipFile) as error:
            if staged_path and os.path.exists(staged_path):
                try:
                    os.remove(staged_path)
                except OSError as cleanup_error:
                    error = RuntimeError(f"{error}\nCould not remove the temporary installer: {cleanup_error}")
            if extraction_dir and os.path.isdir(extraction_dir):
                try:
                    shutil.rmtree(extraction_dir)
                except OSError as cleanup_error:
                    error = RuntimeError(f"{error}\nCould not remove extracted update files: {cleanup_error}")
            self.after(0, self.show_update_install_error, progress, error)

    def finish_update_and_exit(self, progress):
        if progress.winfo_exists():
            progress.destroy()
        self.on_closing()

    def show_update_rollback_error(self):
        if self.winfo_exists():
            log_path = user_data_path("updates", "install_update.log")
            try:
                with open(log_path, "r", encoding="utf-8", errors="replace") as log_file:
                    details = log_file.read()[-3000:].strip()
            except OSError as error:
                details = f"Could not read the installer log: {error}"

            message = "The update could not be installed. The previous version was restored."
            if details:
                message += f"\n\nInstaller details:\n{details}"
            messagebox.showerror(
                "Update Failed",
                message,
                parent=self
            )

    def show_update_install_error(self, progress, error):
        if not self.winfo_exists():
            return
        if progress.winfo_exists():
            progress.destroy()
        messagebox.showerror("Update Failed", f"The update could not be installed:\n{error}")
        
    def logout(self):
        for widget in self.winfo_children():
            widget.destroy()
        self.withdraw()
        self.login_window = LoginPage(self)
        
    def has_internet_connection(self):
        try:
            socket.setdefaulttimeout(1)
            socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect(("8.8.8.8", 53))
            return True
        except OSError:
            return False
    # ----------------- Pages ----------------- #
    def create_home_page(self):
        self.home_frame = ctk.CTkFrame(self.main_frame)
        frame = self.home_frame
        
        self.up_icon = CTkImage(Image.open(resource_path("Image", "trend", "uptrend.png")), size=(50, 50))
        self.down_icon = CTkImage(Image.open(resource_path("Image", "trend", "downtrend.png")), size=(50, 50))
        
        frame.grid(row=0, column=0, sticky="nsew")
        frame.grid_rowconfigure(0, weight=0)  
        frame.grid_rowconfigure(1, weight=1)  
        frame.grid_columnconfigure(0, weight=1)
        
        # ---------------- TOP BAR (PROFILE AREA) ---------------- #
        top_bar = ctk.CTkFrame(frame, fg_color="transparent", height=60)
        top_bar.grid(row=0, column=0, sticky="ew", padx=0, pady=10)
        top_bar.grid_columnconfigure(0, weight=1)

        # Right-side container (for avatar + username)
        profile_frame = ctk.CTkFrame(top_bar, fg_color="transparent")
        profile_frame.grid(row=0, column=1, sticky="e", padx=10)
        try:
            avatar_img = Image.open(resource_path("Image", "avatar", "avatar1.png"))
            self.avatar = CTkImage(avatar_img, size=(40, 40))
        except:
            self.avatar = None

        self.avatar_label = ctk.CTkLabel(profile_frame, image=self.avatar, text="")
        self.avatar_label.pack(side="right", padx=(5, 0))
        self.avatar_label.bind("<Button-1>", self.open_profile_modal)

        # Username display (you can make this dynamic later)
        self.user_label = ctk.CTkLabel( profile_frame, text="Admin", font=ctk.CTkFont(size=14, weight="bold") )
        self.user_label.pack(side="right", padx=(0, 5))
        
        content = ctk.CTkFrame(frame, fg_color="transparent")
        content.grid(row=1, column=0, sticky="nsew")

        # 2 columns: left (main), right (calendar)
        content.grid_columnconfigure(0, weight=3)  # main content
        content.grid_columnconfigure(1, weight=0)  # calendar
        content.grid_rowconfigure(0, weight=1)
        
#-----------------Mao ning sa FIrst Row----------------------------------------------------------------------
        #-------LEFT SIDE ----------------------------
        left_frame = ctk.CTkFrame(content, fg_color="transparent")
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(10, 5), pady=(0, 5))
        left_frame.grid_rowconfigure(0, weight=0)
        left_frame.grid_rowconfigure(0, weight=0, minsize=0)
        left_frame.grid_columnconfigure(0, weight=1)
        
        try:
       
            hero_container = ctk.CTkFrame(left_frame, fg_color="transparent")
            hero_container.grid(row=0, column=0, sticky="n", pady=(0, 0))

            hero_img = Image.open(resource_path("Image", "dok", "dok.png"))
            hero_img = hero_img.crop(hero_img.getbbox())

            self.hero_image = CTkImage( light_image=hero_img, dark_image=hero_img, size=(850, 400) )

            hero_label = ctk.CTkLabel( hero_container, image=self.hero_image, text="" )
            hero_label.pack()

            self.visits_title = ctk.CTkLabel( hero_label, text="Visits for Today", font=ctk.CTkFont(size=28, weight="bold"),  text_color=("black", "white"), fg_color="#0086fe" )
            self.visits_title.place(x=40, y=40)
            
            count = self.get_today_patient_count()
            
            self.visits_count = ctk.CTkLabel( hero_label, text=str(count), font=ctk.CTkFont(size=72, weight="bold"),  text_color=("black", "white"), fg_color="#0091fe" ) 
            self.visits_count.place(x=40, y=90)
            self.register_refresh(self.update_visits_count)
            
        except Exception as e:
            print("Hero image load error:", e)
        
#--------------------------RIGHT SIDE  ANG CALENDAR --------------------------------
        right_frame = ctk.CTkFrame(content, corner_radius=15, fg_color="transparent")
        right_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 10), pady=10)
        self.create_modern_calendar(right_frame)
        right_frame.grid_columnconfigure(0, weight=1)
        
#-------------------------------------- Mao ning sa Second row   ------------------------------------------------------
        bottom_row = ctk.CTkFrame(content, fg_color="transparent")
        bottom_row.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=(10, 10), pady=(10, 10))

        content.grid_rowconfigure(1, weight=1)
        content.grid_columnconfigure(0, weight=3)
        content.grid_columnconfigure(1, weight=1)
        
#------------------------------sa Left Frame mao ning Patient List------------------------------------------------------------------------
        today_left = ctk.CTkFrame(bottom_row, corner_radius=15)
        today_left.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        bottom_row.grid_columnconfigure(0, weight=1)
        
        content_area = ctk.CTkFrame(today_left, fg_color="transparent")
        content_area.pack(fill="both", expand=True, padx=10, pady=10)

        content_area.grid_columnconfigure(0, weight=4)  # LEFT
        content_area.grid_columnconfigure(1, weight=1)  # RIGHT
        content_area.grid_rowconfigure(0, weight=1)
        
        patient_section = ctk.CTkFrame(content_area, fg_color="transparent")
        patient_section.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        # HEADER (THIS STAYS LEFT ONLY)
        header = ctk.CTkFrame(patient_section, fg_color="transparent")
        header.pack(fill="x", padx=15, pady=(10, 5))

        ctk.CTkLabel( header, text="Patient List", font=ctk.CTkFont(size=18, weight="bold") ).pack(side="left")

        filter_btn = ctk.CTkButton( header, text="Today ▼", width=120, height=28 )
        filter_btn.pack(side="right", padx=(0, 10))

        filter_menu = ctk.CTkFrame(patient_section, fg_color="transparent", corner_radius=8)
        filter_menu.place(in_=header, relx=1.0, y=35, anchor="ne")

        def toggle_menu():
            if filter_menu.winfo_ismapped():
                filter_menu.place_forget()
            else:
                filter_menu.place(in_=header, relx=1.0, y=35, anchor="ne")
                filter_menu.lift()

        def set_filter(value):
            self.current_filter = value
            filter_btn.configure(text=value + " ▼")
            filter_menu.place_forget()
            load_patients()

        def make_filter_item(parent, text, value):
            lbl = ctk.CTkLabel(parent, text=text, fg_color="transparent", cursor="hand2")
            lbl.pack(padx=10, pady=5, anchor="w")
            lbl.bind("<Button-1>", lambda e: set_filter(value))

        make_filter_item(filter_menu, "Today", "Today")
        make_filter_item(filter_menu, "This Week", "This Week")
        make_filter_item(filter_menu, "Two Weeks Ago", "Two Weeks Ago")

        filter_btn.configure(command=toggle_menu)

        self.patient_list_frame = ctk.CTkScrollableFrame( patient_section, fg_color="transparent" )
        self.patient_list_frame.pack(fill="both", expand=True, padx=10, pady=10)

        performance_frame = ctk.CTkFrame(content_area, corner_radius=12)
        performance_frame.grid(row=0, column=1, sticky="nsw", padx=(10, 10))
        # performance_frame.grid(row=0, column=1, sticky="nsew")
        ctk.CTkLabel( performance_frame, text="Patient Analysis", font=ctk.CTkFont(size=18, weight="bold") ).pack(anchor="w", padx=15, pady=(15, 10))

        card1 = ctk.CTkFrame(performance_frame, corner_radius=12)
        card1.pack(fill="x", padx=12, pady=8)
        
#-------------------------- code para sa New Patients for This Month(Compare to Previous Month)----------------------
        self.up_icon = CTkImage( light_image=Image.open(resource_path("Image", "trend", "uptrend.png")), dark_image=Image.open(resource_path("Image", "trend", "uptrend.png")), size=(28, 28), )
        self.down_icon = CTkImage( light_image=Image.open(resource_path("Image", "trend", "downtrend.png")), dark_image=Image.open(resource_path("Image", "trend", "downtrend.png")), size=(28, 28), )

        query_prev_month = """ SELECT COUNT(DISTINCT CONCAT(first_name, ' ', middle_initial, ' ', last_name)) FROM patients WHERE date_of_visit >= DATE_SUB(DATE_FORMAT(CURDATE(), '%Y-%m-01'), INTERVAL 1 MONTH) AND date_of_visit < DATE_FORMAT(CURDATE(), '%Y-%m-01') """

        query_new_patients = """ SELECT COUNT(DISTINCT CONCAT(first_name, ' ', middle_initial, ' ', last_name)) FROM patients WHERE date_of_visit >= DATE_FORMAT(CURDATE(), '%Y-%m-01') AND date_of_visit < DATE_ADD(DATE_FORMAT(CURDATE(), '%Y-%m-01'), INTERVAL 1 MONTH) """

        ctk.CTkLabel( card1, text="New Patients for This Month (Compare to Previous Month)", font=ctk.CTkFont(size=14), ).pack(anchor="w", padx=12, pady=(10, 0))

        row = ctk.CTkFrame(card1, fg_color="transparent")
        row.pack(anchor="w", padx=12, pady=(0, 10))

        self.new_patients_value_label = ctk.CTkLabel( row, text="0", font=ctk.CTkFont(size=28, weight="bold"), )
        self.new_patients_value_label.pack(side="left")

        # Create once; show/hide on refresh
        self.new_patients_trend_label = ctk.CTkLabel( row, image=None, text="", )
        self.new_patients_trend_label.pack_forget()

        def update_new_patients_card():
            # If widget is already destroyed (page closed), do nothing
            if not getattr(self, "new_patients_value_label", None):
                return
            if not self.new_patients_value_label.winfo_exists():
                return

            try:
                self.cursor.execute(query_prev_month)
                prev_patients_count = self.cursor.fetchone()[0] or 0

                self.cursor.execute(query_new_patients)
                new_patients_count = self.cursor.fetchone()[0] or 0

                self.new_patients_value_label.configure(text=str(new_patients_count))

                if new_patients_count > prev_patients_count:
                    trend_icon = self.up_icon
                elif new_patients_count < prev_patients_count:
                    trend_icon = self.down_icon
                else:
                    trend_icon = None

                if trend_icon is None:
                    self.new_patients_trend_label.configure(image=None)
                    self.new_patients_trend_label.pack_forget()
                else:
                    self.new_patients_trend_label.configure(image=trend_icon, text="")
                    if not self.new_patients_trend_label.winfo_ismapped():
                        self.new_patients_trend_label.pack(side="left", padx=(10, 0))

            except Exception as e:
                print("New patients card refresh error:", e)

        # initial fill
        update_new_patients_card()

        # refresh when forms submit
        self.register_refresh(update_new_patients_card)

#------------------------------------- Heart Rate ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
        card2 = ctk.CTkFrame(performance_frame, corner_radius=12)
        card2.pack(fill="x", padx=12, pady=8)
        header_frame = ctk.CTkFrame(card2, fg_color="transparent")
        header_frame.pack(fill="x", padx=12, pady=(10, 5))

        ctk.CTkLabel( header_frame, text="BP Alert (This Week)", font=ctk.CTkFont(size=14) ).pack(side="left")

        self.bp_alert_var = ctk.StringVar(value="High BP")
        bp_dropdown = ctk.CTkOptionMenu( header_frame, variable=self.bp_alert_var, values=["High BP", "Low BP"], width=120, command=self.update_bp_alert_card )
        bp_dropdown.pack(side="right")

        self.bp_alert_content = ctk.CTkFrame(card2, fg_color="transparent")
        self.bp_alert_content.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        
        self.update_bp_alert_card("High BP")
#--------------------------------------------------------------------------------------------------------------------------------
        self.current_filter = "Today"
        border_colors = [
            "#FF6B6B", "#4ECDC4", "#45B7D1", "#FFA07A",
            "#98D8C8", "#F7DC6F", "#BB8FCE", "#5DADE2",
            "#58D68D", "#EC7063", "#AF7AC5", "#F5B041"
        ]
        
        def load_patients():
            for w in self.patient_list_frame.winfo_children():
                w.destroy()

            today = datetime.now().date()

            if self.current_filter == "Today":
                start_date = today
                end_date = today
            elif self.current_filter == "This Week":
                # Match report_page.py logic: week starts on Monday
                start_date = today - timedelta(days=today.weekday())
                end_date = start_date + timedelta(days=6)
            elif self.current_filter == "Two Weeks Ago":
                # Previous calendar week (Mon-Sun)
                start_date = today - timedelta(days=today.weekday()) - timedelta(days=7)
                end_date = start_date + timedelta(days=6)
            else:
                start_date = None
                end_date = None

            if start_date is not None:
                query = """
                    SELECT id, profile_image, first_name, middle_initial, last_name, date_of_visit
                    FROM patients
                    WHERE DATE(date_of_visit) BETWEEN %s AND %s
                    ORDER BY date_of_visit DESC
                """
                self.cursor.execute(query, (start_date, end_date))
            else:
                query = """
                    SELECT id, profile_image, first_name, middle_initial, last_name, date_of_visit
                    FROM patients
                    ORDER BY date_of_visit DESC
                """
                self.cursor.execute(query)

            rows = self.cursor.fetchall()
            if not rows:
                msg_map = { "Today": "No Patient for Today", "This Week": "No Patient in This Week", "Two Weeks Ago": "No Patient in the past two Weeks" }
                message = msg_map.get(self.current_filter, "No Patient Found")

                empty_label = ctk.CTkLabel( self.patient_list_frame, text=message, font=ctk.CTkFont(size=16, weight="bold"), text_color="gray" )
                empty_label.pack(pady=20)
                return
            
            def make_circle_image(img_path, size=(45, 45), border_color="#4ECDC4", border_width=4):
                total_size = (size[0] + border_width * 2, size[1] + border_width * 2)

                img = Image.open(img_path).convert("RGBA")
                img = img.resize(size, Image.Resampling.LANCZOS)

                mask = Image.new("L", (size[0]*4, size[1]*4), 0)
                draw = ImageDraw.Draw(mask)
                draw.ellipse((0, 0, size[0]*4, size[1]*4), fill=255)
                mask = mask.resize(size, Image.Resampling.LANCZOS)

                circular_img = Image.new("RGBA", size)
                circular_img.paste(img, (0, 0), mask)

                border = Image.new("RGBA", total_size, (0, 0, 0, 0))
                draw = ImageDraw.Draw(border)
                draw.ellipse( (0, 0, total_size[0], total_size[1]), fill=border_color )
                border.paste(circular_img, (border_width, border_width), circular_img)

                return border
            
            for pid, img_file, first, middle, last, data_of_visit in rows:
                if isinstance(img_file, (bytes, bytearray)):
                    img_file = img_file.decode()

                full_name = f"{first} {middle}. {last}"
                visit_time = "N/A"
                if data_of_visit:
                    dt = datetime.strptime(str(data_of_visit), "%Y-%m-%d %H:%M:%S")
                    visit_time = dt.strftime("%I:%M %p")   # 09:00 PM style
                row = ctk.CTkFrame(self.patient_list_frame, fg_color="transparent")
                row.pack(fill="x", pady=5)
                left = ctk.CTkFrame(row, fg_color="transparent")
                left.pack(side="left", padx=10)
                
                border_color = random.choice(border_colors)
                try:
                    patient_image_folder = user_data_path("PatientImages")
                    img_path = os.path.join(patient_image_folder, img_file)
                    img = make_circle_image( img_path, size=(50, 50), border_color=border_color, border_width=4 )
                    img = CTkImage(light_image=img, dark_image=img, size=(58, 58))
                except:
                    img = None
                avatar = ctk.CTkLabel( left, image=img, text="", fg_color="transparent" )
                avatar.pack(side="left")
                
                name_label = ctk.CTkLabel( row, text=full_name, font=ctk.CTkFont(size=14, weight="bold") )
                name_label.pack(side="left", padx=10)
                time_btn = ctk.CTkButton( row, text=visit_time, width=90, height=25, fg_color=border_color, hover_color=border_color, text_color=("white", "black"))
                time_btn.pack(side="right", padx=(0, 15))
                
#----------- ---------------- RIGHT FRAME mao ni ang Medical News Feed ---------------------------------
        right_feed = ctk.CTkFrame(bottom_row, corner_radius=15, fg_color="transparent")
        right_feed.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        bottom_row.grid_columnconfigure(1, weight=1)

        header2 = ctk.CTkFrame(right_feed, fg_color="transparent")
        header2.pack(fill="x", padx=15, pady=(10, 5))
        ctk.CTkLabel( header2, text="🧠 Daily Medical News", font=ctk.CTkFont(size=18, weight="bold") ).pack(side="left")
        news_frame = ctk.CTkScrollableFrame(right_feed, fg_color="transparent")
        news_frame.pack(fill="both", expand=True, padx=10, pady=10)
        self.news_images = []
        
        def display_news(articles):
            # Check if widget still exists before updating
            if not news_frame.winfo_exists():
                return
                
            self.news_images.clear()

            for w in news_frame.winfo_children():
                w.destroy()

            if not articles:
                show_offline_message()
                return

            for article in articles:
                card = ctk.CTkFrame(news_frame, corner_radius=12, fg_color="transparent")
                card.pack(fill="x", pady=6, padx=5)

                inner = ctk.CTkFrame(card, fg_color="transparent")
                inner.pack(fill="x", padx=10, pady=10)

                # Image
                if article["image_bytes"]:
                    try:
                        img_data = Image.open( BytesIO(article["image_bytes"]) ).convert("RGBA")
                        img_data = img_data.resize((70, 70))
                        img = CTkImage( light_image=img_data, dark_image=img_data, size=(70, 70) )
                        img_label = ctk.CTkLabel(inner, image=img, text="")
                        img_label.pack(side="left", padx=(0, 10))
                        img_label.image = img
                        self.news_images.append(img)

                    except:
                        pass

                text_frame = ctk.CTkFrame(inner, fg_color="transparent")
                text_frame.pack(side="left", fill="both", expand=True)

                link = article["link"]

                title_label = ctk.CTkLabel( text_frame, text=article["title"], fg_color="transparent", text_color=("black", "white"), anchor="w", justify="left", font=ctk.CTkFont(size=13, weight="bold"), cursor="hand2", )
                title_label.pack(fill="x", anchor="w")
                title_label.bind("<Button-1>", lambda e, url=link: webbrowser.open(url))

                summary = BeautifulSoup( article["summary"], "html.parser" ).get_text()
               
                ctk.CTkLabel( text_frame, text=summary[:140] + "...", wraplength=450, justify="left", anchor="w", ).pack(fill="x", anchor="w", pady=(2, 0))
        
        def show_offline_message():
            # Check if widget still exists before updating
            if not news_frame.winfo_exists():
                return
                
            for widget in news_frame.winfo_children():
                widget.destroy()

            offline_card = ctk.CTkFrame(news_frame, corner_radius=12)
            offline_card.pack(fill="x", padx=10, pady=20)

            ctk.CTkLabel(
                offline_card,
                text="🌐 Connect Internet to Load News",
                font=ctk.CTkFont(size=15, weight="bold"),
                text_color="gray"
            ).pack(pady=25)
            
        def fetch_news_data():
            urls = [
                "https://www.sciencedaily.com/rss/health_medicine.xml",
                "https://www.news-medical.net/tag/feed/Medical.xml",
                "https://www.who.int/rss-feeds/news-english.xml"
            ]

            headers = {"User-Agent": "Mozilla/5.0"}

            for url in urls:
                try:
                    feed = feedparser.parse(url)
                    if not feed.entries:
                        continue

                    articles = []

                    for entry in feed.entries[:10]:
                        article_url = getattr(entry, "link", "")
                        title = getattr(entry, "title", "No Title")
                        summary = getattr(entry, "summary", "")

                        img_url = None

                        if hasattr(entry, "media_content") and entry.media_content:
                            img_url = entry.media_content[0].get("url")

                        elif hasattr(entry, "media_thumbnail") and entry.media_thumbnail:
                            img_url = entry.media_thumbnail[0].get("url")

                        if not img_url and article_url:
                            try:
                                res = requests.get(article_url, headers=headers, timeout=3)
                                soup = BeautifulSoup(res.text, "html.parser")
                                tag = soup.find("meta", property="og:image")
                                if tag and tag.get("content"):
                                    img_url = tag["content"]
                            except:
                                pass

                        image_bytes = None
                        if img_url:
                            try:
                                img_res = requests.get(img_url, headers=headers, timeout=5)
                                image_bytes = img_res.content
                            except:
                                pass

                        articles.append({ "title": title, "summary": summary, "link": article_url, "image_bytes": image_bytes })

                    return articles

                except Exception:
                    continue

            return []   
        
        def load_news_in_background():
            try:
                news_data = fetch_news_data()

                if news_data:
                    if self.running and self.winfo_exists():
                        callback_id = self.after(0, lambda: display_news(news_data))
                        if callback_id:
                            self.after_ids.append(callback_id)
                    self.news_loaded = True
                else:
                    if self.running and self.winfo_exists():
                        callback_id = self.after(0, show_offline_message)
                        if callback_id:
                            self.after_ids.append(callback_id)
                    self.news_loaded = False

            except Exception:
                if self.running and self.winfo_exists():
                    callback_id = self.after(0, show_offline_message)
                    if callback_id:
                        self.after_ids.append(callback_id)
                self.news_loaded = False  
                 
        def auto_refresh_news():
            if not self.running:
                 return
            try:
                if not self.winfo_exists():
                    return
                online = self.has_internet_connection()
            except:
                online = False

            if online:
                if not self.news_loaded:
                    threading.Thread( target=load_news_in_background, daemon=True ).start()
            else:
                self.news_loaded = False
                if self.running and self.winfo_exists():
                    callback_id = self.after(0, show_offline_message)
                    if callback_id:
                        self.after_ids.append(callback_id)

            # Only schedule next refresh if window still exists and app is running
            if self.running and self.winfo_exists():
                callback_id = self.after(10000, lambda: threading.Thread( target=auto_refresh_news, daemon=True ).start())
                if callback_id:
                    self.after_ids.append(callback_id)
 
            
        load_patients()
        self.refresh_patient_list = load_patients
        self.load_profile()
        if self.running and self.winfo_exists():
            callback_id = self.after(100, lambda: threading.Thread( target=auto_refresh_news, daemon=True ).start())
            if callback_id:
                self.after_ids.append(callback_id)
        self.pages["Home"] = frame
        
    def update_bp_alert_card(self, selection):
        for widget in self.bp_alert_content.winfo_children():
            widget.destroy()

        try:
            today = datetime.now().date()
            # Sunday-Saturday week range
            start_date = today - timedelta(days=(today.weekday() + 1) % 7)
            end_date = start_date + timedelta(days=6)

            self.cursor.execute(
                """
                SELECT profile_image, first_name, middle_initial, last_name, bp
                FROM patients
                WHERE DATE(date_of_visit) BETWEEN %s AND %s
                  AND bp IS NOT NULL AND bp != ''
                """,
                (start_date, end_date),
            )
            rows = self.cursor.fetchall()

            selected_patient = None
            selected_value = None

            for row in rows:
                profile_image, first, middle, last, bp = row

                try:
                    systolic = int(str(bp).split('/')[0])

                    if selection == "High BP":
                        if systolic >= 140:
                            if selected_value is None or systolic > selected_value:
                                selected_value = systolic
                                selected_patient = row

                    elif selection == "Low BP":
                        if systolic < 90:
                            if selected_value is None or systolic < selected_value:
                                selected_value = systolic
                                selected_patient = row
                except:
                    continue

            if not selected_patient:
                ctk.CTkLabel( self.bp_alert_content, text="All Patients are fine", text_color="gray", font=ctk.CTkFont(size=14, weight="bold") ).pack(pady=20)
                return

            profile_image, first, middle, last, bp = selected_patient

            info_frame = ctk.CTkFrame(self.bp_alert_content, fg_color="transparent")
            info_frame.pack(fill="x")

            # Avatar
            try:
                if isinstance(profile_image, bytes):
                    profile_image = profile_image.decode()

                patient_image_folder = user_data_path("PatientImages")
                img_path = os.path.join(patient_image_folder, profile_image)

                img = Image.open(img_path)
                avatar = CTkImage(light_image=img, dark_image=img, size=(50, 50))

                avatar_label = ctk.CTkLabel(info_frame, image=avatar, text="")
                avatar_label.image = avatar
                avatar_label.pack(side="left", padx=(0, 10))
            except:
                ctk.CTkLabel( info_frame, text="👤", font=ctk.CTkFont(size=30) ).pack(side="left", padx=(0, 10))
            # Name
            name_frame = ctk.CTkFrame(info_frame, fg_color="transparent")
            name_frame.pack(side="left", expand=True, fill="x")

            full_name = f"{first} {middle}. {last}"
            ctk.CTkLabel( name_frame, text=full_name, font=ctk.CTkFont(size=13, weight="bold") ).pack(anchor="w")

            ctk.CTkLabel( name_frame, text=f"{selection} this week", font=ctk.CTkFont(size=11), text_color="gray" ).pack(anchor="w")

            # BP value
            color = "#e74c3c" if selection == "High BP" else "#3498db"

            ctk.CTkLabel( info_frame, text=bp, font=ctk.CTkFont(size=24, weight="bold"), text_color=color ).pack(side="right")

        except Exception as e:
            print("BP alert error:", e)   
            
    def register_refresh(self, callback):
        self.refresh_callbacks.append(callback)

    def notify_refresh(self):
        for cb in self.refresh_callbacks:
            cb()
            
    def update_visits_count(self):
        conn = mysql.connector.connect( host="localhost", user="root", password="root123", database="clinic_db" )
        cursor = conn.cursor()
        cursor.execute(""" SELECT COUNT(*) FROM patients WHERE DATE(date_of_visit) = CURDATE() """)

        count = cursor.fetchone()[0]
        cursor.close()
        conn.close()

        self.visits_count.configure(text=str(count))  
            
    def get_today_patient_count(self):
        try:
            query = """ SELECT COUNT(*) FROM patients WHERE DATE(date_of_visit) = CURDATE() """
            self.cursor.execute(query)
            result = self.cursor.fetchone()
            return result[0] if result else 0
        except Exception as e:
            print("Count error:", e)
            return 0   
           
    def load_profile(self):
        try:
            self.cursor.execute("SELECT name, avatar FROM user_profile LIMIT 1")
            result = self.cursor.fetchone()

            if result:
                name, avatar = result
                self.user_label.configure(text=name)

                path = os.path.join(resource_path("Image", "avatar"), avatar)

                img = Image.open(path)
                self.avatar = CTkImage(img, size=(40, 40))
                self.avatar_label.configure(image=self.avatar)
        except Exception as e:
            print("Profile load error:", e)
            
    def open_profile_modal(self, event=None):
        modal = ctk.CTkToplevel(self)
        modal.title("User Profile")
        modal.geometry("400x450")
        modal.resizable(False, False)
        # center
        modal.update_idletasks()
        x = (modal.winfo_screenwidth() // 2) - 200
        y = (modal.winfo_screenheight() // 2) - 225
        modal.geometry(f"400x450+{x}+{y}")

        modal.grab_set()

        # ---------- NAME ----------
        name_entry = ctk.CTkEntry(modal, width=200)
        try:
            self.cursor.execute("SELECT name FROM user_profile LIMIT 1")
            result = self.cursor.fetchone()
            if result and result[0]:
                name_entry.insert(0, result[0])  
            else:
                name_entry.insert(0, "Admin")   
        except:
            name_entry.insert(0, "Admin")

        name_entry.pack(pady=10)

        # ---------- AVATAR PREVIEW ----------
        preview_label = ctk.CTkLabel(modal, text="")
        preview_label.pack(pady=10)

        avatar_folder = resource_path("Image", "avatar")
        avatars = []
        selected = {"file": None}

        def load_avatar(file):
            img = Image.open(file)
            img = CTkImage(img, size=(70, 70))
            preview_label.configure(image=img)
            preview_label.image = img
            selected["file"] = file
        # ---------- AVATAR LIST ----------
        list_frame = ctk.CTkScrollableFrame(modal, width=320, height=120)
        list_frame.pack(pady=10)
        row = 0
        col = 0
        for file in os.listdir(avatar_folder):
            if file.endswith(".png") or file.endswith(".jpg"):
                path = os.path.join(avatar_folder, file)
                img = Image.open(path)
                img = CTkImage(img, size=(50, 50))
                btn = ctk.CTkButton( list_frame, image=img, text="", width=70, height=70, command=lambda p=path: load_avatar(p) )
                btn.grid(row=row, column=col, padx=5, pady=5)
                col += 1
                if col == 4:   
                    col = 0
                    row += 1

        # ---------- SAVE BUTTON ----------
        def save_profile():
            name = name_entry.get()
            avatar = selected["file"]

            if not avatar:
                return

            avatar_name = os.path.basename(avatar)

            # SAVE TO MYSQL
            self.cursor.execute(""" CREATE TABLE IF NOT EXISTS user_profile ( id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(100), avatar VARCHAR(255) ) """)

            self.cursor.execute("DELETE FROM user_profile")
            self.cursor.execute( "INSERT INTO user_profile (name, avatar) VALUES (%s, %s)", (name, avatar_name) )
            self.conn.commit()

            # UPDATE UI
            self.user_label.configure(text=name)

            img = Image.open(avatar)
            self.avatar = CTkImage(img, size=(40, 40))
            self.avatar_label.configure(image=self.avatar)

            modal.destroy()

        save_btn = ctk.CTkButton(modal, text="Set as Default Avatar", command=save_profile)
        save_btn.pack(pady=20)

    def create_modern_calendar(self, parent):
        cal_frame = ctk.CTkFrame(parent, corner_radius=15)
        cal_frame.pack(fill="x", padx=10, pady=10)

        self.current_date = datetime.now()

        # ---------- HEADER ----------
        header = ctk.CTkFrame(cal_frame, fg_color="transparent")
        header.pack(fill="x", pady=(10, 5))

        def update_calendar():
            month_label.configure(
                text=self.current_date.strftime("%B - %Y")
            )
            draw_days()

        def prev_month():
            month = self.current_date.month - 1 or 12
            year = self.current_date.year - 1 if self.current_date.month == 1 else self.current_date.year
            self.current_date = self.current_date.replace(year=year, month=month)
            update_calendar()

        def next_month():
            month = self.current_date.month + 1 if self.current_date.month < 12 else 1
            year = self.current_date.year + 1 if self.current_date.month == 12 else self.current_date.year
            self.current_date = self.current_date.replace(year=year, month=month)
            update_calendar()

        ctk.CTkButton(header, text="◀", width=40, command=prev_month).pack(side="left", padx=10)

        month_label = ctk.CTkLabel( header, text="", font=ctk.CTkFont(size=18, weight="bold") )
        month_label.pack(side="left", expand=True)

        ctk.CTkButton(header, text="▶", width=40, command=next_month).pack(side="right", padx=10)

        # ---------- DAYS LABEL ----------
        days_frame = ctk.CTkFrame(cal_frame, fg_color="transparent")
        days_frame.pack(fill="x")

        days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]

        for i, d in enumerate(days):
            lbl = ctk.CTkLabel(days_frame, text=d)
            lbl.grid(row=0, column=i, padx=5, pady=5, sticky="nsew")
            days_frame.grid_columnconfigure(i, weight=1)

        # ---------- DATES GRID ----------
        dates_frame = ctk.CTkFrame(cal_frame, fg_color="transparent")
        dates_frame.pack(fill="x")

        def draw_days():
            for widget in dates_frame.winfo_children():
                widget.destroy()

            calendar.setfirstweekday(6)  # 6 = Sunday
            cal = calendar.monthcalendar(self.current_date.year, self.current_date.month)
            today = datetime.now()

            for r, week in enumerate(cal):
                for c, day in enumerate(week):
                    if day == 0:
                        continue

                    is_today = ( day == today.day and self.current_date.month == today.month and self.current_date.year == today.year )
                    btn = ctk.CTkButton( dates_frame, text=str(day), width=40, height=40, corner_radius=10,  fg_color="#1f6aa5" if is_today else ("#E5E5E5", "#2B2B2B"), hover_color="#144a75" if is_today else ("#D5D5D5", "#3A3A3A"), text_color=("black", "white") )
                    btn.grid(row=r, column=c, padx=5, pady=5, sticky="nsew")

            for i in range(7):
                dates_frame.grid_columnconfigure(i, weight=1)
        update_calendar()  
    
    
        
    def create_settings_page(self):
        self.pages["Settings"] = SettingsPage(self.main_frame)
        self.pages["Settings"].grid(row=0, column=0, sticky="nsew")

    def show_page(self, name):
        if name not in self.pages:

            if name == "User_Data":
                self.pages[name] = DataPage(self.main_frame, app=self)
            elif name == "Home":
                self.refresh_patient_list()
                self.update_visits_count()

            elif name == "Forms":
               
                if "Medicine" not in self.pages:
                     self.pages["Medicine"] = MedicinePage(self.main_frame)
                     self.pages["Medicine"].grid(row=0, column=0, sticky="nsew")
                     
                self.pages[name] = FormsPage( self.main_frame, app=self, data_page=self.pages.get("User_Data"), medicine_page=self.pages.get("Medicine") )

            elif name == "Prescription":
                
                if "Forms" not in self.pages:
                    self.pages["Forms"] = FormsPage(self.main_frame, data_page=self.pages.get("User_Data"))
                forms_page = self.pages["Forms"]
                self.pages[name] = PrescriptionPage( self.main_frame, self.cursor, self.conn, forms_page=forms_page )

                self.forms_page = self.pages["Forms"]
                self.prescription_page = self.pages["Prescription"]

                self.forms_page.prescription_page = self.prescription_page
                self.prescription_page.forms_page = self.forms_page
                
            elif name == "Medicine":
                self.pages[name] = MedicinePage(self.main_frame)
                self.pages[name].grid(row=0, column=0, sticky="nsew")

            elif name == "Report":
                self.pages[name] = ReportPage(self.main_frame, self.cursor, self.conn)

            elif name == "Settings":
                self.pages[name] = SettingsPage(self.main_frame)

            # place it in UI
            self.pages[name].grid(row=0, column=0, sticky="nsew")

        # hide all pages
        for page in self.pages.values():
            page.grid_remove()

        # show selected page
        self.pages[name].grid(row=0, column=0, sticky="nsew")
        if name == "Medicine":
            self.pages[name].after_idle(self.pages[name].refresh_table_layout)

        if name == "Report" and hasattr(self.pages[name], "force_refresh"):
            self.pages[name].force_refresh()

        self.theme_btn.configure(text=self.get_next_theme_text())


if __name__ == "__main__":
    app = App()
    app.mainloop()
