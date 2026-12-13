import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import mysql.connector

class PrescriptionPage(ctk.CTkFrame):
    def __init__(self, parent, cursor, conn, forms_page=None):
        super().__init__(parent)
        self.selected_medicines = set()
        self.forms_page = forms_page
        self.cursor = cursor
        self.conn = conn
      
        self.pack_propagate(False)
        self.rows = []
    
        # store initial appearance mode
        appearance_mode = ctk.get_appearance_mode()  # "Light" or "Dark"
        self._last_appearance_mode = appearance_mode
        canvas_bg = "#F0F0F0" if appearance_mode == "Light" else "#2b2b2b"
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
        # Title
        ctk.CTkLabel(self, text="Medicine Prescription",
                     font=ctk.CTkFont(size=24, weight="bold")).pack(pady=20)

        self.left_container = ctk.CTkFrame(self, fg_color="transparent")
        self.left_container.pack(side="left", fill="both", expand=False, padx=10, pady=10)
        
        # Detect appearance mode
        mode = ctk.get_appearance_mode()

        self.suggest_box = tk.Listbox(self,height=8,width=50,font=("Consolas", 15))
        self.suggest_box.place_forget()
   
        def on_hover(event):
            widget = event.widget
            index = widget.nearest(event.y)
            
            # Clear previous selection
            widget.selection_clear(0, tk.END)
            
            # Highlight hovered row
            widget.selection_set(index)

        self.suggest_box.bind("<Motion>", on_hover)
        
        def on_leave(event):
            event.widget.selection_clear(0, tk.END)

        self.suggest_box.bind("<Leave>", on_leave)

        self.right_container = ctk.CTkFrame(self)
        self.right_container.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        self.db_status_label = ctk.CTkLabel( self.right_container, text="", font=ctk.CTkFont(size=14, weight="bold") )
        self.db_status_label.pack()
        # Right container title
        ctk.CTkLabel(self.right_container, text="Inserted Prescriptions",
                     font=ctk.CTkFont(size=20, weight="bold")).pack(pady=10)

        # -----------------------------
        # Canvas and horizontal scrollbar for right container
        # -----------------------------
        self.right_canvas = tk.Canvas(self.right_container, height=400, highlightthickness=0, bg=canvas_bg, bd=0, relief="flat")
        self.right_canvas.pack(side="top", fill="both", expand=True)

        self.h_scrollbar = tk.Scrollbar(self.right_container, orient="horizontal", command=self.right_canvas.xview)

        self.right_rows_frame = ctk.CTkFrame(self.right_canvas, fg_color=canvas_bg, corner_radius=0, border_width=-2)
        self.right_canvas.create_window((0, 0), window=self.right_rows_frame, anchor="nw")
        self.right_rows_frame.bind("<Configure>", self.update_scroll_region)

        # Button frame in right container (hidden initially)
        self.right_button_frame = ctk.CTkFrame(self.right_container, fg_color="transparent", corner_radius=50)
        self.right_button_frame.pack_forget()

        self.paste_btn = ctk.CTkButton(self.right_button_frame,text="Paste to Form",width=150,fg_color="#3498db",hover_color="#2980b9",command=self.paste_to_form,corner_radius=10)
        self.paste_btn.pack(pady=0,padx=0)

        # --- HEADER ---
        header = ctk.CTkFrame(self.left_container, fg_color="transparent")
        header.pack(fill="x", padx=5, pady=5)

        for i in range(6):
            header.grid_columnconfigure(i, weight=1)

        ctk.CTkLabel(header, text="Medicine", width=200, anchor="w",
                     font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, padx=2, pady=2, sticky="w")
        ctk.CTkLabel(header, text="Dosage", width=100, anchor="w",
                     font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=1, padx=2, pady=2, sticky="w")
        ctk.CTkLabel(header, text="Unit", width=90, anchor="w",
                     font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=2, padx=2, pady=2, sticky="w")
        ctk.CTkLabel(header, text="SIG", width=150, anchor="w",
                     font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=3, padx=2, pady=2, sticky="w")
        ctk.CTkLabel(header, text="QTY", width=40, anchor="w",
                     font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=4, padx=(0,2), pady=2, sticky="w")
        ctk.CTkLabel(header, text="Price", width=40, anchor="w",
                     font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=5, padx=2, pady=2, sticky="w")

        add_row_btn = ctk.CTkButton(header, text="Add Prescription Row", width=150,
                                    command=self.add_row)
        add_row_btn.grid(row=0, column=6, padx=8, pady=8)

        self.rows_frame_container = ctk.CTkFrame(self.left_container, fg_color="transparent")
        self.rows_frame_container.pack(fill="both", expand=True, pady=(5,0))
        self.rows_frame_container.pack_propagate(False)

        self.left_canvas = tk.Canvas(self.rows_frame_container, highlightthickness=0, bg=canvas_bg, bd=0, width=200, height=100, relief="flat")
        self.left_canvas.pack(side="left", fill="both", expand=True)

        self.left_rows_frame = ctk.CTkFrame(self.left_canvas, fg_color=canvas_bg, corner_radius=0, border_width=-2,width=200)
        self.left_window = self.left_canvas.create_window((0,0), window=self.left_rows_frame, anchor="nw")
        self.left_rows_frame.bind("<Configure>", lambda e: self.left_canvas.configure(scrollregion=self.left_canvas.bbox("all")))
        # -----------------------------
        # SCROLLABLE FRAME FOR LEFT ROWS
        # -----------------------------
        self.left_scrollbar = tk.Scrollbar(self.rows_frame_container, orient="vertical", command=self.left_canvas.yview)
        self.left_scrollbar.pack(side="right", fill="y")
        self.left_canvas.configure(yscrollcommand=self.left_scrollbar.set)
        # -----------------------------
        # Placeholder label and Insert button inside scrollable frame
        # -----------------------------
        self.placeholder_label = ctk.CTkLabel(self.left_rows_frame,width=800,text="NO data. Add Prescription Row.",font=ctk.CTkFont(size=16),text_color="#7f8c8d",corner_radius=0,)
        self.placeholder_label.grid(row=0, column=0, padx=2, pady=5)
        self.placeholder_label.pack(pady=50, anchor="center")

        self.insert_btn_frame = ctk.CTkFrame(self.left_rows_frame, fg_color="transparent", corner_radius=50)
        self.insert_btn = ctk.CTkButton(self.insert_btn_frame,text="Insert",width=150,fg_color="#2ecc71",hover_color="#27ae60",command=self.insert_prescriptions,corner_radius=10 )
        self.insert_btn.grid(row=0, column=0, padx=0, pady=0)
        self.insert_btn_frame.pack(pady=10, anchor="center")
        self.insert_btn_frame.pack_forget()  # hidden initially
        
        def update_theme():
            # Guard: stop scheduling if widget is gone
            if not self.winfo_exists():
                return

            mode = ctk.get_appearance_mode()
            canvas_bg = "#F0F0F0" if mode == "Light" else "#2b2b2b"
            text_color = "black" if mode == "Light" else "white"

            # Update canvas background
            self.left_canvas.configure(bg=canvas_bg)
            self.right_canvas.configure(bg=canvas_bg)

            # Update left/right frames
            self.left_rows_frame.configure(fg_color=canvas_bg)
            self.right_rows_frame.configure(fg_color=canvas_bg)

            # Update all labels inside left frame
            for w in self.left_rows_frame.winfo_children():
                if isinstance(w, ctk.CTkLabel):
                    w.configure(text_color=text_color)

            # Update all labels inside right frame
            for w in self.right_rows_frame.winfo_children():
                if isinstance(w, ctk.CTkLabel):
                    w.configure(text_color=text_color)

            # Cancel previous if any (safety)
            if getattr(self, "_update_theme_after_id", None) is not None:
                try:
                    self.after_cancel(self._update_theme_after_id)
                except Exception:
                    pass
                self._update_theme_after_id = None

            self._update_theme_after_id = self.after(100, update_theme)

        # self.watch_database_changes()
        self.db_status_label.configure(text="MEDICINE .....", text_color="white")
        self._update_theme_after_id = None
        update_theme()

        # Cancel repeating after() callbacks on widget destroy to prevent
        # "invalid command name ... after script" errors.
    def destroy(self):
        if getattr(self, "_update_theme_after_id", None) is not None:
            try:
                self.after_cancel(self._update_theme_after_id)
            except Exception:
                pass
            self._update_theme_after_id = None
        super().destroy()
        
        
    def refresh_suggestions(self):
        # force refresh current suggestions if box is open
        if hasattr(self, "last_keyword") and self.last_keyword:
            results = self.search_medicines(self.last_keyword)
            self.current_results = results
            
    def add_row(self):
        # self.current_results = []
        
        if hasattr(self, "placeholder_label") and self.placeholder_label.winfo_exists():
            self.placeholder_label.pack_forget()

        row_frame = ctk.CTkFrame(self.left_rows_frame, fg_color="transparent")
        row_frame.pack(fill="x", pady=2)

        def only_letters(P):
            if P == "":
                return True  # allow empty string
            return all(c.isalpha() or c.isspace() for c in P)

        name_vcmd = (self.register(only_letters), "%P")

        presc_entry = ctk.CTkEntry(row_frame, width=200,placeholder_text="Medication Name",validate="key",validatecommand=name_vcmd, fg_color="transparent")
        presc_entry.grid(row=0, column=0, padx=2, pady=2)
        presc_entry.bind("<FocusIn>", lambda e: self.set_active_row(presc_entry, unit_var))
        # presc_entry.bind("<FocusIn>", self.force_full_refresh())
        # suggest_box = tk.Listbox(row_frame, height=8, width=50, font=("Arial", 11), fg="black",relief="solid", bd=1)
        # suggest_box.place_forget()  
        
        def on_type(event, suggest_box=self.suggest_box, entry=presc_entry):
            text = presc_entry.get().strip()
            self.last_keyword = text

            self.active_entry = presc_entry
            self.active_unit = unit_var
            self.active_amount = amount_entry
            
            suggest_box.delete(0, tk.END)

            if not text:
                suggest_box.delete(0, tk.END)
                suggest_box.place_forget()
                self.selected_medicines.clear()
                return

            results = self.search_medicines(text)
            self.current_results = results

            if not results:
                suggest_box.place_forget()
                return

            # 🔥 Step 1: get max width of each column
            name_w = max(len(str(r[1])) for r in results)
            type_w = max(len(str(r[2])) for r in results)
            unit_w = max(len(str(r[3])) for r in results)
            stock_w = max(len(str(r[4])) for r in results)
            price_w = max(len(str(r[5])) for r in results)

            # Optional: add padding space
            pad = 2

            # 🔥 Step 2: format rows aligned
            for r in results:
                display_text = (
                    f"{str(r[1]).ljust(name_w + pad)}| "
                    f"{str(r[2]).ljust(type_w + pad)}| "
                    f"{str(r[3]).ljust(unit_w + pad)}| "
                    f"{str(r[4]).ljust(stock_w + pad)}| "
                    f"{str(r[5]).ljust(price_w + pad)}"
                )
                suggest_box.insert(tk.END, display_text)

            if results:
                x = presc_entry.winfo_rootx()
                y = presc_entry.winfo_rooty() + presc_entry.winfo_height()

                suggest_box.place( x=x - self.winfo_rootx(), y=y - self.winfo_rooty(), width=max(presc_entry.winfo_width(), 750), height=150 )
                suggest_box.lift()
            else:
                suggest_box.place_forget()

        presc_entry.bind("<KeyRelease>", on_type)
        
        def on_select(event, suggest_box=self.suggest_box):
            index = self.suggest_box.curselection()
            if not index:
                return

            selected_row = self.current_results[index[0]]
            
            item_code = selected_row[0]
            medicine_name = selected_row[1]
            unit_value = selected_row[3]  
            base_price = float(selected_row[5])
            
            # self.selected_medicines.add(item_code)
            unique_key = (item_code, unit_value, medicine_name)
            self.selected_medicines.add(unique_key)
            self.rows[-1]["selected_key"] = unique_key
            self.rows[-1]["item_code"] = item_code
            
            price_entry.delete(0, "end")
            price_entry.insert(0, str(base_price))

            # store base price inside entry (important)
            price_entry.base_price = base_price 
            
            self.active_entry.delete(0, "end")
            self.active_entry.insert(0, medicine_name)

            self.active_unit.set(unit_value)

            suggest_box.place_forget()  
            update_price()
        self.suggest_box.bind("<<ListboxSelect>>", on_select)

        def only_numbers(P):
            if P == "":
                return True 
            try:
                float(P)  
                return True
            except ValueError:
                return False

        vcmd = (self.register(only_numbers), "%P")  
        amount_entry = ctk.CTkEntry(row_frame,width=60,placeholder_text="Amount",validate="key",validatecommand=vcmd)
        amount_entry.grid(row=0, column=1, padx=2, pady=2)


        unit_options = ["5 mg", "10 mg", "25 mg", "50 mg", "100 mg", "500 mg", "1000 mg","1 g","2 g","3 g","4 g","5 g", "120 mg/5 mL","250 mg/5 mL", "125 mg/5 mL", "10 mg/mL","9 g/L","100 IU/mL", "1 g vial", "2 g vial","3 g vial", "1 g vial"]
        unit_var = tk.StringVar(value=unit_options[0])
        unit_dropdown = ctk.CTkOptionMenu(row_frame, values=unit_options, variable=unit_var, width=90)
        unit_dropdown.grid(row=0, column=2, padx=2, pady=2)

        sig_options = ["Once a Day", "2x a Day", "3x A Day", "After Lunch", "Before Breakfast", "After Breakfast", "tab every 1 hour","tab every 2 hours","tab every 3 hours","tab every 4 hours","tab every 5 hours","tab every 6 hours","tab every 8 hours","tab every 12 hours","tab every 24 hours"]
        sig_var = tk.StringVar(value=sig_options[0])
        sig_dropdown = ctk.CTkOptionMenu(row_frame, values=sig_options, variable=sig_var, width=150)
        sig_dropdown.grid(row=0, column=3, padx=2, pady=2)
        
        qty_var = tk.StringVar(value="1")  # default 1
        qty_entry = ctk.CTkEntry(row_frame, width=50, placeholder_text="Qty", validate="key", validatecommand=vcmd)
        qty_entry.grid(row=0, column=4, padx=2, pady=2)
        price_entry = ctk.CTkEntry( row_frame, width=70, placeholder_text="Price", validate="key", validatecommand=vcmd )
        price_entry.grid(row=0, column=5, padx=2)
        
        def update_price(event=None):
            try:
                base = getattr(price_entry, "base_price", 0)

                qty_text = qty_entry.get().strip()

                if qty_text == "":
                    # if empty → show base price
                    price_entry.delete(0, "end")
                    price_entry.insert(0, str(int(base)))
                    return

                qty = float(qty_text)
                total = qty * base

                price_entry.delete(0, "end")
                price_entry.insert(0, str(int(round(total))))

            except:
                pass
        qty_entry.bind("<KeyRelease>", update_price)
        update_price()
        
        remove_btn = ctk.CTkButton(row_frame, text="🗑️", width=30, fg_color="#c0392b", hover_color="#e74c3c",
                                   command=lambda rf=row_frame: self.remove_left_row(rf))
        remove_btn.grid(row=0, column=6, padx=2, pady=2)

        self.rows.append({
            "frame": row_frame,
            "prescription": presc_entry,
            "amount": amount_entry,
            "unit": unit_var,
            "sig": sig_var,
            "qty": qty_entry,
            "price": price_entry, 
            "right_frame": None
        })
        self.suggest_box.tkraise()
        # Insert button below last row, centered
        self.insert_btn_frame.pack_forget()
        self.insert_btn_frame.pack(pady=10, anchor="center")

    def remove_left_row(self, row_frame):
        row_data = next((r for r in self.rows if r["frame"] == row_frame), None)
        if row_data:
            selected_key = row_data.get("selected_key")
            if selected_key and selected_key in self.selected_medicines:
                self.selected_medicines.remove(selected_key)
            if row_data["right_frame"]:
                row_data["right_frame"].destroy()
            row_data["frame"].destroy()
            self.rows.remove(row_data)

        if len(self.rows) == 0:
            self.insert_btn_frame.pack_forget()
            self.right_button_frame.pack_forget()
            self.placeholder_label.pack(pady=50, anchor="center")

        self.paste_to_form()
        self.suggest_box.place_forget()
        self.suggest_box.delete(0, tk.END)

        self.last_keyword = ""
        self.active_entry = None
       
        if hasattr(self, "last_keyword") and self.last_keyword:
            results = self.search_medicines(self.last_keyword)

            self.suggest_box.delete(0, tk.END)

            for r in results:
                display_text = f"{r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]}"
                self.suggest_box.insert(tk.END, display_text)

            if results and self.active_entry:
                self.suggest_box.place(
                    x=self.active_entry.winfo_rootx() - self.winfo_rootx(),
                    y=self.active_entry.winfo_rooty() + self.active_entry.winfo_height() - self.winfo_rooty(),
                    width=750,
                    height=150
                )
    def insert_prescriptions(self):
        has_data = False
        for row in self.rows:
            presc = row["prescription"].get().strip()
            amount = row["amount"].get().strip()
            unit = row["unit"].get()
            sig = row["sig"].get()
            qty = row["qty"].get()
            price = row["price"].get()
            
            # Reset entry colors first
            row["prescription"].configure(fg_color="white" if ctk.get_appearance_mode()=="Light" else "#2b2b2b")
            row["amount"].configure(fg_color="white" if ctk.get_appearance_mode()=="Light" else "#2b2b2b")

            # Validation: check if medicine or dosage is empty
            if not presc or not amount:
                # Highlight empty fields in red
                if not presc:
                    row["prescription"].configure(fg_color="#e74c3c")  # red highlight
                if not amount:
                    row["amount"].configure(fg_color="#e74c3c")  # red highlight
                continue  # skip insertion for this row
            
            has_data = True

            # Create or clear right_frame
            if row["right_frame"] is not None:
                right_frame = row["right_frame"]
                for w in right_frame.winfo_children():
                    w.destroy()
            else:
                right_frame = ctk.CTkFrame(self.right_rows_frame, fg_color="transparent")
                right_frame.pack(fill="x", expand=False, pady=2, padx=10)
                row["right_frame"] = right_frame

            # Configure right_frame columns
            for i in range(5):
                right_frame.grid_columnconfigure(i, weight=0)

            # Insert values into right frame
            ctk.CTkLabel(right_frame, text=presc, anchor="w", width=180).grid(row=0, column=0, sticky="w", padx=0, pady=4)
            ctk.CTkLabel(right_frame, text=amount, anchor="w", width=40).grid(row=0, column=1, sticky="w", padx=0, pady=4)
            ctk.CTkLabel(right_frame, text=unit, anchor="w", width=70).grid(row=0, column=2, sticky="w", padx=0, pady=4)
            ctk.CTkLabel(right_frame, text=sig, anchor="w", width=110).grid(row=0, column=3, sticky="w", padx=0, pady=4)
            ctk.CTkLabel(right_frame, text=qty, anchor="w", width=110).grid(row=0, column=4, sticky="w", padx=0, pady=4)
            ctk.CTkLabel(right_frame, text=price, anchor="w", width=70).grid(row=0, column=5, sticky="w")

        if has_data:
            self.right_button_frame.pack(side="top", pady=10)
        else:
            self.right_button_frame.pack_forget()

        self.update_scroll_region()
        
        if hasattr(self, "medicine_page") and self.medicine_page:
            self.medicine_page.after(0, self.medicine_page.load_table_data)
        
    # -------------------
    # SCROLLBAR MANAGEMENT
    # -------------------
    def update_scroll_region(self, event=None):
        self.after_idle(self._update_scroll_logic)

    def _update_scroll_logic(self):
        self.right_canvas.update_idletasks()
        self.right_canvas.config(scrollregion=self.right_canvas.bbox("all"))

        canvas_width = self.right_canvas.winfo_width()
        content_width = self.right_rows_frame.winfo_reqwidth()
        
        if canvas_width <= 1:
            self.right_canvas.configure(xscrollcommand=None)
            self.h_scrollbar.pack_forget()
            return

        if content_width > canvas_width:
            self.right_canvas.configure(xscrollcommand=self.h_scrollbar.set)
            self.h_scrollbar.pack(side="bottom", fill="x")
        else:
            self.right_canvas.xview_moveto(0)
            self.right_canvas.configure(xscrollcommand=None)
            self.h_scrollbar.pack_forget()

    def paste_to_form(self):
        prescriptions = self.get_all_prescriptions()
        print("Pasting to form:", prescriptions)
        
    def get_all_prescriptions(self):
        data = []
        for r in self.rows:
            presc = r["prescription"].get()
            amount = r["amount"].get()
            unit = r["unit"].get()
            sig = r["sig"].get()
            qty = r["qty"].get() 
            price = r["price"].get()
            if presc:
                data.append((presc, amount, unit, sig, qty, price))
        return data
    
    def paste_to_form(self):
        if not hasattr(self, "forms_page") or self.forms_page is None:
            return

        prescriptions = self.get_all_prescriptions()

        COL_MED = 18
        COL_DOS = 8
        COL_UNIT = 10
        COL_SIG = 20
        COL_QTY = 6
        COL_PRICE = 8 

        lines = []

        # Rows
        for presc, amount, unit, sig, qty, price in prescriptions:
            line = ( presc.ljust(COL_MED) + amount.ljust(COL_DOS) + unit.ljust(COL_UNIT) + sig.ljust(COL_SIG) + qty.ljust(COL_QTY) + price.ljust(COL_PRICE) )
            lines.append(line)

        final_text = "\n".join(lines)

        # Paste into FormsPage textbox
        self.forms_page.prescription.delete("1.0", "end")
        self.forms_page.prescription.insert("1.0", final_text)
        # print("FORMS PAGE:", self.forms_page)
    def update_forms_prescription(self):
        if not hasattr(self, "forms_page") or self.forms_page is None:
            return

        # Build formatted string
        lines = []
        for r in self.rows:
            presc = r["prescription"].get()
            amount = r["amount"].get()
            unit = r["unit"].get()
            sig = r["sig"].get()
            qty = r["qty"].get()
            if presc:  # only non-empty rows
                # Use fixed width columns for alignment
                line = f"{presc:<40} {amount:<12} {unit:<16} {sig:<20} {qty}"
                lines.append(line)

        formatted_text = "\n".join(lines)
        
    # --- Dynamic Canvas Mode Update ---
    
    def search_medicines(self, keyword):
        self.conn.commit()

        self.cursor.execute(""" SELECT item_code, name, type, unit, stock, price FROM medicines WHERE name LIKE %s AND stock > 0 ORDER BY name ASC LIMIT 10 """, (keyword + "%",))
        results = self.cursor.fetchall()
        filtered = [
            r for r in results
            if (r[0], r[3], r[1]) not in self.selected_medicines
        ]
        return filtered
        
    def force_full_refresh(self):
        self.current_results = []
        self.last_keyword = ""

        self.suggest_box.delete(0, tk.END)
        self.suggest_box.place_forget()
            
    def set_active_row(self, entry, unit_var):
        self.active_entry = entry
        self.active_unit = unit_var
