import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
from pyzbar import pyzbar  
import qrcode
import cv2
import mysql.connector
from PIL import Image, ImageTk
from customtkinter import CTkImage
import random, time, io
from datetime import datetime, date
import calendar
import threading

class MedicinePage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self._report_refresh_scheduled = False
        
        self.report_page = None
        self.app = None
        
        self.grid_columnconfigure(0, weight=1)
        # ----------------- ENTRIES / PAGINATION ----------------- #
        self.entries_var = tk.StringVar(value="10")  
        self.entries_per_page = int(self.entries_var.get())
        self.current_page = 1
        self.total_entries = 0
        self.total_pages = 1

        self._last_count = 0
        self._last_time = None

        self.entries_var.trace("w", lambda *args: self.on_entries_change())
      
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *args: self.on_search())
        
        self.near_expiry_filter = False  
        self.near_expiry_count = 0
        self.out_of_stock_filter = False  
        self.out_of_stock_count = 0
        self.selected_items = set()
              # ----------------- DATABASE ----------------- #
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

        # ----------------- TITLE ----------------- #
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.pack(padx=8, pady=(20, 5))

        title_label = ctk.CTkLabel( title_frame, text="Medicine Management", font=ctk.CTkFont(size=24, weight="bold") )
        title_label.pack(side="left")

        self.status_label = ctk.CTkLabel(
            title_frame,
            text="",
            font=ctk.CTkFont(size=14),
            text_color="green"
        )
        self.status_label.pack(side="right")
        
        # ----------------- TOP BUTTONS ----------------- #
        top_btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        top_btn_frame.pack(anchor="nw", padx=8, pady=5)

        ctk.CTkButton(top_btn_frame, text="New Stock +", command=self.open_new_stock_modal, height=35, font=ctk.CTkFont(weight="bold", size=14)).grid(row=0, column=0, padx=5)
        self.delete_btn = ctk.CTkButton(top_btn_frame, text="Remove Selected 🗑️", command=self.delete_selected, state="disabled", height=35, font=ctk.CTkFont(weight="bold", size=14), fg_color="#d11a2a", hover_color="#a50f1c")
        self.delete_btn.grid(row=0, column=1, padx=5)
        self.update_btn = ctk.CTkButton( top_btn_frame, text="Update ✏️", command=self.open_update_modal, state="disabled", height=35, font=ctk.CTkFont(weight="bold", size=14), fg_color="#1f6aa5", hover_color="#144a75" )
        self.update_btn.grid(row=0, column=2, padx=5)
        
        # ----------------- SHOW ENTRIES + SEARCH ----------------- #
        entries_search_frame = ctk.CTkFrame(self, fg_color="transparent")
        entries_search_frame.pack(fill="x", padx=8, pady=(5, 10))
       
        ctk.CTkLabel(entries_search_frame, text="Show", font=ctk.CTkFont(size=14)).grid(row=0, column=0, padx=(0,5), sticky="w")

        entries_options = [str(i) for i in range(1,11)]
        ctk.CTkOptionMenu(entries_search_frame, values=entries_options, variable=self.entries_var, width=60).grid(row=0, column=1, padx=(0,10), sticky="w")

        ctk.CTkLabel(entries_search_frame, text="entries", font=ctk.CTkFont(size=14)).grid(row=0, column=2, sticky="w")

        near_expiry_frame = ctk.CTkFrame(entries_search_frame, fg_color="transparent")
        near_expiry_frame.grid(row=0, column=3, padx=(20, 10), sticky="w")
        near_expiry_frame.bind("<Button-1>", lambda e: self.toggle_near_expiry_filter())
        
        self.near_expiry_text = ctk.CTkLabel(near_expiry_frame, text="No. Near Expiry:", font=ctk.CTkFont(size=14, weight="bold"), text_color="#f5a524", cursor="hand2")
        self.near_expiry_text.pack(side="left", padx=(0, 8))
        self.near_expiry_text.bind("<Button-1>", lambda e: self.toggle_near_expiry_filter())
        
        self.near_expiry_pill = ctk.CTkLabel(near_expiry_frame, text="0", font=ctk.CTkFont(size=12, weight="bold"), text_color="white", fg_color="#f5a524", corner_radius=999, height=22, padx=10, cursor="hand2")
        self.near_expiry_pill.pack(side="left")
        self.near_expiry_pill.bind("<Button-1>", lambda e: self.toggle_near_expiry_filter())

        out_of_stock_frame = ctk.CTkFrame(entries_search_frame, fg_color="transparent")
        out_of_stock_frame.grid(row=0, column=4, padx=(0, 10), sticky="w")
        out_of_stock_frame.bind("<Button-1>", lambda e: self.toggle_out_of_stock_filter())
        
        self.out_of_stock_text = ctk.CTkLabel(out_of_stock_frame, text="No. Out-of-Stock:", font=ctk.CTkFont(size=14, weight="bold"), text_color="#e63946", cursor="hand2")
        self.out_of_stock_text.pack(side="left", padx=(0, 8))
        self.out_of_stock_text.bind("<Button-1>", lambda e: self.toggle_out_of_stock_filter())
        
        self.out_of_stock_pill = ctk.CTkLabel(out_of_stock_frame, text="0", font=ctk.CTkFont(size=12, weight="bold"), text_color="white", fg_color="#e63946", corner_radius=999, height=22, padx=10, cursor="hand2")
        self.out_of_stock_pill.pack(side="left")
        self.out_of_stock_pill.bind("<Button-1>", lambda e: self.toggle_out_of_stock_filter())

        ctk.CTkLabel(entries_search_frame, text="Search:", font=ctk.CTkFont(size=14)).grid(row=0, column=5, padx=(0,5), sticky="e")
        ctk.CTkEntry(entries_search_frame, textvariable=self.search_var, width=200).grid(row=0, column=6, sticky="e")

        entries_search_frame.grid_columnconfigure(0, weight=0)
        entries_search_frame.grid_columnconfigure(1, weight=0)
        entries_search_frame.grid_columnconfigure(2, weight=1)
        entries_search_frame.grid_columnconfigure(3, weight=0)
        entries_search_frame.grid_columnconfigure(4, weight=0)
        entries_search_frame.grid_columnconfigure(5, weight=0)
        entries_search_frame.grid_columnconfigure(6, weight=0)
        
        # ----------------- TABLE ----------------- #
        self.table_frame = ctk.CTkFrame(self)
        self.table_frame.pack(fill="both", expand=True, padx=8, pady=10)

        # ---------- HEADER (FIXED) ---------- #
        headers = [
            "⇅", "Item Code", "Medicine Name", "Type", "Unit",
            "Purchased Date", "Stock", "Price", "Expiry Date"
        ]

        self.header_frame = ctk.CTkFrame(self.table_frame)
        self.header_frame.pack(fill="x")

        self.column_widths = [60, 140, 200, 120, 120, 160, 150, 100, 160]
        for i, (h, w) in enumerate(zip(headers, self.column_widths)):
            self.header_frame.grid_columnconfigure(i, weight=w, minsize=0)
            lbl = ctk.CTkLabel(self.header_frame,text=h,height=50,anchor="center",font=ctk.CTkFont(weight="bold", size=18))
            lbl.grid(row=0, column=i, padx=(0 if i == 0 else 8, 0 if i == len(headers) - 1 else 8), pady=0, sticky="nsew")
            
        # ---------- SCROLLABLE BODY ---------- #
        self.table_scroll = ctk.CTkScrollableFrame(self.table_frame, height=500)  
        self.table_scroll.pack(fill="both", expand=True)

        for i, w in enumerate(self.column_widths):
            self.table_scroll.grid_columnconfigure(i, weight=w, minsize=0)

        self.bind("<Map>", lambda _event: self.after_idle(self.refresh_table_layout), add="+")
           
        # Pagination frame
        self.pagination_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.pagination_frame.pack(fill="x", padx=8, pady=(0, 10))

        # Left info label
        self.entries_info_label = ctk.CTkLabel(self.pagination_frame, text="Showing 0 to 0 of 0 entries")
        self.entries_info_label.pack(side="left")

        # Right buttons + page label in a sub-frame
        right_frame = ctk.CTkFrame(self.pagination_frame, fg_color="transparent")
        right_frame.pack(side="right")

        self.prev_btn = ctk.CTkButton(right_frame, text="Previous", command=lambda: self.change_page(-1), width=100)
        self.prev_btn.pack(side="left", padx=(0,5))

        self.page_label = ctk.CTkLabel(right_frame, text="1 / 1")
        self.page_label.pack(side="left", padx=5)

        self.next_btn = ctk.CTkButton(right_frame, text="Next", command=lambda: self.change_page(1), width=100)
        self.next_btn.pack(side="left", padx=(5,0))
        
        # self.last_update_time = None
        self.load_table_data()
        # self.after(2000, self.watch_database_changes)

    def refresh_table_layout(self):
        if not self.winfo_exists() or not self.winfo_ismapped():
            return

        self.update_idletasks()
        self.table_frame.update_idletasks()
        self.header_frame.update_idletasks()
        self.table_scroll.update_idletasks()
        
    def toggle_near_expiry_filter(self):
        self.near_expiry_filter = not self.near_expiry_filter
        self.current_page = 1
        
        # Change pill and text color to indicate active state
        if self.near_expiry_filter:
            self.near_expiry_pill.configure(fg_color="#1f6aa5")  # Blue when active
            self.near_expiry_text.configure(text_color="#1f6aa5")  # Blue when active
        else:
            self.near_expiry_pill.configure(fg_color="#f5a524")  # Orange when inactive
            self.near_expiry_text.configure(text_color="#f5a524")  # Orange when inactive
        
        self.load_table_data()
    
    def toggle_out_of_stock_filter(self):
        """Toggle the out-of-stock filter on/off"""
        self.out_of_stock_filter = not self.out_of_stock_filter
        self.current_page = 1
        
        # Change pill and text color to indicate active state
        if self.out_of_stock_filter:
            self.out_of_stock_pill.configure(fg_color="#1f6aa5")  # Blue when active
            self.out_of_stock_text.configure(text_color="#1f6aa5")  # Blue when active
        else:
            self.out_of_stock_pill.configure(fg_color="#e63946")  # Red when inactive
            self.out_of_stock_text.configure(text_color="#e63946")  # Red when inactive
        
        self.load_table_data()
    
    def on_search(self):
        self.current_page = 1
        self.load_table_data()
        
    def load_table_data(self):
        self.conn.ping(reconnect=True)
        self.cursor = self.conn.cursor(buffered=True)
        self.conn.rollback() 
        
        # Clear old rows p
        for widget in self.table_scroll.winfo_children():
            widget.destroy()
        self.table_scroll.update_idletasks()
        self.update_idletasks()

        # Determine LIMIT and OFFSET
        self.entries_per_page = int(self.entries_var.get())
        offset = (self.current_page - 1) * self.entries_per_page
        
        # Count near expiry medicines (for label)
        self.cursor.execute(""" SELECT COUNT(*) FROM medicines WHERE expiry BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 1 MONTH) AND stock > 0 """)
        self.near_expiry_count = self.cursor.fetchone()[0]
        self.near_expiry_pill.configure(text=str(self.near_expiry_count))
        
        # Count out-of-stock medicines (for label)
        self.cursor.execute(""" SELECT COUNT(*) FROM medicines WHERE stock = 0 """)
        self.out_of_stock_count = self.cursor.fetchone()[0]
        self.out_of_stock_pill.configure(text=str(self.out_of_stock_count))
        
        # Count total entries
        search = self.search_var.get().strip()
        
        if self.near_expiry_filter and self.out_of_stock_filter:
            # Both filters active - should not happen, but handle it
            if search:
                count_query = """ SELECT COUNT(*) FROM medicines WHERE (item_code LIKE %s OR name LIKE %s) AND expiry BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 1 MONTH) AND stock > 0 """
                like = f"%{search}%"
                self.cursor.execute(count_query, (like, like))
            else:
                count_query = """ SELECT COUNT(*) FROM medicines WHERE expiry BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 1 MONTH) AND stock > 0 """
                self.cursor.execute(count_query)
        elif self.near_expiry_filter:
            # Filter by near expiry only
            if search:
                count_query = """ SELECT COUNT(*) FROM medicines WHERE (item_code LIKE %s OR name LIKE %s) AND expiry BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 1 MONTH) AND stock > 0 """
                like = f"%{search}%"
                self.cursor.execute(count_query, (like, like))
            else:
                count_query = """ SELECT COUNT(*) FROM medicines WHERE expiry BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 1 MONTH) AND stock > 0 """
                self.cursor.execute(count_query)
        elif self.out_of_stock_filter:
            # Filter by out-of-stock only
            if search:
                count_query = """ SELECT COUNT(*) FROM medicines WHERE (item_code LIKE %s OR name LIKE %s) AND stock = 0 """
                like = f"%{search}%"
                self.cursor.execute(count_query, (like, like))
            else:
                count_query = """ SELECT COUNT(*) FROM medicines WHERE stock = 0 """
                self.cursor.execute(count_query)
        else:
            # No filters
            if search:
                count_query = """ SELECT COUNT(*) FROM medicines WHERE item_code LIKE %s OR name LIKE %s """
                like = f"%{search}%"
                self.cursor.execute(count_query, (like, like))
            else:
                self.cursor.execute("SELECT COUNT(*) FROM medicines")
            
        self.total_entries = self.cursor.fetchone()[0]
        self.total_pages = max(1, (self.total_entries + self.entries_per_page - 1) // self.entries_per_page)
    
        # ----------------- SEARCH + FETCH WITH FILTERS ----------------- #
        search = self.search_var.get().strip()
        
        if self.near_expiry_filter and self.out_of_stock_filter:
            # Both filters active
            if search:
                like = f"%{search}%"
                query = """ SELECT id, item_code, name, type, unit, purchased, stock, price, expiry FROM medicines WHERE (item_code LIKE %s OR name LIKE %s) AND expiry BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 1 MONTH) AND stock > 0 LIMIT %s OFFSET %s
                """
                self.cursor.execute(query, (like, like, self.entries_per_page, offset))
            else:
                query = """ SELECT id, item_code, name, type, unit, purchased, stock, price, expiry FROM medicines WHERE expiry BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 1 MONTH) AND stock > 0 LIMIT %s OFFSET %s
                """
                self.cursor.execute(query, (self.entries_per_page, offset))
        elif self.near_expiry_filter:
            # Filter by near expiry only
            if search:
                like = f"%{search}%"
                query = """ SELECT id, item_code, name, type, unit, purchased, stock, price, expiry FROM medicines WHERE (item_code LIKE %s OR name LIKE %s) AND expiry BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 1 MONTH) AND stock > 0 LIMIT %s OFFSET %s
                """
                self.cursor.execute(query, (like, like, self.entries_per_page, offset))
            else:
                query = """ SELECT id, item_code, name, type, unit, purchased, stock, price, expiry FROM medicines WHERE expiry BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 1 MONTH) AND stock > 0 LIMIT %s OFFSET %s """
                self.cursor.execute(query, (self.entries_per_page, offset))
        elif self.out_of_stock_filter:
            # Filter by out-of-stock only
            if search:
                like = f"%{search}%"
                query = """ SELECT id, item_code, name, type, unit, purchased, stock, price, expiry FROM medicines WHERE (item_code LIKE %s OR name LIKE %s) AND stock = 0 LIMIT %s OFFSET %s """
                self.cursor.execute(query, (like, like, self.entries_per_page, offset))
            else:
                query = """ SELECT id, item_code, name, type, unit, purchased, stock, price, expiry FROM medicines WHERE stock = 0 LIMIT %s OFFSET %s """
                self.cursor.execute(query, (self.entries_per_page, offset))
        else:
            # No filters
            if search:
                like = f"%{search}%"
                query = """ SELECT id, item_code, name, type, unit, purchased, stock, price, expiry FROM medicines WHERE item_code LIKE %s OR name LIKE %s LIMIT %s OFFSET %s """
                self.cursor.execute(query, (like, like, self.entries_per_page, offset))
            else:
                query = """ SELECT id, item_code, name, type, unit, purchased, stock, price, expiry FROM medicines LIMIT %s OFFSET %s """
                self.cursor.execute(query, (self.entries_per_page, offset))
        rows = self.cursor.fetchall()
      

        # Update entries info label
        start = offset + 1 if self.total_entries > 0 else 0
        end = offset + len(rows)
        self.entries_info_label.configure(text=f"Showing {start} to {end} of {self.total_entries} entries")

        # Update page label
        self.page_label.configure(text=f"{self.current_page} / {self.total_pages}")

        # Enable/disable buttons
        self.prev_btn.configure(state="normal" if self.current_page > 1 else "disabled")
        self.next_btn.configure(state="normal" if self.current_page < self.total_pages else "disabled")

        # Populate table rows
        for row_index, row in enumerate(rows):
            row_id = row[0] 
            item_code = row[1]  # unique ID from DB
            var = tk.IntVar(value=0)

            def on_check(rid=row_id, var=var):
                if var.get() == 1:
                    self.selected_items.add(rid)
                else:
                    self.selected_items.discard(rid)
                    
                state = "normal" if self.selected_items else "disabled"
                self.delete_btn.configure(state=state)
                self.update_btn.configure(state=state)
           
            cell_frame = ctk.CTkFrame(self.table_scroll, fg_color="transparent")
            cell_frame.grid(row=row_index, column=0, sticky="nsew")
            chk = ctk.CTkCheckBox(cell_frame, text="", variable=var, width=20, command=on_check)
            chk.pack(expand=True)

            values = [ item_code, row[2], row[3], row[4], row[5], row[6], row[7], row[8], ]

            for col_index, value in enumerate(values, start=1):
                if col_index == 6:
                    stock = int(value)
                    
                    if stock == 0:
                        status_text = "Out of Stock"
                        fg = "#d11a2a"
                    elif stock <= 10:
                        status_text = "Low of Stock"
                        fg = "#f5a524"
                    else:
                        status_text = "In Stock"
                        fg = "#1f8f3a"
                    
                    outer = ctk.CTkFrame(self.table_scroll, fg_color="transparent")
                    outer.grid(row=row_index, column=col_index, padx=8, pady=5, sticky="e")

                    num_lbl = ctk.CTkLabel( outer, text=str(stock), font=ctk.CTkFont(size=18, weight="bold") )
                    num_lbl.pack(side="left", padx=(0, 6))

                    # status pill
                    pill_lbl = ctk.CTkLabel( outer, text=status_text, fg_color=fg, text_color="white", corner_radius=999, font=ctk.CTkFont(size=10, weight="bold"), height=22, padx=8 )
                    pill_lbl.pack(side="left")

                else:
                    if isinstance(value, datetime):
                        value = value.strftime("%Y-%m-%d")
                    lbl = ctk.CTkLabel( self.table_scroll, text=str(value), anchor="center", font=ctk.CTkFont(size=18), height=50 )
                    lbl.grid(row=row_index, column=col_index, padx=(8, 0 if col_index == len(values) else 8), pady=0, sticky="nsew")
                
        self._last_count = self.total_entries
        self.cursor.execute("SELECT MAX(updated_at) FROM medicines")
        self._last_time = self.cursor.fetchone()[0]   
           
        if self.app:
            try:
                self.trigger_report_refresh()
            except Exception as e:
                print("Report refresh failed:", e)
                
    def change_page(self, delta):
        self.current_page = max(1, min(self.current_page + delta, self.total_pages))
        self.load_table_data()

    def on_entries_change(self):
        self.current_page = 1
        self.load_table_data()
    
    # ----------------- SAVE + QR ----------------- #
    def open_new_stock_modal(self):
        # Create modal window
        modal = ctk.CTkToplevel(self)
        modal.title("Add New Medicine")
        width = 350
        height = 550
        # Get parent window position & size
        self.update_idletasks()
        screen_width = modal.winfo_screenwidth()
        screen_height = modal.winfo_screenheight()

        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)

        modal.geometry(f"{width}x{height}+{x}+{y}")

        modal.grab_set()
        
        modal.focus()
        modal.transient(self)  # keeps it on top of parent

        # Form inside modal
        form = ctk.CTkFrame(modal, fg_color="transparent")
        form.pack(pady=10)

        # --- Item Code (auto 11-digit random number) ---
        self.modal_item_code = ctk.CTkEntry(form, placeholder_text="Item Code (Auto)", width=250)
        self.modal_item_code.grid(row=0, column=0, padx=10, pady=5)
        self.modal_item_code.insert(0, str(random.randint(10**10, 10**11 - 1)))
        self.modal_item_code.configure(state="disabled")  # Make it read-only

        # --- Medicine Name ---
        self.modal_name_entry = ctk.CTkEntry(form, placeholder_text="Medicine Name", width=250)
        self.modal_name_entry.grid(row=1, column=0, padx=10, pady=5)
        # --- Type ---
        type_options = ["Tablet", "Capsule", "Solution", "Syrup"]
        self.type_var = tk.StringVar(value=type_options[0])  # default selection
        self.modal_type_dropdown = ctk.CTkOptionMenu(form, values=type_options, variable=self.type_var, width=250)
        self.modal_type_dropdown.grid(row=2, column=0, padx=10, pady=5)
        # --- Unit  ---
        unit_options = ["5 mg", "10 mg", "25 mg", "50 mg", "100 mg", "500 mg", "1000 mg","1 g","2 g","3 g","4 g","5 g", "120 mg/5 mL","250 mg/5 mL", "125 mg/5 mL", "10 mg/mL","9 g/L","100 IU/mL", "1 g vial", "2 g vial","3 g vial", "1 g vial"]
        self.unit_var = tk.StringVar(value=unit_options[0])  # default selection
        self.modal_unit_dropdown = ctk.CTkOptionMenu(form, values=unit_options, variable=self.unit_var, width=250)
        self.modal_unit_dropdown.grid(row=3, column=0, padx=10, pady=5)
        # --- Purchased Date ---
        self.purchased_var = tk.StringVar()
        self.purchased_btn = ctk.CTkButton( form, text="Select Purchased Date", width=250, command=lambda: self.open_date_picker(self.purchased_var) )
        self.purchased_btn.grid(row=4, column=0, padx=10, pady=5)
        # --- Qty / Stock ---
        self.modal_stock_entry = ctk.CTkEntry(form, placeholder_text="Qty / Stock", width=250)
        self.modal_stock_entry.grid(row=5, column=0, padx=10, pady=5)
        # --- Price ---
        self.modal_price_entry = ctk.CTkEntry(form, placeholder_text="Php 0.00", width=250)
        self.modal_price_entry.grid(row=6, column=0, padx=10, pady=5)
        self.modal_price_entry.insert(0, "Php ")
        
        def keep_php_prefix(event):
            value = self.modal_price_entry.get()
            if not value.startswith("Php "):
                self.modal_price_entry.delete(0, "end")
                self.modal_price_entry.insert(0, "Php ")

        self.modal_price_entry.bind("<KeyRelease>", keep_php_prefix)
        # --- Expiry Date ---
        self.expiry_var = tk.StringVar()
        self.expiry_btn = ctk.CTkButton( form, text="Select Expiry Date", width=250, command=lambda: self.open_date_picker(self.expiry_var) )
        self.expiry_btn.grid(row=7, column=0, padx=10, pady=5)
        # --- Buttons inside modal ---
        btn_frame = ctk.CTkFrame(modal, fg_color="transparent")
        btn_frame.pack(pady=10)
        ctk.CTkButton(btn_frame, text="Generate QR & Save", command=lambda: self.save_medicine_modal(modal)).grid(row=0, column=0, padx=10)
        ctk.CTkButton(btn_frame, text="Scan QR & Save", command=self.start_scanner).grid(row=0, column=1, padx=10)
        # QR display
        self.modal_qr_label = ctk.CTkLabel(modal, text="")
        self.modal_qr_label.pack(pady=10)


    def save_medicine_modal(self, modal_window):
        # --- Get data from modal entries ---
        item_code = self.modal_item_code.get() or str(random.randint(10**10, 10**11 - 1))
        name = self.modal_name_entry.get().strip()
        type = self.type_var.get().strip()
        unit = self.unit_var.get().strip()
        purchased = self.purchased_var.get()
        stock = self.modal_stock_entry.get().strip()
        price_raw = self.modal_price_entry.get().strip()
        expiry = self.expiry_var.get()
        
        price = price_raw.replace("Php", "").strip()
        try:
            price = float(price)  # or Decimal(price)
        except ValueError:
            messagebox.showerror("Invalid Price", "Price must be a number")
            return
        # --- Validate fields ---
        if not all([name, type, unit, purchased, stock, price, expiry]):
            messagebox.showwarning("Incomplete Data", "All fields must be filled!")
            return
        # Ensure valid dates
        try:
            purchased_date = datetime.strptime(purchased, "%Y-%m-%d").date()
        except ValueError:
            messagebox.showwarning("Invalid Date", "Purchased Date must be YYYY-MM-DD")
            return
        try:
            expiry_date = datetime.strptime(expiry, "%Y-%m-%d").date()
        except ValueError:
            messagebox.showwarning("Invalid Date", "Expiry Date must be YYYY-MM-DD")
            return
        # --- Combine into QR string ---
        qr_data = f"{item_code}|{name}|{type}|{unit}|{purchased}|{stock}|{price}|{expiry}"

        # --- Generate QR ---
        import qrcode
        from PIL import Image
        from customtkinter import CTkImage

        qr = qrcode.make(qr_data)
        qr.save("temp_qr.png")

        img = Image.open("temp_qr.png").resize((150, 150))
        self.modal_qr_img = CTkImage(light_image=img, dark_image=img, size=(150, 150))
        self.modal_qr_label.configure(image=self.modal_qr_img)

        # Read QR bytes for DB
        with open("temp_qr.png", "rb") as f:
            qr_bytes = f.read()

        # --- Save to MySQL ---
        try:
            stock = int(stock)

            if stock == 0:
                status_text = "Out of Stock"
            elif stock <= 10:
                status_text = "Low of Stock"
            else:
                status_text = "In Stock"
                
            self.cursor.execute(
                """
                INSERT INTO medicines
                (item_code, name, type, unit, purchased, stock, price, expiry, qr_data, qr_image)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (item_code, name, type, unit, purchased_date, stock, price, expiry_date, qr_data, qr_bytes)
            )
            self.conn.commit()
            messagebox.showinfo("Success", "Medicine saved successfully!")
            self.load_table_data()
            self.trigger_report_refresh()  
            
            if hasattr(self, "prescription_page"):
                self.prescription_page.force_full_refresh()
            
        except Exception as e:
            messagebox.showerror("Database Error", f"Failed to save medicine:\n{e}")
    # ----------------- SCANNER ----------------- #
    def start_scanner(self):
        threading.Thread(target=self.scan_qr, daemon=True).start()

    def scan_qr(self):
        cap = cv2.VideoCapture(0)

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            barcodes = pyzbar.decode(frame)

            for barcode in barcodes:
                # Get position of QR
                x, y, w, h = barcode.rect
                # Draw rectangle (GREEN BOX)
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 3)
                # Decode data
                data = barcode.data.decode("utf-8")
                # Put text above QR
                cv2.putText(frame, data, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                print("Scanned:", data)

                # 📸 Capture QR image
                _, buffer = cv2.imencode(".png", frame)
                qr_bytes = buffer.tobytes()
                time.sleep(1)
                cap.release()
                cv2.destroyAllWindows()
                self.fill_form(data, qr_bytes)
                return

            cv2.imshow("Scan QR - Press Q to Exit", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        cap.release()
        cv2.destroyAllWindows()

    # ----------------- AUTO FILL + SAVE ----------------- #
    def fill_form(self, data, qr_bytes=None):
        parts = data.strip().split("|")

        item_code = parts[0] if len(parts) > 0 else ""
        name = parts[1] if len(parts) > 1 else ""
        type_ = parts[2] if len(parts) > 2 else ""
        unit = parts[3] if len(parts) > 3 else ""
        purchased = parts[4] if len(parts) > 4 else ""
        stock = parts[5] if len(parts) > 5 else ""
        price = parts[6] if len(parts) > 6 else ""
        try:
            price = float(price)
        except:
            price = 0.00
        expiry = parts[7] if len(parts) > 7 else ""

        # Fill modal fields if they exist
        if hasattr(self, "modal_name_entry"):
            self.modal_name_entry.delete(0, "end")
            self.modal_name_entry.insert(0, name)

        if hasattr(self, "modal_type_dropdown"):
            self.type_var.set(type_)
            
        if hasattr(self, "modal_unit_dropdown"):
            self.unit_var.set(unit)

        if hasattr(self, "modal_stock_entry"):
            self.modal_stock_entry.delete(0, "end")
            self.modal_stock_entry.insert(0, stock)
            
        if hasattr(self, "modal_price_entry"):
            self.modal_price_entry.delete(0, "end")
            self.modal_price_entry.insert(0, f"Php {price}")
            
        if hasattr(self, "modal_expiry_entry"):
            self.modal_expiry_entry.delete(0, "end")
            self.modal_expiry_entry.insert(0, expiry)
            

        # Save automatically if complete
        if all([item_code, name, type_, unit, purchased, stock, price, expiry]):
            try:
                stock = int(stock)

                if stock == 0:
                    status_text = "Out of Stock"
                elif stock <= 10:
                    status_text = "Low of Stock"
                else:
                    status_text = "In Stock"
                self.cursor.execute(
                    """
                    INSERT INTO medicines 
                    (item_code, name, type, unit, purchased, stock, price, expiry, qr_data, qr_image, stock_status)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """,
                    ( item_code, name, type_, unit, purchased, stock, price, expiry, data, qr_bytes, status_text)
                )
                self.conn.commit()

                # Show QR in modal
                if qr_bytes and hasattr(self, "modal_qr_label"):
                    img = Image.open(io.BytesIO(qr_bytes))
                    img = img.resize((150, 150))
                    self.modal_qr_img = CTkImage(light_image=img, dark_image=img, size=(150, 150))
                    self.modal_qr_label.configure(image=self.modal_qr_img)
                    
                self.after(0, self.load_table_data) 
                messagebox.showinfo("Success", "Medicine saved successfully!")
                
            except Exception as e:
                messagebox.showerror("Database Error", f"{e}")
    # ----------------- SCANNER ----------------- # 
        
    def scan_qr(self): 
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            messagebox.showerror("Camera Error", "Cannot access the camera.")
            return

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            barcodes = pyzbar.decode(frame)
            for barcode in barcodes:
                x, y, w, h = barcode.rect
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 3)
                data = barcode.data.decode("utf-8")
                cv2.putText(frame, data, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                print("Scanned:", data)

                _, buffer = cv2.imencode(".png", frame)
                qr_bytes = buffer.tobytes()
                time.sleep(1)

                cap.release()
                cv2.destroyAllWindows()
                self.fill_form(data, qr_bytes)
                return

            cv2.imshow("Scan QR - Press Q to Exit", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        cap.release()
        cv2.destroyAllWindows()
        
    def delete_selected(self):
        if not self.selected_items:
            return

        confirm = messagebox.askyesno("Confirm Delete", "Delete selected medicines?")
        if not confirm:
            return

        try:
            for rid in list(self.selected_items):
                self.cursor.execute("DELETE FROM medicines WHERE id=%s", (rid,))
                print(f"Deleted id: {rid}")
            self.conn.commit()

            messagebox.showinfo("Success", "Selected items deleted!")

            self.selected_items.clear()
            self.delete_btn.configure(state="disabled")

            self.load_table_data() 
            self.trigger_report_refresh()  
            if hasattr(self, "prescription_page"):
                 self.prescription_page.force_full_refresh()
                 
        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete selected items:\n{e}")
        
    def open_update_modal(self):
        if len(self.selected_items) != 1:
            messagebox.showwarning("Update", "Select only ONE item.")
            return
        rid = list(self.selected_items)[0]
        self.cursor.execute("""
            SELECT item_code, name, type, unit, purchased, stock, price, expiry
            FROM medicines WHERE id=%s
        """, (rid,))

        data = self.cursor.fetchone()
        if not data:
            return
        item_code, name, type_, unit, purchased, stock, price, expiry = data
        modal = ctk.CTkToplevel(self)
        modal.title("Update Medicine")
        width = 350
        height = 450
        modal.update_idletasks() 

        screen_width = modal.winfo_screenwidth()
        screen_height = modal.winfo_screenheight()

        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)

        modal.geometry(f"{width}x{height}+{x}+{y}")

        modal.grab_set()
        modal.focus()
        modal.transient(self)

        self.build_medicine_form(modal, mode="update")

        # ---------------- PRE-FILL DATA ---------------- #
        self.modal_item_code.insert(0, item_code)
        self.modal_name_entry.insert(0, name)
        self.type_var.set(type_)
        self.unit_var.set(unit)
        self.purchased_var.set(str(purchased))
        self.modal_stock_entry.insert(0, stock)
        self.modal_price_entry.delete(0, "end")
        self.modal_price_entry.insert(0, f"Php {price}")
        self.expiry_var.set(str(expiry))

        # ---------------- UPDATE BUTTON ---------------- #
        btn_frame = ctk.CTkFrame(modal, fg_color="transparent")
        btn_frame.pack(pady=10)

        def update_db():
            self.cursor.execute("""
                UPDATE medicines
                SET item_code=%s, name=%s, type=%s, unit=%s,
                    purchased=%s, stock=%s, price=%s, expiry=%s
                WHERE id=%s
            """, (
                self.modal_item_code.get(),
                self.modal_name_entry.get(),
                self.type_var.get(),
                self.unit_var.get(),
                self.purchased_var.get(),
                self.modal_stock_entry.get(),
                self.modal_price_entry.get().replace("Php", "").strip(),
                self.expiry_var.get(),
                rid
            ))

            self.conn.commit()
            self.load_table_data()
            self.trigger_report_refresh()  
            self.selected_items.clear()
            self.update_btn.configure(state="disabled")
            self.delete_btn.configure(state="disabled")

            modal.destroy()
            messagebox.showinfo("Success", "Updated successfully!")

        ctk.CTkButton(btn_frame, text="UPDATE", command=update_db).pack()
    
    def show_status(self, message, color="green"):
        self.status_label.configure(text=message, text_color=color)
        self.after(3000, lambda: self.status_label.configure(text=""))
        
    def refresh_table(self):
        self.current_page = 1
        self.load_table_data()
    
    def open_date_picker(self, target_var):

        modal = ctk.CTkToplevel(self)
        modal.title("Select Date")
        width = 340
        height = 580
        # force update so Tk knows real screen size
        modal.update_idletasks()
        x = (modal.winfo_screenwidth() // 2) - (width // 2)
        y = (modal.winfo_screenheight() // 2) - (height // 2)

        modal.geometry(f"{width}x{height}+{x}+{y}")
        modal.grab_set()
        modal.focus()
        today = datetime.today()

        # State
        self.cal_year = today.year
        self.cal_month = today.month

        frame = ctk.CTkFrame(modal)
        frame.pack(expand=True, fill="both", padx=10, pady=10)

        # --- HEADER CONTROLS ---
        header = ctk.CTkFrame(frame, fg_color="transparent")
        header.pack(pady=5)

        months = list(calendar.month_name)[1:]
        years = [str(y) for y in range(2000, 2101)]

        month_var = tk.StringVar(value=months[self.cal_month - 1])
        year_var = tk.StringVar(value=str(self.cal_year))

        def on_month_change(choice):
            self.cal_month = months.index(choice) + 1
            render_calendar()

        def on_year_change(choice):
            self.cal_year = int(choice)
            render_calendar()
        ctk.CTkOptionMenu(header, values=months, variable=month_var, command=on_month_change, width=140).pack(side="left", padx=5)
        self.year_frame = ctk.CTkScrollableFrame(header, width=90, height=0)
        self.year_frame.pack(side="left", padx=5)
        self.year_frame.pack_forget() 
        year_btn = ctk.CTkButton( header, text=str(self.cal_year), width=80, command=lambda: toggle_year_list() )
        year_btn.pack(side="left", padx=5)
        year_open = False

        def toggle_year_list():
            nonlocal year_open

            if not year_open:
                self.year_frame.pack(side="left", padx=5)
                year_open = True
            else:
                self.year_frame.pack_forget()
                year_open = False
        def select_year(y):
            self.cal_year = int(y)
            year_btn.configure(text=str(y))  # update button text
            render_calendar()
            self.year_frame.pack_forget()  # auto close after select

        for y in range(2000, 2101):
            btn = ctk.CTkButton(
                self.year_frame,
                text=str(y),
                width=70,
                height=25,
                command=lambda yy=y: select_year(yy)
            )
            btn.pack(pady=2)
            
        # --- CALENDAR BODY ---
        cal_frame = ctk.CTkFrame(frame, fg_color="transparent")
        cal_frame.pack(expand=True)

        def render_calendar():
            for widget in cal_frame.winfo_children():
                widget.destroy()

            days = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
            for i, d in enumerate(days):
                
                ctk.CTkLabel(cal_frame, text=d).grid(row=0, column=i, pady=5)
            cal = calendar.monthcalendar(self.cal_year, self.cal_month)
            
            for r, week in enumerate(cal, start=1):
                for c, day in enumerate(week):
                    if day == 0:
                        continue

                    selected_date = date(self.cal_year, self.cal_month, day)
                    # default: enabled
                    state = "normal"
                    fg = None
                    # ---------------- RULES ---------------- #
                    if target_var == self.expiry_var:
                        if selected_date < date.today():
                            state = "disabled"
                    elif target_var == self.purchased_var:
                        if selected_date > date.today():
                            state = "disabled"

                    # highlight today
                    if selected_date == date.today():
                        fg = "#1f6aa5"
                    btn = ctk.CTkButton( cal_frame, text=str(day), width=35, fg_color="#444444" if state == "disabled" else fg, state=state, command=lambda d=day: select_date(d) )
                    btn.grid(row=r, column=c, padx=2, pady=2)

        def select_date(day):
            date_str = f"{self.cal_year}-{self.cal_month:02d}-{day:02d}"
            target_var.set(date_str)

            if target_var == self.purchased_var:
                self.purchased_btn.configure(text=date_str)
            elif target_var == self.expiry_var:
                self.expiry_btn.configure(text=date_str)

            modal.destroy()

        render_calendar()
        
    def select_date(self, day, month, year, target_var, modal):
        date_str = f"{year}-{month:02d}-{day:02d}"
        target_var.set(date_str)

        # Update button text
        if target_var == self.purchased_var:
            self.purchased_btn.configure(text=date_str)
        elif target_var == self.expiry_var:
            self.expiry_btn.configure(text=date_str)

        modal.destroy()
    def is_future_date(self, y, m, d):
        return date(y, m, d) > date.today()

    def is_past_date(self, y, m, d):
        return date(y, m, d) < date.today()
    
    def build_medicine_form(self, modal, mode="new"):
        form = ctk.CTkFrame(modal, fg_color="transparent")
        form.pack(pady=10)

        # --- Item Code ---
        self.modal_item_code = ctk.CTkEntry(form, width=250)
        self.modal_item_code.grid(row=0, column=0, padx=10, pady=5)

        if mode == "new":
            self.modal_item_code.insert(0, str(random.randint(10**10, 10**11 - 1)))
            self.modal_item_code.configure(state="disabled")

        # --- Medicine Name ---
        self.modal_name_entry = ctk.CTkEntry(form, width=250)
        self.modal_name_entry.grid(row=1, column=0, padx=10, pady=5)

        # --- Type ---
        type_options = ["Tablet", "Capsule", "Solution", "Syrup"]
        self.type_var = tk.StringVar(value=type_options[0])
        self.modal_type_dropdown = ctk.CTkOptionMenu(
            form, values=type_options, variable=self.type_var, width=250
        )
        self.modal_type_dropdown.grid(row=2, column=0, padx=10, pady=5)

        # --- Unit ---
        unit_options = ["5 mg","10 mg","25 mg","50 mg","100 mg","500 mg","1000 mg",
                        "1 g","2 g","3 g","4 g","5 g","120 mg/5 mL","250 mg/5 mL",
                        "125 mg/5 mL","10 mg/mL","9 g/L","100 IU/mL","1 g vial"]

        self.unit_var = tk.StringVar(value=unit_options[0])
        self.modal_unit_dropdown = ctk.CTkOptionMenu(
            form, values=unit_options, variable=self.unit_var, width=250
        )
        self.modal_unit_dropdown.grid(row=3, column=0, padx=10, pady=5)

        # --- Purchased Date ---
        self.purchased_var = tk.StringVar()
        self.purchased_btn = ctk.CTkButton(
            form, text="Select Purchased Date",
            width=250,
            command=lambda: self.open_date_picker(self.purchased_var)
        )
        self.purchased_btn.grid(row=4, column=0, padx=10, pady=5)

        # --- Stock ---
        self.modal_stock_entry = ctk.CTkEntry(form, width=250)
        self.modal_stock_entry.grid(row=5, column=0, padx=10, pady=5)

        # --- Price ---
        self.modal_price_entry = ctk.CTkEntry(form, width=250)
        self.modal_price_entry.grid(row=6, column=0, padx=10, pady=5)
        self.modal_price_entry.insert(0, "Php ")

        def keep_php_prefix(event):
            if not self.modal_price_entry.get().startswith("Php "):
                self.modal_price_entry.delete(0, "end")
                self.modal_price_entry.insert(0, "Php ")

        self.modal_price_entry.bind("<KeyRelease>", keep_php_prefix)

        # --- Expiry ---
        self.expiry_var = tk.StringVar()
        self.expiry_btn = ctk.CTkButton(
            form, text="Select Expiry Date",
            width=250,
            command=lambda: self.open_date_picker(self.expiry_var)
        )
        self.expiry_btn.grid(row=7, column=0, padx=10, pady=5)

        return form
    
    def trigger_report_refresh(self):
        if self._report_refresh_scheduled:
            return

        self._report_refresh_scheduled = True

        def do_refresh():
            if self.app and "Report" in self.app.pages:
                self.app.pages["Report"].load_medicine_data(datetime.now().date())
            self._report_refresh_scheduled = False

        self.after(500, do_refresh)
        