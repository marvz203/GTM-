import customtkinter as ctk
from forms import FormsPage
from data_window import DataPage
from prescription import PrescriptionPage
from medicine_page import MedicinePage
from settings_page import SettingsPage
from report_page import ReportPage
from customtkinter import CTkImage
from PIL import Image 
from tkinter import messagebox
import mysql.connector
from paths import resource_path

class LoginPage(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)

        import os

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
            messagebox.showerror("Database Error", f"Failed to connect:\n{e}")
            return

        self.parent = parent
        self.title("Login")
        self.geometry("1000x500")
        self.resizable(False, False)

        # Center window
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (1000 // 2)
        y = (self.winfo_screenheight() // 2) - (500 // 2)
        self.geometry(f"1000x500+{x}+{y}")

        self.grab_set()

        # ---------------- GRID ---------------- #
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ---------------- LEFT (BACKGROUND) ---------------- #
        self.left_frame = ctk.CTkFrame(self, corner_radius=0)
        self.left_frame.grid(row=0, column=0, sticky="nsew")

        try:
            bg = Image.open(resource_path("Image", "LOGO.png"))
            self.bg_img = CTkImage(light_image=bg, dark_image=bg, size=(500, 500))
            ctk.CTkLabel(self.left_frame, image=self.bg_img, text="").place(relwidth=1, relheight=1)
        except:
            self.left_frame.configure(fg_color="#1f6aa5")

        # ---------------- RIGHT ---------------- #
        self.right_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.right_frame.grid(row=0, column=1, sticky="nsew")

        container = ctk.CTkFrame(self.right_frame, fg_color="transparent")
        container.place(relx=0.5, rely=0.5, anchor="center")

        # ---------------- GLASS CARD ---------------- #
        card = ctk.CTkFrame( container, width=360, height=420, corner_radius=20, fg_color=("white", "#2b2b2b"), border_width=1, border_color=("gray80", "gray30") )
        card.pack()
        card.pack_propagate(False)

        # Title
        ctk.CTkLabel( card, text="Login", font=ctk.CTkFont(size=30, weight="bold") ).pack(pady=(5, 15))

        # ---------------- USERNAME ---------------- #
        self.username_entry = ctk.CTkEntry(card, placeholder_text="Username", width=260)
        self.username_entry.pack(pady=10)

        # ---------------- PASSWORD ---------------- 
        pass_frame = ctk.CTkFrame(card, fg_color="transparent")
        pass_frame.pack(pady=10)

        # Container for input + eye button
        input_frame = ctk.CTkFrame(pass_frame, fg_color="transparent")
        input_frame.pack()

        self.password_entry = ctk.CTkEntry( input_frame, placeholder_text="Password", show="*", width=260, height=35 )
        self.password_entry.pack()
        
        # Bind Enter key to login
        self.password_entry.bind("<Return>", lambda e: self.login())

        # 👁 BUTTON INSIDE ENTRY (overlay style)
        self.show_password = False

        self.eye_btn = ctk.CTkButton( input_frame, text="👁", width=30, height=28, fg_color="transparent", command=self.toggle_password )

        # place INSIDE the entry (right side)
        self.eye_btn.place(relx=0.93, rely=0.5, anchor="center")

        # ---------------- LOGIN BUTTON ---------------- #
        self.login_btn = ctk.CTkButton( card, text="Login", width=260, height=40, command=self.login )
        self.login_btn.pack(pady=15)

        # Message
        self.message = ctk.CTkLabel(card, text="", text_color="red")
        self.message.pack()

        # ---------------- LOAD REMEMBERED USER ---------------- #
        if os.path.exists("remember.txt"):
            with open("remember.txt", "r") as f:
                saved_user = f.read().strip()
                self.username_entry.insert(0, saved_user)


    # 👁 TOGGLE PASSWORD
    def toggle_password(self):
        self.show_password = not self.show_password
        self.password_entry.configure(show="" if self.show_password else "*")

        # optional: change icon
        self.eye_btn.configure(text="🙈" if self.show_password else "👁")

    def login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()

        cursor = self.parent.cursor

        cursor.execute(
            "SELECT * FROM users WHERE username=%s AND password=%s",
            (username, password)
        )
        result = cursor.fetchone()

        if result:
            self.destroy()
            self.parent.deiconify()
            self.parent.update_idletasks()
            self.parent.state("zoomed")
            self.parent.after(50, self.parent.build_ui)
        else:
            self.message.configure(text="Invalid username or password")