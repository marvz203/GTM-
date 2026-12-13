import customtkinter as ctk
from customtkinter import CTkLabel, CTkImage, CTkButton
import tkinter as tk
import tkinter.font as tkFont 
import mysql.connector
import re, random, io, subprocess, sys
import csv
from tkinter import filedialog, messagebox
from docx import Document
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas as pdf_canvas
import os
import tempfile
from datetime import date
from datetime import datetime
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
import random
from PIL import Image, ImageTk, ImageDraw
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
import cv2, threading


class DataPage(ctk.CTkFrame):
    def get_connection(self):
        return mysql.connector.connect(
    
            host="localhost",
            user="root",
            password="root123",
            database="clinic_db"
        )
        
    def __init__(self, parent, app=None):
        self.open_docs = {}
        self.after_ids = []  # Track all scheduled after() callbacks
        
        super().__init__(parent)
        self.app = app
        self.pack_propagate(False)
        self.poppins_regular = tkFont.Font(family="Poppins", size=20)
        self.poppins_bold = tkFont.Font(family="Poppins", size=20, weight="bold")
       
        self.current_page = 0
        self.rows_per_page = 10
        self.total_rows = 0
        self.search_query = ""
        self.selected_row_data = None
        self.selected_row_frame = None
        self.selected_row_id = None

        # ---------------- Top Bar (Search + Actions) ---------------- #
        top_bar = ctk.CTkFrame(self, fg_color="transparent")
        top_bar.pack(fill="x", padx=10, pady=5)
        # top_bar.grid_columnconfigure(0, weight=1)
        top_bar.grid_columnconfigure(0, weight=0)  # Search bar
        top_bar.grid_columnconfigure(1, weight=0)  # Search label
        top_bar.grid_columnconfigure(2, weight=1)  # Spacer (pushes buttons right)
        top_bar.grid_columnconfigure(3, weight=0)  # Buttons
        
        self.search_var = tk.StringVar()
        placeholder = "Search by Name (First Last MI Birthday)"

        self.search_entry = ctk.CTkEntry(top_bar,textvariable=self.search_var,font=ctk.CTkFont(size=14),width=420)
        self.search_entry.grid(row=0, column=0, sticky="w", padx=(0, 5))
        search_label = ctk.CTkLabel(top_bar, text="Search", font=ctk.CTkFont(size=20, weight="bold"))
        search_label.grid(row=0, column=1, sticky="w", padx=(0, 10))
        
        spacer = ctk.CTkLabel(top_bar, text="")  # empty label to take extra space
        spacer.grid(row=0, column=2, sticky="ew")

        def update_placeholder_color():
            mode = ctk.get_appearance_mode()
            if self.search_var.get() == "" or self.search_var.get() == placeholder:
                color = "#aaaaaa" if mode == "Dark" else "#555555"
                self.search_entry.configure(text_color=color)
        
        def focus_in(event):
            if self.search_var.get() == placeholder:
                self.search_entry.delete(0, "end")
                # normal text color for typing
                mode = ctk.get_appearance_mode()
                self.search_entry.configure(text_color="#ffffff" if mode=="Dark" else "#000000")

        def focus_out(event):
            if self.search_var.get() == "":
                self.search_entry.insert(0, placeholder)
                update_placeholder_color()

        # Initial placeholder
        self.search_entry.insert(0, placeholder)
        update_placeholder_color()

        self.search_entry.bind("<FocusIn>", focus_in)
        self.search_entry.bind("<FocusOut>", focus_out)
            
        self.search_entry.grid(row=0, column=0, sticky="w", padx=(0, 10))
        self.search_entry.bind("<KeyRelease>", self.perform_search)

        btn_font = ctk.CTkFont(size=15, weight="bold",family="Poppins")

        self.update_btn = ctk.CTkButton(top_bar, text="👁️ View",width=110, height=38,font=btn_font,state="disabled",fg_color="#2980b9", command=self.update_record)
        self.update_btn.grid(row=0, column=3, padx=5)

        # self.delete_btn = ctk.CTkButton(top_bar, text="🗑️ Delete",width=110, height=38,font=btn_font,fg_color="#c0392b",hover_color="#e74c3c",state="disabled",command=self.confirm_delete)
        # self.delete_btn.grid(row=0, column=4, padx=5)

        # ---------------- Title ---------------- #
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.pack(fill="x", pady=10, padx=10)

        # 3 columns: left (empty), center (title), right (filter)
        title_frame.grid_columnconfigure(0, weight=1)
        title_frame.grid_columnconfigure(1, weight=1)
        title_frame.grid_columnconfigure(2, weight=1)

        # CENTER: Title
        ctk.CTkLabel(title_frame,text="Patient Records",font=ctk.CTkFont(size=28, weight="bold", family="Poppins")).grid(row=0, column=1)
        # RIGHT: Sort dropdown
        self.sort_var = tk.StringVar(value="Sort By")
        sort_dropdown = ctk.CTkOptionMenu(
            title_frame,
            variable=self.sort_var,
            values=[
                "Date of Visit (Newest)",
                "Date of Visit (Oldest)",
                "Age (Ascending)",
                "Age (Descending)",
                "Alphabetical (A-Z)",
                "Alphabetical (Z-A)"
            ],
            command=self.apply_sort
        )
        sort_dropdown.grid(row=0, column=2, sticky="e")

        # ---------------- Table Container ---------------- #
        self.container = ctk.CTkFrame(self)
        self.container.pack(fill="both", expand=True, padx=10, pady=10)
        
        # ---------------- Header Canvas ---------------- #
        self.header_canvas = tk.Canvas(self.container,height=70,bg="#1f1f1f",highlightthickness=0)
        self.header_canvas.pack(fill="x", side="top")

        self.header_inner_frame = ctk.CTkFrame(self.header_canvas, corner_radius=0)
        self.header_window = self.header_canvas.create_window((0,0), window=self.header_inner_frame, anchor="nw")


        # Wrapper frame (IMPORTANT)
        self.table_frame = tk.Frame(self.container)
        self.table_frame.pack(fill="both", expand=True)

        # Canvas (LEFT SIDE)
        self.canvas = tk.Canvas(self.table_frame,bg="#1f1f1f",highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)

        # Vertical Scrollbar (RIGHT SIDE — independent)
        self.v_scroll = tk.Scrollbar(self.table_frame,orient="vertical",command=self.canvas.yview)
        self.v_scroll.pack(side="right", fill="y")

        self.canvas.configure(yscrollcommand=self.v_scroll.set)

        # Horizontal Scrollbar (BOTTOM — independent)
        self.h_scroll = tk.Scrollbar(self.container,orient="horizontal",command=self.canvas.xview)
        self.h_scroll.pack(side="bottom", fill="x")

        # ---------------- Smooth horizontal scroll ----------------
        self.h_scroll.configure(command=lambda *args: (self.canvas.xview(*args), self.header_canvas.xview(*args)))
        self.canvas.configure(xscrollcommand=self.h_scroll.set)
        self.header_canvas.configure(xscrollcommand=self.h_scroll.set)

        # Scroll frame inside canvas
        self.scroll_frame = ctk.CTkFrame(self.canvas)
        self.scroll_window = self.canvas.create_window((0, 0), window=self.scroll_frame, anchor="nw")

        self.canvas.bind("<Configure>", self.update_scroll_frame_height)
        
        # Mousewheel binding (ONLY after canvas exists)
        self.canvas.bind("<Enter>", lambda e=None: self.canvas.bind_all("<MouseWheel>", self._on_mousewheel))
        self.canvas.bind("<Leave>", lambda e=None: self.canvas.unbind_all("<MouseWheel>"))

        self.scroll_frame.bind("<Configure>",lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))

        # ---------------- Pagination ---------------- #
        self.pagination_frame = ctk.CTkFrame(self)
        self.pagination_frame.pack(pady=10)

        self.prev_btn = ctk.CTkButton( self.pagination_frame, text="⯇ Previous", font=ctk.CTkFont(size=16, weight="bold", family="Poppins"), width=140, height=50, command=self.prev_page )
        self.prev_btn.grid(row=0, column=0, padx=10)

        self.page_label = ctk.CTkLabel( self.pagination_frame, text="Page 1", font=ctk.CTkFont(size=16, weight="bold", family="Poppins") )
        self.page_label.grid(row=0, column=1, padx=10)

        self.next_btn = ctk.CTkButton( self.pagination_frame, text="Next ⯈", font=ctk.CTkFont(size=16, weight="bold"), width=140, height=50, command=self.next_page )
        self.next_btn.grid(row=0, column=2, padx=10)

        self.refresh_table()
        
        # Keyboard bindings
        # Bind arrow keys to the top-level window instead of CTkFrame
        self.winfo_toplevel().bind("<Up>", self.select_previous_row)
        self.winfo_toplevel().bind("<Down>", self.select_next_row)

        # Track visible rows
        self.visible_row_frames = []
        self.visible_row_data = []

    # ---------------- Cleanup on Close ---------------- #
    def on_closing(self):
        """Cancel all pending after() callbacks before window destruction"""
        for after_id in self.after_ids[:]:  # Use slice to avoid modification during iteration
            try:
                self.after_cancel(after_id)
            except:
                pass
        self.after_ids.clear()

    # ---------------- Pagination ---------------- #
    def prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self.refresh_table()

    def next_page(self):
        if (self.current_page + 1) * self.rows_per_page < self.total_rows:
            self.current_page += 1
            self.refresh_table()

    # ---------------- Search ---------------- #
    def perform_search(self, event=None):
        self.search_query = self.search_var.get().strip()
        self.current_page = 0
        self.refresh_table()

    # ---------------- Database ---------------- #
    def fetch_data(self):
        try:
            conn = mysql.connector.connect(
                host="localhost",
                user="root",
                password="root123",
                database="clinic_db"
            )
            cursor = conn.cursor()

            if self.search_query:
                query = """ SELECT * FROM patients WHERE CONCAT_WS( ' ', first_name, last_name, middle_initial ) LIKE %s ORDER BY id ASC """
                cursor.execute(query, (f"%{self.search_query}%",))
            else:
                cursor.execute("SELECT * FROM patients ORDER BY date_of_visit DESC")
                # cursor.execute("SELECT * FROM patients")

            rows = cursor.fetchall()
            cursor.close()
            conn.close()

            # --- Remove duplicates based on first_name, last_name, middle_initial ---
            unique_rows = []
            seen = set()
            for row in rows:
                key = (row[1], row[2], row[3])  # first_name, last_name, middle_initial
                if key not in seen:
                    seen.add(key)
                    unique_rows.append(row)

            return unique_rows

        except Exception as e:
            print("Database Error:", e)
            return []
    # ---------------- Table Rendering ---------------- #
    def on_row_enter(self, row_frame):
        if row_frame != self.selected_row_frame:
            row_frame.configure(fg_color=self.row_hover)

    def on_row_leave(self, row_frame):
        if row_frame != self.selected_row_frame:
            row_frame.configure(fg_color=self.row_bg)

    def refresh_table(self, reset_selection=True):
        if not reset_selection:
            self.selected_row_frame = None
        
        for widget in self.header_inner_frame.winfo_children():
            widget.destroy()
        self.row_bg = "transparent"
        self.row_hover = ("#979393", "#434c54")
        self.row_selected = ("#979393", "#434c54")
        
        self.canvas.delete("empty_msg")

        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        if reset_selection:
            self.selected_row_data = None
            self.selected_row_frame = None
            self.selected_row_id = None
            self.update_btn.configure(state="disabled")
            # self.delete_btn.configure(state="disabled")
            

        rows = self.fetch_data()
        #Para sorting
        if hasattr(self, "sort_option"):
            if self.sort_option == "Date of Visit (Newest)":
                rows.sort(key=lambda x: self.safe_date(x[18]), reverse=True)

            elif self.sort_option == "Date of Visit (Oldest)":
                rows.sort(key=lambda x: self.safe_date(x[18]), reverse=False)

            elif self.sort_option == "Age (Ascending)":
                rows.sort(key=lambda x: int(x[4]) if x[4] else 0)

            elif self.sort_option == "Age (Descending)":
                rows.sort(key=lambda x: int(x[4]) if x[4] else 0, reverse=True)

            elif self.sort_option == "Alphabetical (A-Z)":
                rows.sort(key=lambda x: f"{x[1]} {x[2]}")

            elif self.sort_option == "Alphabetical (Z-A)":
                rows.sort(key=lambda x: f"{x[1]} {x[2]}", reverse=True)
                
        self.total_rows = len(rows)

        if self.total_rows == 0:
            msg = "No User Found." if self.search_query else "No Data Available.\nAdd data first."
            self.show_empty_message(msg)
            self.page_label.configure(text="Page 0 / 0")
            return

        start = self.current_page * self.rows_per_page
        end = start + self.rows_per_page
        page_rows = rows[start:end]
        
        columns = [ "First Name", "Last Name", "Middle Initial", "Age", "Sex", "Status", "Weight", "Height", "BP", "Temp", "Birthday", "Phone", "Email", "Province", "Municipal", "Barangay", "Prescription", "Date of Visit" ]
         # --- Calculate max width for each column ---
        font = tkFont.Font(family="Poppins", size=20)
        max_col_widths = []

        for col_idx, col_name in enumerate(columns):

    # ✅ FIXED WIDTH for Prescription (DO NOT AUTO MEASURE)
            if col_name == "Prescription":
                max_width = 250  # 🔥 FIXED — NEVER CHANGES
            
            else:
                max_width = font.measure(col_name)
                for row in rows:
                    value = str(row[col_idx + 1] if col_idx + 1 < len(row) else "")
                    w = font.measure(value)
                    if w > max_width:
                        max_width = w
            
            max_col_widths.append(max_width + 30)
                    
        self.column_widths = max_col_widths
        
                # ---------------- Fix total width for header and rows ----------------
        # Total width
        total_width = sum(max_col_widths) + len(max_col_widths) * 55  # padding

        # Set header and scroll frames width in canvas
        self.canvas.itemconfig(self.scroll_window, width=total_width)
        self.header_canvas.itemconfig(self.header_window, width=total_width)
        
        self.canvas.configure(scrollregion=(0, 0, total_width, self.scroll_frame.winfo_reqheight() + 20))

        # Update scrollregions for proper scrolling
        self.scroll_frame.update_idletasks()
        self.header_inner_frame.update_idletasks()
        self.canvas.configure(scrollregion=(0, 0, total_width, self.scroll_frame.winfo_height()))
        self.header_canvas.configure(scrollregion=(0, 0, total_width, self.header_inner_frame.winfo_height()))
        
        for i, col in enumerate(columns):
            ctk.CTkLabel(
                self.header_inner_frame,  # <-- use header_inner_frame instead of header_frame
                height=70,
                text=col,
                width=max_col_widths[i],  # same widths as data
                font=ctk.CTkFont(family="Poppins", size=20, weight="bold"),
                anchor="center"
            ).grid(row=0, column=i, padx=2, pady=2)  # same padx/pady for perfect alignment
            
       # Fix total width for header and data rows
        total_width = sum(max_col_widths) + len(max_col_widths) * 55  # padding

        # Header width
        self.header_inner_frame.configure(width=total_width)
        self.header_canvas.itemconfig(self.header_window, width=total_width)

        # Update scrollregion
        self.scroll_frame.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self.header_inner_frame.update_idletasks()
        self.header_canvas.configure(scrollregion=self.header_canvas.bbox("all"))
        # add padding
            
        self.visible_row_frames = []
        self.visible_row_data = []

        # Data rows
        for r, row in enumerate(page_rows):
            row_frame = ctk.CTkFrame( self.scroll_frame, corner_radius=0, fg_color=self.row_bg, cursor="hand2" )
            row_frame.pack(fill="x", padx=0, pady=0)

            self.visible_row_frames.append(row_frame)
            self.visible_row_data.append(row)

            row_frame.bind("<Enter>", lambda e=None, rf=row_frame: self.on_row_enter(rf))
            row_frame.bind("<Leave>", lambda e=None, rf=row_frame: self.on_row_leave(rf))
            row_frame.bind("<Button-1>", lambda e=None, rf=row_frame, data=row: self.select_row(rf, data))

            # Render each column correctly
            for c, col_name in enumerate(columns):
                # Correct mapping
                # Map columns to actual row indexes
                if col_name == "BP":
                    value = row[9]  # bp column in DB

                elif col_name == "Temp":
                    value = row[10]  # temp column in DB
                column_db_index = list(range(1, 19))  # 1 to 16 inclusive
                db_index = column_db_index[c]
                value = row[db_index] if db_index < len(row) else ""
                if col_name == "Date of Visit":
                    value = self.format_datetime(value)
 

                if col_name == "Prescription":
                    num_lines = len(value.splitlines())
                    line_height = 18  # approximate height of a text line in pixels
                    height = max(60, line_height * num_lines)
                    presc_frame = ctk.CTkFrame(row_frame, width=self.column_widths[c], height=height)
                    presc_frame.grid(row=0, column=c, padx=2, pady=2)
                    presc_frame.grid_propagate(False)

                    presc_text = ctk.CTkTextbox( presc_frame, wrap="none", width=self.column_widths[c], height=height, font=("Courier New", 14) )
                    presc_text.pack(side="left", fill="both", expand=True)
                    presc_text.insert("1.0", value)
                    presc_text.configure(state="disabled")
                    
                    

                    # Add vertical scrollbar if needed
                    num_lines = int(presc_text.index('end-1c').split('.')[0])
                    if num_lines > 1000:
                        presc_scroll = ctk.CTkScrollbar( presc_frame, orientation="vertical", command=presc_text.yview )
                        presc_scroll.pack(side="right", fill="y")
                        presc_text.configure(yscrollcommand=presc_scroll.set)

                    # Forward events to row
                    presc_frame.bind("<Enter>", lambda e=None, rf=row_frame: self.on_row_enter(rf))
                    presc_frame.bind("<Leave>", lambda e=None, rf=row_frame: self.on_row_leave(rf))
                    presc_frame.bind("<Button-1>", lambda e=None, rf=row_frame, data=row: self.select_row(rf, data))
                else:
                    lbl = ctk.CTkLabel( row_frame, text=str(value), width=self.column_widths[c], font=ctk.CTkFont(size=20), anchor="center" )
                    lbl.grid(row=0, column=c, padx=2, pady=2)
                    lbl.bind("<Enter>", lambda e=None, rf=row_frame: self.on_row_enter(rf))
                    lbl.bind("<Leave>", lambda e=None, rf=row_frame: self.on_row_leave(rf))
                    lbl.bind("<Button-1>", lambda e=None, rf=row_frame, data=row: self.select_row(rf, data))

        self.scroll_frame.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        
    
        total_pages = max(1, -(-self.total_rows // self.rows_per_page))
        self.page_label.configure(text=f"Page {self.current_page + 1} / {total_pages}")
        
    
         # ---------------- Row Hover Helpers ---------------- #
    def on_row_enter(self, row_frame):
        if row_frame != self.selected_row_frame:
            row_frame.configure(fg_color=self.row_hover)

    def on_row_leave(self, row_frame):
        if row_frame != self.selected_row_frame:
            row_frame.configure(fg_color=self.row_bg)
   
    
    def show_empty_message(self, message):
        self.canvas.update_idletasks()
        self.canvas.create_window(
            self.canvas.winfo_width() // 2,
            self.canvas.winfo_height() // 2,
            window=ctk.CTkLabel(
                self.canvas,
                text=message,
                font=ctk.CTkFont(size=22, weight="bold"),
                text_color="gray",
                justify="center"
            ),
            tags="empty_msg"
        )

    def select_row(self, row_frame, row_data):

        # Reset previous selected row SAFELY
        if self.selected_row_frame and self.selected_row_frame.winfo_exists():
            self.selected_row_frame.configure(fg_color=self.row_bg)

        # Apply selected color
        row_frame.configure(fg_color=self.row_selected)

        self.selected_row_frame = row_frame
        self.selected_row_data = row_data
        self.selected_row_id = row_data[0]

        self.update_btn.configure(state="normal")
        # self.delete_btn.configure(state="normal")

    # ---------------- Actions ---------------- #
    # def update_record(self):
    #     print("UPDATE:", self.selected_row_data)

    def delete_record(self):
        print("DELETE:", self.selected_row_data)

    def print_record(self):
        print("PRINT:", self.selected_row_data)

    def delete_from_db(self, popup):
        if not self.selected_row_id:
            return
        try:
            conn = mysql.connector.connect(
                host="localhost",
                user="root",
                password="root123",
                database="clinic_db"
            )
            cursor = conn.cursor()
            cursor.execute("DELETE FROM patients WHERE id=%s", (self.selected_row_id,))
            conn.commit()
            cursor.close()
            conn.close()
            popup.destroy()
            self.refresh_table()
            self.show_message("Record Deleted", success=True)
        except Exception as e:
            print("Error deleting record:", e)
            self.show_message("Failed to Delete", success=False)
        
        
    def update_record(self):
        if not self.selected_row_data:
            return
        
        row = self.selected_row_data
        self.selected_row_id = row[0]

        popup = ctk.CTkToplevel(self)
        popup.geometry("650x750")
        popup.title("Patient Profile")
        popup.grab_set()
        self.profile_popup = popup
        popup.update_idletasks()  

        parent_x = self.winfo_rootx()
        parent_width = self.winfo_width()

        popup_width = 650
        popup_height = 750
        
        # X centered horizontally
        center_x = parent_x + (parent_width - popup_width) // 5
        # Y near top
        top_y = 50

        popup.geometry(f"{popup_width}x{popup_height}+{center_x}+{top_y}")
        
# ----------- MAIN CARD -----------
        card = ctk.CTkFrame( popup, corner_radius=15, fg_color=("#f5f5f5", "#2b2b2b") )
        card.pack(fill="both", expand=False, padx=20, pady=20)

# ----------- LEFT (Avatar) -----------
        left_frame = ctk.CTkFrame(card, fg_color="transparent")
        left_frame.pack(side="left", anchor="n", pady=10, padx=(10, 5))
        
        avatar = self.load_profile_from_db(left_frame, row[0], row[1], row[2])
        avatar.pack(pady=5)
        
        # Container frame for horizontal buttons
        button_frame = ctk.CTkFrame(left_frame, fg_color="transparent")
        button_frame.pack(pady=(5, 0))

        # ---------- Camera Button ----------
        cam_img = Image.open("camera.png").convert("RGBA").resize((24, 24))
        cam_gray = cam_img.copy()
        pixels = cam_gray.load()
        for y in range(cam_gray.height):
            for x in range(cam_gray.width):
                r, g, b, a = pixels[x, y]
                if a != 0:
                    pixels[x, y] = (128, 128, 128, a)
        cam_white = cam_img.copy()
        pixels = cam_white.load()
        for y in range(cam_white.height):
            for x in range(cam_white.width):
                r, g, b, a = pixels[x, y]
                if a != 0:
                    pixels[x, y] = (255, 255, 255, a)

        cam_gray_ctk = CTkImage(light_image=cam_gray, dark_image=cam_gray, size=(24, 24))
        cam_white_ctk = CTkImage(light_image=cam_white, dark_image=cam_white, size=(24, 24))

        cam_button = CTkButton( button_frame, image=cam_gray_ctk, text="", fg_color="transparent", hover=False, corner_radius=20, width=20, height=20, command=lambda: self.open_camera_ui(row[0], avatar, popup) )
        cam_button.image = cam_gray_ctk
        cam_button.grid(row=0, column=0, padx=(0,2)) # first column

        def on_cam_enter(e):
            cam_button.configure(image=cam_white_ctk)
            cam_button.image = cam_white_ctk

        def on_cam_leave(e):
            cam_button.configure(image=cam_gray_ctk)
            cam_button.image = cam_gray_ctk

        cam_button.bind("<Enter>", on_cam_enter)
        cam_button.bind("<Leave>", on_cam_leave)

        # ---------- Pen Button ----------
        pen_img = Image.open("pen.png").convert("RGBA").resize((24, 24))
        pen_gray = pen_img.copy()
        pixels = pen_gray.load()
        for y in range(pen_gray.height):
            for x in range(pen_gray.width):
                r, g, b, a = pixels[x, y]
                if a != 0:
                    pixels[x, y] = (128, 128, 128, a)
        pen_white = pen_img.copy()
        pixels = pen_white.load()
        for y in range(pen_white.height):
            for x in range(pen_white.width):
                r, g, b, a = pixels[x, y]
                if a != 0:
                    pixels[x, y] = (255, 255, 255, a)

        pen_gray_ctk = CTkImage(light_image=pen_gray, dark_image=pen_gray, size=(24, 24))
        pen_white_ctk = CTkImage(light_image=pen_white, dark_image=pen_white, size=(24, 24))

        pen_button = CTkButton( button_frame, image=pen_gray_ctk, text="", fg_color="transparent", hover=False, corner_radius=20, width=20, height=20, command=lambda: self.select_profile_image(row[0], avatar) )
        pen_button.image = pen_gray_ctk
        pen_button.grid(row=0, column=1, padx=(2,0))  # second column

        def on_pen_enter(e):
            pen_button.configure(image=pen_white_ctk)
            pen_button.image = pen_white_ctk

        def on_pen_leave(e):
            pen_button.configure(image=pen_gray_ctk)
            pen_button.image = pen_gray_ctk

        pen_button.bind("<Enter>", on_pen_enter)
        pen_button.bind("<Leave>", on_pen_leave)
        
# ----------- RIGHT (Info) -----------
        right_frame = ctk.CTkFrame(card, fg_color="transparent")
        right_frame.pack(side="left", fill="both", expand=True, padx=(15, 10), pady=10, anchor="n")

        # Data
        full_name = f"{row[1]} {row[3]}. {row[2]}"
        age = row[4]
        sex = row[5]
        status = row[6]
        birthday = row[11]
        address = f"{row[16]}, {row[15]}, {row[14]}"
        contact = row[12]

        # ----------- NAME -----------
        self.name_label = ctk.CTkLabel( right_frame, text=f"{row[1]} {row[3]}. {row[2]}", font=ctk.CTkFont(size=22, weight="bold") )
        self.name_label.pack(anchor="w", pady=(0, 10))

        # ----------- INFO ROW FUNCTION -----------
        self.info_labels = {}
        
        def info_row(label, value, key):
            frame = ctk.CTkFrame(right_frame, fg_color="transparent")
            frame.pack(fill="x", pady=4)

            ctk.CTkLabel(frame, text=label, width=120, anchor="w", font=ctk.CTkFont(weight="bold")).pack(side="left")
            lbl_value = ctk.CTkLabel(frame, text=value, anchor="w")
            lbl_value.pack(side="left")
            self.info_labels[key] = lbl_value

        # ----------- DETAILS -----------
        info_row("Age:", row[4], "Age")
        info_row("Status:", row[6], "Status")
        info_row("Sex:", row[5], "Sex")
        info_row("Birthday:", row[11], "Birthday")
        info_row("Address:", f"{row[16]}, {row[15]}, {row[14]}", "Address")
        info_row("Contact:", row[12], "Contact")

        # ----------- BUTTONS -----------
        btn_frame = ctk.CTkFrame(right_frame, fg_color="transparent")
        btn_frame.pack(pady=15)

        ctk.CTkButton(btn_frame,text="🖊️ Edit",fg_color="#3498db",hover_color="#2980b9",command=lambda: self.open_edit_form(row, popup)).grid(row=0, column=0, padx=5)

        ctk.CTkButton(btn_frame,text="Close",command=popup.destroy).grid(row=0, column=1, padx=5)
        
        # ----------- SECOND CARD BELOW ----------- 
        card2 = ctk.CTkFrame(popup,corner_radius=15, fg_color=("#f5f5f5", "#2b2b2b"))
        card2.pack(fill="both", expand=True, padx=20, pady=(10, 20))  # top padding separates from first card

        # Optional: Add content inside card2
        ctk.CTkLabel(card2,text="📋 Visit History",font=ctk.CTkFont(size=20, weight="bold") ).pack(anchor="center",  pady=10)
        
        
        # ----------- DISPLAY THE WHOLE PRESCRIOTN AND DATE -----------
        self.visits_container = ctk.CTkScrollableFrame(card2, fg_color="transparent")
        self.visits_container.pack(fill="both", expand=True, padx=10, pady=(0,10))
        
        first_name = row[1]
        middle_initial = row[3]
        last_name = row[2]

        try:
            conn = mysql.connector.connect( host="localhost", user="root", password="root123", database="clinic_db" )
            cursor = conn.cursor()
            cursor.execute(""" SELECT date_of_visit, prescription, bp, temp, id FROM patients WHERE first_name=%s AND middle_initial=%s AND last_name=%s ORDER BY date_of_visit ASC """, (first_name, middle_initial, last_name))
            visits = cursor.fetchall()
            cursor.close()
            conn.close()
        except Exception as e:
            print("Error fetching visits:", e)
            visits = []
            
        for visit in visits:
            date_visit, prescription, bp, temp, visit_id = visit

            # ONE ROW PER VISIT
            visit_frame = ctk.CTkFrame(self.visits_container, corner_radius=10, fg_color=("#eaeaea", "#3a3a3a"))
            visit_frame.pack(fill="x", pady=5)

            # LEFT SIDE (Date + Prescription)
            left_side = ctk.CTkFrame(visit_frame, fg_color="transparent")
            left_side.pack(side="left", fill="both", expand=True, padx=(10,5), pady=5)

            ctk.CTkLabel(left_side,text=f"📅 Date of Visit: {self.format_datetime(date_visit)}",anchor="w",font=ctk.CTkFont(weight="bold")).pack(fill="x")
            ctk.CTkLabel( left_side, text=f"💓 BP: {bp}    🌡 Temp: {temp}", anchor="w", font=ctk.CTkFont(size=12) ).pack(fill="x", pady=(2, 0))
            textbox = ctk.CTkTextbox(left_side, height=70, fg_color=("#f5f5f5", "#2b2b2b"), text_color=("black", "white") )
            textbox.pack(fill="both", expand=True, pady=(5,0))
    
            textbox.insert("1.0", "💊 Prescription Medicine:\n")
            textbox.insert("2.0", prescription)
            textbox.configure(state="disabled")
            
            # RIGHT SIDE (Buttons)
            right_side = ctk.CTkFrame(visit_frame, fg_color="transparent")
            right_side.pack(side="right", padx=(5,10), pady=5)

            ctk.CTkButton(right_side, text="✏️ Edit Visit", width=80, fg_color="#27ae60",hover_color="#2ecc71", command=lambda vid=visit_id, pres=prescription: self.open_edit_visit_modal(vid, pres)).pack(fill="x", pady=(0,5))
            ctk.CTkButton(right_side, text="🗑️ Delete", width=80, fg_color="#c0392b", hover_color="#e74c3c",command=lambda vid=visit_id, vf=visit_frame, pop=popup: self.delete_visit(vid, vf, pop)).pack(fill="x", pady=(0,5))
            ctk.CTkButton(right_side, text="🖨️ Print ", width=80, fg_color="#2980b9",hover_color="#3498db", command=lambda vid=visit_id, pdata=row: self.print_visit_modal(vid, pdata)).pack(fill="x")
    
    def open_edit_visit_modal(self, visit_id, current_prescription):
        popup = ctk.CTkToplevel(self)
        popup.title("Edit Visit")

        width = 520
        height = 450
        popup.geometry(f"{width}x{height}")
        popup.grab_set()

        popup.update_idletasks()
        x = (popup.winfo_screenwidth() // 2) - (width // 2)
        y = (popup.winfo_screenheight() // 2) - (height // 2)
        popup.geometry(f"{width}x{height}+{x}+{y}")

        # ---------------- TITLE ----------------
        ctk.CTkLabel( popup, text="Prescription History", font=ctk.CTkFont(size=18, weight="bold") ).pack(pady=(10, 5))
        # ---------------- BP + TEMP FRAME ----------------
        vitals_frame = ctk.CTkFrame(popup, fg_color="transparent")
        vitals_frame.pack(fill="x", padx=20, pady=5)

        vitals_frame.grid_columnconfigure(0, weight=1)
        vitals_frame.grid_columnconfigure(1, weight=1)

        # Fetch current BP + TEMP from DB (IMPORTANT FIX)
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="root123",
            database="clinic_db"
        )
        cursor = conn.cursor()
        cursor.execute("SELECT bp, temp FROM patients WHERE id=%s", (visit_id,))
        bp_temp = cursor.fetchone()
        cursor.close()
        conn.close()

        current_bp = bp_temp[0] if bp_temp else ""
        current_temp = bp_temp[1] if bp_temp else ""

        # BP FIELD
        ctk.CTkLabel(vitals_frame, text="BP:", anchor="w").grid(row=0, column=0, sticky="w")
        bp_entry = ctk.CTkEntry(vitals_frame)
        bp_entry.grid(row=1, column=0, padx=(0, 10), sticky="ew")
        bp_entry.insert(0, current_bp)

        # TEMP FIELD
        ctk.CTkLabel(vitals_frame, text="Temp:", anchor="w").grid(row=0, column=1, sticky="w")
        temp_entry = ctk.CTkEntry(vitals_frame)
        temp_entry.grid(row=1, column=1, sticky="ew")
        temp_entry.insert(0, current_temp)

        # ---------------- PRESCRIPTION ----------------
        ctk.CTkLabel( popup, text="Prescription History", font=ctk.CTkFont(size=16, weight="bold") ).pack(pady=(15, 5))

        textbox = ctk.CTkTextbox(popup, width=470, height=200)
        textbox.pack(pady=5)
        textbox.insert("1.0", current_prescription)

        # ---------------- UPDATE FUNCTION ----------------
        def update_visit():
            new_prescription = textbox.get("1.0", "end").strip()
            new_bp = bp_entry.get().strip()
            new_temp = temp_entry.get().strip()

            try:
                conn = mysql.connector.connect(
                    host="localhost",
                    user="root",
                    password="root123",
                    database="clinic_db"
                )
                cursor = conn.cursor()

                cursor.execute(""" UPDATE patients SET prescription=%s, bp=%s, temp=%s WHERE id=%s """, (new_prescription, new_bp, new_temp, visit_id))

                conn.commit()
                cursor.close()
                conn.close()

                popup.destroy()
                messagebox.showinfo("Info", "Visit Updated")

                self.update_record()

            except Exception as e:
                print("Update error:", e)
                messagebox.showerror("Error", "Update Failed")

        ctk.CTkButton( popup, text="Update", fg_color="#3498db", hover_color="#2980b9", command=update_visit ).pack(pady=15)                      
   
    def delete_visit(self, visit_id, visit_frame, popup):
        try:
            conn = mysql.connector.connect( host="localhost", user="root", password="root123", database="clinic_db" )
            cursor = conn.cursor()

            cursor.execute( "SELECT COUNT(*) FROM patients WHERE first_name=%s AND middle_initial=%s AND last_name=%s", (self.selected_row_data[1], self.selected_row_data[3], self.selected_row_data[2]) )
            visit_count = cursor.fetchone()[0]

            # Confirmation
            if visit_count == 1:
                confirm = messagebox.askyesno( "⚠️ Warning", "This is the ONLY visit record for this patient.\n" "Deleting this will remove the patient completely.\n\n" "Do you want to continue?" )
                self.profile_popup.lift()
                self.profile_popup.focus_force()
            else:
                confirm = messagebox.askyesno( "Confirm Delete", "Are you sure you want to delete this visit record?" )

            if not confirm:
                cursor.close()
                conn.close()
                self.profile_popup.lift()
                self.profile_popup.focus_force()
                return
            cursor.execute("DELETE FROM patients WHERE id=%s", (visit_id,))
            conn.commit()
            cursor.close()
            conn.close()
            
            if self.app and hasattr(self.app, "refresh_patient_list"):
                self.app.refresh_patient_list()
                
            if self.app:
                self.app.notify_refresh()
                
            # Remove visit frame from modal
            if visit_frame.winfo_exists():
                visit_frame.destroy()

            # Remove/update main table row
            if visit_count == 1:
                # Only visit → remove patient from main table and close modal
                if self.selected_row_frame and self.selected_row_frame.winfo_exists():
                    self.selected_row_frame.destroy()  # removes the row from your CTk table
                if popup.winfo_exists():
                    popup.destroy()
                # Reset selection
                self.selected_row_data = None
                self.selected_row_frame = None
                self.selected_row_id = None
                messagebox.showinfo('info','Patient Record Deleted')
            else:
                messagebox.showinfo('info','Visit record deleted')
                self.app.refresh_patient_list()
                
        except Exception as e:
            print("Error deleting visit:", e)
            messagebox.showwarning('warning', 'Delete Failed')
            # self.show_message("Delete Failed", success=False)
            
    def print_visit_modal(self, visit_id, patient_data):
        try:
            # Fetch the specific visit prescription from database
            conn = mysql.connector.connect(
                host="localhost",
                user="root",
                password="root123",
                database="clinic_db"
            )
            cursor = conn.cursor()
            cursor.execute( "SELECT date_of_visit, prescription FROM patients WHERE id=%s", (visit_id,) )
            visit = cursor.fetchone()
            cursor.close()
            conn.close()

            if not visit:
                self.show_message("Visit not found!", success=False)
                return

            date_visit, prescription = visit

            # Prepare selected_row_data so that your existing print functions can work
            # patient_data is the main row info (first name, last name, etc.)
            self.selected_row_data = (
                patient_data[0],  # id
                patient_data[1],  # first_name
                patient_data[2],  # last_name
                patient_data[3],  # middle_initial
                patient_data[4],  # age
                patient_data[5],  # sex
                patient_data[6],  # status
                patient_data[7],  # weight
                patient_data[8],  # height
                patient_data[9],  # BP
                patient_data[10],  # Temperature
                patient_data[11],  # birthday
                patient_data[12], # contact
                patient_data[13], # email
                patient_data[14], # province
                patient_data[15], # municipal
                patient_data[16], # barangay
                prescription,     # prescription for THIS visit
                date_visit        # date_of_visit
            )

            # Call your existing modal
            self.print_modal()

        except Exception as e:
            print("Error opening print modal for visit:", e)
            self.show_message("Cannot open print modal", success=False)
                        
    def open_edit_form_by_id(self, row, parent_popup):
            # Fetch the row by ID
            try:
                conn = mysql.connector.connect(
                    host="localhost",
                    user="root",
                    password="root123",
                    database="clinic_db"
                )
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM patients WHERE id=%s", (row[0],))
                fresh_row = cursor.fetchone()
                cursor.close()
                conn.close()
                if fresh_row:
                    self.selected_row_data = fresh_row
                    self.selected_row_id = fresh_row[0]
                    self.open_old_update_form(parent_popup, None)
            except Exception as e:
                print("Error fetching record:", e)

    def print_visit_by_id(self, visit_id):
        try:
            conn = mysql.connector.connect(
                host="localhost",
                user="root",
                password="root123",
                database="clinic_db"
            )
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM patients WHERE id=%s", (visit_id,))
            row = cursor.fetchone()
            cursor.close()
            conn.close()
            if row:
                self.selected_row_data = row
                self.print_pdf(None)  # Or whichever format you want
        except Exception as e:
            print("Error printing record:", e)
    

    def open_old_update_form(self, profile_popup, edit_popup=None):
        if edit_popup is None:
            popup = ctk.CTkToplevel(self)
            popup.geometry("500x600")
            popup.grab_set()
            popup.title("Update Record")
        else:
            popup = edit_popup

        container = ctk.CTkFrame(popup)
        container.pack(fill="both", expand=True, padx=10, pady=10)

        modal_frame = ctk.CTkScrollableFrame(container, width=480, height=680, corner_radius=10)
        modal_frame.pack(fill="both", expand=True)

        fields = [ "First Name", "Middle Initial", "Last Name", "Age", "Status", "Sex", "Birthday", "Phone", "Email" ]

        field_index_map = { "First Name": 1, "Middle Initial": 3, "Last Name": 2, "Age": 4, "Status": 6, "Sex": 5, "Birthday": 11, "Phone": 12, "Email": 13, "Province": 14, "Municipal": 15, "Barangay": 16 }

        entries = {}

        modal_frame.grid_columnconfigure(0, weight=1)
        modal_frame.grid_columnconfigure(1, weight=1)

        def calculate_age(bday_str):
            try:
                bday = datetime.strptime(bday_str, "%Y-%m-%d")
                today = datetime.today()
                age = today.year - bday.year - ((today.month, today.day) < (bday.month, bday.day))
                return str(age)
            except:
                return ""

        def format_birthday_smart(event, entry, age_entry):
            text = entry.get()
            digits = re.sub(r"[^\d]", "", text)  # keep only numbers

            year = digits[:4]
            month = digits[4:6]
            day = digits[6:8]

            # Validate month
            if month != "":
                month_int = max(1, min(int(month), 12))
                month = f"{month_int:02d}"

            # Validate day
            if day != "" and month != "":
                month_int = int(month)
                max_day = 31
                if month_int in [4, 6, 9, 11]:
                    max_day = 30
                elif month_int == 2:
                    max_day = 28  # leap year can be added later
                day_int = max(1, min(int(day), max_day))
                day = f"{day_int:02d}"

            # Combine formatted date
            new_text = year
            if month:
                new_text += "-" + month
            if day:
                new_text += "-" + day

            # Save cursor position
            cursor_pos = entry.index(tk.INSERT)
            entry.delete(0, "end")
            entry.insert(0, new_text)
            entry.icursor(cursor_pos)

            # Update age automatically
            age_entry.configure(state="normal")
            age_entry.delete(0, "end")
            if len(new_text) == 10:
                age_entry.insert(0, calculate_age(new_text))
            age_entry.configure(state="disabled")
            
        def validate_phone(P):
            if P == "":
                return True  # allow backspace/delete
            if not P.isdigit():
                return False
            if len(P) > 11:
                return False
            if len(P) == 1 and P != "0":
                return False
            if len(P) >= 2 and not P.startswith("09"):
                return False
            return True

        for i, field_name in enumerate(fields):
            ctk.CTkLabel(modal_frame, text=field_name + ":", font=ctk.CTkFont(size=14, weight="bold"))\
                .grid(row=i, column=0, pady=5, padx=10, sticky="w")

            if field_name == "Sex":
                sex_var = tk.StringVar(value=self.selected_row_data[field_index_map[field_name]])
                dropdown = ctk.CTkOptionMenu(modal_frame, values=["Male", "Female"], variable=sex_var)
                dropdown.grid(row=i, column=1, pady=5, padx=10, sticky="ew")
                entries[field_name] = sex_var
            elif field_name == "Status":
                status_var = tk.StringVar(value=self.selected_row_data[field_index_map[field_name]])
                dropdown = ctk.CTkOptionMenu(modal_frame, values=["Single", "Married", "Widowed", "Divorced"], variable=status_var)
                dropdown.grid(row=i, column=1, pady=5, padx=10, sticky="ew")
                entries[field_name] = status_var
            elif field_name == "Phone":
                vcmd_phone = (self.register(validate_phone), '%P')
                entry = ctk.CTkEntry(modal_frame, font=ctk.CTkFont(size=14),
                                    validate="key", validatecommand=vcmd_phone)
                entry.grid(row=i, column=1, pady=5, padx=10, sticky="ew")
                entry.insert(0, str(self.selected_row_data[field_index_map[field_name]]))
                entries[field_name] = entry
            else:
                entry = ctk.CTkEntry(modal_frame, font=ctk.CTkFont(size=14))
                entry.grid(row=i, column=1, pady=5, padx=10, sticky="ew")
                entry.insert(0, str(self.selected_row_data[field_index_map[field_name]]))

                # Disable names and Age only
                if field_name in ["First Name", "Middle Initial", "Last Name", "Age"]:
                    if field_name == "Age":
                        entry.configure(state="disabled")
                    else:
                        entry.configure(state="disabled")

                # Birthday field formatting
                if field_name == "Birthday":
                   age_entry = entries.get("Age")
                   entry.bind("<KeyRelease>", lambda e, entry=entry, age_entry=age_entry: format_birthday_smart(e, entry, age_entry))

                entries[field_name] = entry

        # ---------------- Address Fields ----------------
        addr_row = len(fields)
        vcmd_text = (self.register(lambda P: all(c.isalpha() or c.isspace() or c in "-.'" for c in P)), '%P')

        for addr_field in ["Province", "Municipal", "Barangay"]:
            ctk.CTkLabel(modal_frame, text=f"{addr_field}:", font=ctk.CTkFont(size=14, weight="bold"))\
                .grid(row=addr_row, column=0, pady=5, padx=10, sticky="w")
            addr_entry = ctk.CTkEntry(modal_frame, font=ctk.CTkFont(size=14), validate="key", validatecommand=vcmd_text)
            addr_entry.grid(row=addr_row, column=1, pady=5, padx=10, sticky="ew")
            addr_entry.insert(0, self.selected_row_data[field_index_map[addr_field]])
            entries[addr_field] = addr_entry
            addr_row += 1

        # ---------------- Buttons ----------------
        btn_frame = ctk.CTkFrame(modal_frame, fg_color="transparent")
        btn_frame.grid(row=addr_row, column=0, columnspan=2, pady=20)

        ctk.CTkButton(btn_frame, text="Cancel", width=120, command=lambda: self.cancel_edit(popup, profile_popup)).grid(row=0, column=0, padx=10)
        ctk.CTkButton(btn_frame, text="Update", width=120, fg_color="#3498db", hover_color="#2980b9", command=lambda: self.update_to_db(entries, popup, profile_popup)).grid(row=0, column=1, padx=10)
           
    def cancel_edit(self, edit_popup, profile_popup):
        edit_popup.destroy()         # close the edit form
        profile_popup.deiconify()    # show the profile popup again
        profile_popup.lift()         # bring to front
        profile_popup.focus_force()  # focus on it 
        
    
    def open_edit_form(self, row, parent_popup):
        self.selected_row_id = row[0]
        self.fetch_row_by_id(row[0], parent_popup)
        
    def fetch_row_by_id(self, row_id, parent_popup):
        try:
            conn = mysql.connector.connect(
                host="localhost",
                user="root",
                password="root123",
                database="clinic_db"
            )
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM patients WHERE id=%s", (row_id,))
            fresh_row = cursor.fetchone()
            cursor.close()
            conn.close()
            
            if fresh_row:
                self.selected_row_data = fresh_row
                self.open_old_update_form(parent_popup, None)

        except Exception as e:
            print("Error fetching fresh record:", e) 
    # ---------------- Save Update to Database ---------------- #
    def update_to_db(self, entries, edit_popup, profile_popup):
        fields = [ "First Name", "Middle Initial", "Last Name", "Age", "Status", "Sex", "Birthday", "Phone", "Email", "Province", "Municipal", "Barangay" ]

        data = []
        for field in fields:
            value = entries[field].get() if isinstance(entries[field], ctk.CTkEntry) else entries[field].get()
            data.append(value.strip())

        try:
            conn = mysql.connector.connect(
                host="localhost",
                user="root",
                password="root123",
                database="clinic_db"
            )
            cursor = conn.cursor()
            query = """ UPDATE patients SET first_name=%s, middle_initial=%s, last_name=%s, age=%s, status=%s, sex=%s, birthday=%s, phone=%s, email=%s, province=%s, municipal=%s, barangay=%s WHERE id=%s """
            cursor.execute(query, tuple(data) + (self.selected_row_id,))
            conn.commit()

            # --- Fetch updated data ---
            cursor.execute("SELECT * FROM patients WHERE id=%s", (self.selected_row_id,))
            updated_row = cursor.fetchone()
            cursor.close()
            conn.close()

            # --- Update modal popup labels ---
            self.name_label.configure(text=f"{updated_row[1]} {updated_row[3]}. {updated_row[2]}")
            self.info_labels["Age"].configure(text=updated_row[4])
            self.info_labels["Status"].configure(text=updated_row[6])
            self.info_labels["Sex"].configure(text=updated_row[5])
            self.info_labels["Birthday"].configure(text=updated_row[11])
            self.info_labels["Address"].configure(text=f"{updated_row[16]}, {updated_row[15]}, {updated_row[14]}")
            self.info_labels["Contact"].configure(text=updated_row[12])

            edit_popup.destroy()
            profile_popup.deiconify()
            profile_popup.lift()
            profile_popup.focus_force()

            # --- Refresh main table ---
            self.refresh_table(reset_selection=False)  

            # self.show_message("Update Successful", success=True)
            messagebox.showinfo('info','Update Successful')
            profile_popup.deiconify()
            profile_popup.lift()
            profile_popup.focus_force()
            profile_popup.grab_set()

        except Exception as e:
            print("Error updating record:", e)
            # self.show_message("Update Unsuccessful", success=False)
            messagebox.showerror('error','Update Unsuccessful')

    # ---------------- Message Popup ---------------- #
    def show_message(self, msg, success=True):
        popup = ctk.CTkToplevel(self)
        popup.title("Message")
        popup.geometry("300x100")
        popup.resizable(False, False)
        popup.grab_set()

        # Center popup
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        popup_width = 300
        popup_height = 100
        center_x = (screen_width - popup_width) // 2
        center_y = (screen_height - popup_height) // 2
        popup.geometry(f"{popup_width}x{popup_height}+{center_x}+{center_y}")

        color = "green" if success else "red"

        ctk.CTkLabel(popup, text=msg, font=ctk.CTkFont(size=16, weight="bold"), text_color=color).pack(expand=True)
        ctk.CTkButton(popup, text="OK", width=80, command=popup.destroy).pack(pady=10)
        
    # ---------------- Print All Data Modal ---------------- #
    def print_all_data(self):
        try:
            conn = mysql.connector.connect(
                host="localhost",
                user="root",
                password="root123",
                database="clinic_db"
            )
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM patients ORDER BY id ASC")
            rows = cursor.fetchall()
            cursor.close()
            conn.close()

            if not rows:
                messagebox.showinfo("Print", "No data to print.")
                return
            
            # Create popup modal
            popup = ctk.CTkToplevel(self)
            popup.overrideredirect(True)  # Remove window decorations
            popup.geometry("400x180")
            popup.grab_set()  # Makes modal

            # Center popup
            self.update_idletasks()
            screen_width = self.winfo_screenwidth()
            screen_height = self.winfo_screenheight()
            popup_width = 400
            popup_height = 180
            center_x = (screen_width - popup_width) // 2
            center_y = (screen_height - popup_height) // 2
            popup.geometry(f"{popup_width}x{popup_height}+{center_x}+{center_y}")

            # Message
            ctk.CTkLabel( popup, text="Choose format to print/export:", font=ctk.CTkFont(size=16, weight="bold"), justify="center" ).pack(pady=20)

            # Buttons frame
            btn_frame = ctk.CTkFrame(popup, fg_color="transparent")
            btn_frame.pack(pady=10)

            # CSV button
            ctk.CTkButton( btn_frame, text="CSV", width=100, fg_color="#3498db", hover_color="#2980b9", command=lambda: self.export_csv(rows, popup) ).grid(row=0, column=0, padx=5)

            # DOCX button
            ctk.CTkButton( btn_frame, text="DOCX", width=100, fg_color="#2ecc71", hover_color="#27ae60", command=lambda: self.export_docx(rows, popup) ).grid(row=0, column=1, padx=5)

            # PDF button
            ctk.CTkButton( btn_frame, text="PDF", width=100, fg_color="#e67e22", hover_color="#d35400", command=lambda: self.export_pdf(rows, popup) ).grid(row=0, column=2, padx=5)

            # Cancel button
            ctk.CTkButton( popup, text="Cancel", width=100, command=popup.destroy ).pack(pady=10)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load data:\n{e}")

    def print_modal(self):
        if not self.selected_row_data:
            return

        popup = ctk.CTkToplevel(self)
        popup.overrideredirect(True)
        popup.geometry("380x160")
        popup.grab_set()

        # Center
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        popup.geometry(f"380x160+{(sw-380)//2}+{(sh-160)//2}")

        ctk.CTkLabel( popup, text="Print Patient Record As:", font=ctk.CTkFont(size=18, weight="bold") ).pack(pady=15)

        btn_frame = ctk.CTkFrame(popup, fg_color="transparent")
        btn_frame.pack(pady=10)

        ctk.CTkButton( btn_frame, text="PDF", width=100, command=lambda: self.print_pdf(popup) ).grid(row=0, column=0, padx=5)
        ctk.CTkButton( btn_frame, text="WORD", width=100, command=lambda: self.print_docx(popup) ).grid(row=0, column=1, padx=5)
        ctk.CTkButton( btn_frame, text="CSV", width=100, command=lambda: self.print_csv(popup) ).grid(row=0, column=2, padx=5)
        ctk.CTkButton( popup, text="Cancel", width=100, command=popup.destroy ).pack(pady=10)

    def get_print_data(self):
        row = self.selected_row_data
        today = datetime.now().strftime("%Y-%m-%d | %I:%M %p")

        name = f"{row[1]} {row[3]}. {row[2]}"
        age = str(row[4])
        sex = row[5]

        # FIX THESE BASED ON YOUR DB STRUCTURE
        address = f"{row[16]}, {row[15]}, {row[14]}"
        bp = row[9]
        temp = row[10]

        prescription = row[17]

        return name, today, age, sex, address, bp, temp, prescription
    
    def print_pdf(self, popup):
        popup.destroy()

        name, today, age, sex, address, bp, temp, prescription = self.get_print_data()

        temp_path = os.path.join(tempfile.gettempdir(), "patient_record.pdf")
        c = pdf_canvas.Canvas(temp_path, pagesize=letter)
        page_width, page_height = letter

        y = 750
        c.setFont("Helvetica-Bold", 12)

        # HEADER ROW
        c.drawString(40, y, f"Name: {name}")
        c.drawString(300, y, f"Date: {today}")
        c.drawString(470, y, f"Age: {age}")
        c.drawString(520, y, f"Sex: {sex}")

        # VITALS ROW
        y -= 30
        c.drawString(40, y, f"Address: {address}")
        c.drawString(300, y, f"BP: {bp}")
        c.drawString(420, y, f"Temp: {temp}")

        # PRESCRIPTION
        y -= 40
        c.drawString(40, y, "Prescription:")
        y -= 20

        c.setFont("Helvetica", 11)
        for line in prescription.splitlines():
            c.drawString(60, y, line)
            y -= 15

        c.save()
        os.startfile(temp_path)

    def print_docx(self, popup):
        from docx.shared import Pt

        popup.destroy()

        name, today, age, sex, address, bp, temp, prescription = self.get_print_data()

        safe_name = re.sub(r"[^\w\d]", "_", name)
        temp_filename = f"{safe_name}.docx"
        temp_path = os.path.join(tempfile.gettempdir(), temp_filename)

        if os.path.exists(temp_path) and self.is_file_open(temp_path):
            messagebox.showwarning(
                "Document Open",
                f"The document for {name} is already open!"
            )
            return

        today_time = datetime.now().strftime("%Y-%m-%d | %I:%M %p")

        template_path = r"C:\Users\acer\Desktop\One Drive FIles\GUI\Image\template.docx"
        doc = Document(template_path)

        # Para sa A4 page
        section = doc.sections[0]
        usable_width = section.page_width - section.left_margin - section.right_margin
        left_half_width = int(usable_width / 2)

        # ================= HEADER =================
        header = doc.add_paragraph()
        header.paragraph_format.left_indent = 0
        header.paragraph_format.right_indent = left_half_width

        r1 = header.add_run(f"\n\nName: {name}    \t")
        r1.bold = True
        r1.font.size = Pt(9)
        r2 = header.add_run(f"Date: {today_time} \t")
        r2.bold = True
        r2.font.size = Pt(9)
        r3 = header.add_run(f"Age: {age}    ")
        r3.bold = True
        r3.font.size = Pt(9)
        r4 = header.add_run(f"Sex: {sex}")
        r4.bold = True
        r4.font.size = Pt(9)

        # ================= VITALS =================
        vitals = doc.add_paragraph()
        vitals.paragraph_format.left_indent = 0
        vitals.paragraph_format.right_indent = left_half_width

        v1 = vitals.add_run(f"Address: {address}\t")
        v1.bold = True
        v1.font.size = Pt(9)
        v2 = vitals.add_run(f"\tBP: {bp}        Temp: {temp}")
        v2.bold = True
        v2.font.size = Pt(9)

        # ================= PRESCRIPTION HEADER =================
        presc_header = doc.add_paragraph()
        presc_header.paragraph_format.left_indent = 0
        presc_header.paragraph_format.right_indent = left_half_width
        presc_header.add_run("\nPrescription:").bold = True

# ================= PRESCRIPTION DETAILS =================
        # Determine which number this visit is in the patient's history (1.) (2.) ...
        try:
            row = self.selected_row_data
            patient_first = row[1]
            patient_last = row[2]
            patient_middle = row[3]
            current_visit_id = row[0]

            conn = mysql.connector.connect(
                host="localhost",
                user="root",
                password="root123",
                database="clinic_db"
            )
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id FROM patients WHERE first_name=%s AND middle_initial=%s AND last_name=%s ORDER BY date_of_visit ASC",
                (patient_first, patient_middle, patient_last)
            )
            ids = [r[0] for r in cursor.fetchall()]
            cursor.close()
            conn.close()

            history_index = ids.index(current_visit_id) + 1 if current_visit_id in ids else 1
        except Exception:
            history_index = 1

        # Medicine row numbering (1.), (2.), (3.)... per medicine in THIS visit
        medicine_index = 1

        def split_presc_line(raw_line: str):

            parts_local = raw_line.split()
            if len(parts_local) < 6:
                return None

            med_local = parts_local[0]
            dose_local = parts_local[1]

            # unit comes from parts[2] + parts[3] in your existing code
            unit_local = f"{parts_local[2]}{parts_local[3]}"

            # qty and price are last two tokens in your stored string,
            # but we will NOT print price in DOCX.
            qty_local = parts_local[-2]
            _price_local = parts_local[-1]

            # sig is everything between unit start index (4) and qty start (-2)
            sig_local = " ".join(parts_local[4:-2])

            return (med_local, dose_local, unit_local, sig_local, qty_local)

        for raw_line in prescription.split("\n"):
            line = raw_line.strip()
            if not line:
                continue

            parsed = split_presc_line(line)
            if not parsed:
                continue

            med, dose, unit_local, sig_local, qty_local = parsed

            # Line 1: "1.) Paracetamol 50mg #1"
            p1 = doc.add_paragraph()
            p1.paragraph_format.left_indent = 0
            p1.paragraph_format.right_indent = left_half_width

            r1 = p1.add_run(
                f"{medicine_index}.)   "
                f"{med:<25}"
                f"{unit_local:<15}"
                f"#{qty_local}"
            )
            medicine_index += 1
            r1.font.name = "Consolas"
            r1.font.size = Pt(10)

            # Line 2: "dosage SIG"
            sig_local = sig_local.strip()
            if sig_local:
                p2 = doc.add_paragraph()
                p2.paragraph_format.left_indent = 0
                p2.paragraph_format.right_indent = left_half_width
                # indent SIG under the medicine text
                sig_indent = " " * (len(f"{medicine_index-1}.)   ") + 1)
                # DO NOT .strip() because it removes the indentation we add
                r2 = p2.add_run(f"{sig_indent}{dose} {sig_local}")
                r2.font.name = "Consolas"
                r2.font.size = Pt(10)
            else:
                doc.add_paragraph()

        doc.save(temp_path)
        os.startfile(temp_path)
    def print_csv(self, popup):
        popup.destroy()
        name, today, age, sex, address, bp, temp, prescription = self.get_print_data()

        temp_path = os.path.join(tempfile.gettempdir(), "patient_record.csv")
        with open(temp_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Name", "Date", "Age", "Sex", "BP", "Temp", "Address", "Prescription"])
            writer.writerow([name, today, age, sex, bp, temp, address, prescription])

        os.startfile(temp_path)
        
    def is_file_open(self, filepath):
        try:
            os.rename(filepath, filepath)
            return False
        except PermissionError:
            return True 
        
    def update_scroll_frame_height(self, event=None):
        self.scroll_frame.update_idletasks()
        content_height = self.scroll_frame.winfo_reqheight()
        self.canvas.itemconfig(self.scroll_window, height=content_height)

    def select_next_row(self, event=None):
        if not self.visible_row_frames:
            return

        if self.selected_row_frame is None:
            index = 0
        else:
            try:
                index = self.visible_row_frames.index(self.selected_row_frame) + 1
            except ValueError:
                index = 0

        if index >= len(self.visible_row_frames):
            index = len(self.visible_row_frames) - 1

        self.select_row( self.visible_row_frames[index], self.visible_row_data[index] )

        self.scroll_to_row(index)

    def select_previous_row(self, event=None):
        if not self.visible_row_frames:
            return

        if self.selected_row_frame is None:
            index = 0
        else:
            try:
                index = self.visible_row_frames.index(self.selected_row_frame) - 1
            except ValueError:
                index = 0

        if index < 0:
            index = 0

        self.select_row( self.visible_row_frames[index], self.visible_row_data[index] )

        self.scroll_to_row(index)

    def scroll_to_row(self, index):
        self.scroll_frame.update_idletasks()
        row = self.visible_row_frames[index]
        y = row.winfo_y()
        height = self.scroll_frame.winfo_height()

        self.canvas.yview_moveto(y / height)
        
    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")


    def generate_avatar(self, parent, first, last):
        colors = ["#3498db", "#e67e22", "#9b59b6", "#1abc9c", "#e74c3c"]
        color = random.choice(colors)
        initials = (first[:1] + last[:1]).upper()
        avatar = ctk.CTkFrame( parent, width=130, height=130, corner_radius=65, fg_color=color ) 
        avatar.pack_propagate(False)
        ctk.CTkLabel( avatar, text=initials, font=ctk.CTkFont(size=42, weight="bold"), text_color="white" ).place(relx=0.5, rely=0.5, anchor="center")
        return avatar
    
    def format_datetime(self, dt_value):
        if not dt_value:
            return ""
        
        # Ensure it's a datetime object
        if isinstance(dt_value, str):
            try:
                dt_value = datetime.strptime(dt_value, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                return dt_value  # fallback
        
        # Format: "Apr 02, 2026 | Thursday | 07:51 PM"
        return dt_value.strftime("%b %d, %Y | %A | %I:%M %p")
    
    def apply_sort(self, value):
        self.sort_option = value
        self.refresh_table(reset_selection=True)
        
    def safe_date(self, value):
        try:
            if not value:
                return datetime.min
            return datetime.strptime(str(value).strip(), "%Y-%m-%d %H:%M:%S")
        except:
            return datetime.min
            
    def select_profile_image(self, patient_id, avatar_label):
        file_path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png *.jpg *.jpeg")])
        if not file_path:
            return
        try:
            img = Image.open(file_path)
            img_circle = self.make_circle(img)

            # --- SAVE IMAGE TO FILE SYSTEM ---
            filename = f"patient_{patient_id}.png"
            folder = r"C:\Users\acer\Desktop\One Drive FIles\GUI\Image"
            filepath = os.path.join(folder, filename)

            # Save circular image to disk
            img_circle.save(filepath, format="PNG")

            # Save filename to DB instead of BLOB
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE patients SET profile_image=%s WHERE id=%s", (filename, patient_id))
            conn.commit()
            cursor.close()
            conn.close()

            # Convert to ImageTk for display
            photo = ImageTk.PhotoImage(img_circle)

            # Update the existing label
            avatar_label.configure(image=photo)
            avatar_label.image = photo

            messagebox.showinfo("Success", "Profile picture updated!")
        except Exception as e:
            print("Error saving profile image:", e)
            messagebox.showerror("Error", "Failed to update image")
        
    def make_circle(self, img):
        # Resize to square first (130x130)
        img = img.resize((130, 130), resample=Image.Resampling.LANCZOS)

        # Create circular mask
        mask = Image.new("L", img.size, 0)
        draw = ImageDraw.Draw(mask)
        draw.ellipse((0, 0, img.size[0], img.size[1]), fill=255)

        # Apply mask to image
        output = Image.new("RGBA", img.size, (0, 0, 0, 0))
        output.paste(img, (0, 0), mask)
        return output
          
    def load_profile_from_db(self, parent, patient_id, first_name, last_name):
        import os
        from PIL import Image
        from customtkinter import CTkImage, CTkLabel

        conn = mysql.connector.connect( host="localhost", user="root", password="root123", database="clinic_db" )
        cursor = conn.cursor()
        cursor.execute("SELECT profile_image FROM patients WHERE id = %s", (patient_id,))
        result = cursor.fetchone()
        cursor.close()
        conn.close()

        folder = r"C:\Users\acer\Desktop\One Drive FIles\GUI\Image"

        if result and result[0]:
            filename = result[0]

            if isinstance(filename, bytes):
                filename = filename.decode("utf-8")

            filepath = os.path.join(folder, filename)

            if os.path.exists(filepath):
                img = Image.open(filepath).convert("RGBA").resize((120, 120))
                img = self.make_circle(img)  # make circular
            else:
                img = Image.new("RGBA", (120, 120), (200, 200, 200, 255))  # gray placeholder
        else:
            img = Image.new("RGBA", (120, 120), (200, 200, 200, 255))  # gray placeholder

        ctk_img = CTkImage(light_image=img, dark_image=img, size=(120, 120))
        avatar_label = CTkLabel(parent, image=ctk_img, text="")
        avatar_label.image = ctk_img  # keep reference
        return avatar_label

    def open_camera_ui(self, patient_id, avatar_label, parent_popup):
        import cv2
        import tkinter as tk
        from PIL import Image, ImageTk
        import io
        from tkinter import messagebox

        # If called from a modal parent, release the grab temporarily
        try:
            self.grab_release()
        except Exception:
            pass
                
        cam_window = tk.Toplevel()
        cam_window.title("Camera")
        cam_window.geometry("500x550")
        cam_window.grab_set()
        
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            messagebox.showerror("Error", "Cannot access camera")
            cam_window.destroy()
            return

        # ✅ Frame for video
        video_frame = tk.Frame(cam_window)
        video_frame.pack(fill="both", expand=True, pady=(0, 10))

        video_label = tk.Label(video_frame)
        video_label.pack(fill="both", expand=True)
        video_label.config(height=400) 
        
        # ✅ Frame for button (IMPORTANT)
        button_frame = tk.Frame(cam_window)
        button_frame.pack(side="bottom", pady=15)
        
        updating = True  # controls camera updates
        after_id = None

        def update_frame():
            nonlocal after_id
            if not updating:
                if after_id and after_id in self.after_ids:
                    self.after_ids.remove(after_id)
                return  # freeze feed
            if not video_label.winfo_exists():
                if after_id and after_id in self.after_ids:
                    self.after_ids.remove(after_id)
                return
            ret, frame = cap.read()
            if ret:
                img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                imgtk = ImageTk.PhotoImage(img)
                video_label.imgtk = imgtk
                video_label.configure(image=imgtk)
            after_id = video_label.after(30, update_frame)
            if after_id not in self.after_ids:
                self.after_ids.append(after_id)

        def capture_image():
            nonlocal updating
            updating = False  # freeze camera feed immediately

            ret, frame = cap.read()
            if not ret or frame is None:
                messagebox.showerror("Error", "Cannot capture frame. Try again.")
                updating = True  # resume if failed
                return

            pil_img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            img_circle = self.make_circle(pil_img)

            # ---------- CUSTOM CONFIRM POPUP ----------
            confirm_win = tk.Toplevel(cam_window)
            confirm_win.title("Confirm Photo")
            confirm_win.geometry("300x150")
            confirm_win.resizable(False, False)
            confirm_win.transient(cam_window)  # keep on top
            confirm_win.grab_set()             # modal
            confirm_win.focus_set()

            ctk.CTkLabel( confirm_win, text="Are you in this photo?", text_color="black", font=("Segoe UI", 12) ).pack(pady=20)

            def proceed():
                try:
                    img_bytes = io.BytesIO()
                    img_circle.save(img_bytes, format="PNG")
                    binary_data = img_bytes.getvalue()

                    # --- SAVE IMAGE TO FILE SYSTEM ---
                    filename = f"patient_{patient_id}.png"
                    folder = r"C:\Users\acer\Desktop\One Drive FIles\GUI\Image"
                    filepath = os.path.join(folder, filename)

                    # Save circular image to disk
                    img_circle.save(filepath, format="PNG")

                    # Save filename to DB instead of BLOB
                    conn = mysql.connector.connect( host="localhost", user="root", password="root123", database="clinic_db" )
                    cursor = conn.cursor()
                    cursor.execute( "UPDATE patients SET profile_image=%s WHERE id=%s", (filename, patient_id) )
                    conn.commit()
                    cursor.close()
                    conn.close()

                    new_ctk_img = CTkImage(light_image=img_circle, dark_image=img_circle, size=(130, 130))
                    avatar_label.configure(image=new_ctk_img)
                    avatar_label.image = new_ctk_img

                    # 🔥 SHOW MESSAGE FIRST
                    messagebox.showinfo("Success", "Profile updated!")

                    # 🔥 THEN CLOSE CAMERA
                    confirm_win.destroy()
                    cam_window.destroy()
                    cap.release()

                    # 🔥 VERY IMPORTANT: bring popup back to front
                    parent_popup.deiconify()   # ensure visible
                    parent_popup.lift()        # bring to front
                    parent_popup.focus_force() # force focus
                    parent_popup.grab_set()    # restore modal

                except Exception as e:
                    messagebox.showerror("Error", str(e))

            def repeat():
                confirm_win.destroy()
                nonlocal updating
                updating = True  # resume camera feed
                update_frame()   # restart frame updates

            btn_frame = ctk.CTkFrame(confirm_win, fg_color="transparent")
            btn_frame.pack(pady=10)
            ctk.CTkButton(btn_frame, text="Proceed", command=proceed, width=100).grid(row=0, column=0, padx=10)
            ctk.CTkButton(btn_frame, text="Repeat", command=repeat, width=100).grid(row=0, column=1, padx=10)
            
        # ✅ NOW BUTTON WILL ALWAYS SHOW
        capture_btn = ctk.CTkButton( button_frame, text="📸 Capture", command=capture_image, width=180, height=40, fg_color="#3498db", hover_color="#2980b9", corner_radius=10 )
        capture_btn.pack(pady=10)

        update_frame()

        def on_close():
            nonlocal after_id
            cap.release()
            # Cancel the pending after callback
            if after_id:
                try:
                    video_label.after_cancel(after_id)
                    if after_id in self.after_ids:
                        self.after_ids.remove(after_id)
                except:
                    pass
            cam_window.destroy()
            try:
                parent_popup.grab_set()   
                parent_popup.focus_set()
            except:
                pass
        cam_window.protocol("WM_DELETE_WINDOW", on_close)
