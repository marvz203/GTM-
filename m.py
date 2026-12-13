import customtkinter as ctk
import tkinter as tk

class MedicinePage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self.pack_propagate(False)
        self.rows = []

        # Title
        ctk.CTkLabel(self, text="Medicine Prescription",
                     font=ctk.CTkFont(size=24, weight="bold")).pack(pady=20)

        # Left and Right container
        self.left_container = ctk.CTkFrame(self)
        self.left_container.pack(side="left", fill="both", expand=False, padx=10, pady=10)

        self.right_container = ctk.CTkFrame(self)
        self.right_container.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        # Right container title
        ctk.CTkLabel(self.right_container, text="Inserted Prescriptions",
                     font=ctk.CTkFont(size=20, weight="bold")).pack(pady=10)

        # -----------------------------
        # Canvas and horizontal scrollbar for right container
        # -----------------------------
        self.right_canvas = tk.Canvas(self.right_container, height=400, bg="#2b2b2b", highlightthickness=0)
        self.right_canvas.pack(side="top", fill="both", expand=True)

        self.h_scrollbar = tk.Scrollbar(self.right_container, orient="horizontal", command=self.right_canvas.xview)
        # DO NOT pack here initially

        self.right_rows_frame = ctk.CTkFrame(self.right_canvas, fg_color="transparent")
        self.right_canvas.create_window((0, 0), window=self.right_rows_frame, anchor="nw")
        self.right_rows_frame.bind("<Configure>", self.update_scroll_region)

        # Button frame in right container (hidden initially)
        self.right_button_frame = ctk.CTkFrame(self.right_container, fg_color="transparent")
        self.right_button_frame.pack_forget()

        # Paste to Form button (hidden initially)
        self.paste_btn = ctk.CTkButton(
            self.right_button_frame,
            text="Paste to Form",
            width=150,
            fg_color="#3498db",
            hover_color="#2980b9",
            command=self.paste_to_form
        )
        self.paste_btn.pack(pady=10)

        # --- HEADER ---
        header = ctk.CTkFrame(self.left_container, fg_color="#2b2b2b", corner_radius=12)
        header.pack(fill="x", padx=5, pady=5)

        header.grid_columnconfigure(0, weight=1)
        header.grid_columnconfigure(1, weight=1)
        header.grid_columnconfigure(2, weight=1)
        header.grid_columnconfigure(3, weight=1)
        header.grid_columnconfigure(4, weight=1)

        ctk.CTkLabel(header, text="Medicine", width=200, anchor="w",
                     font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, padx=8, pady=8)
        ctk.CTkLabel(header, text="Dosage", width=100, anchor="w",
                     font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=1, padx=8, pady=8)
        ctk.CTkLabel(header, text="Unit", width=90, anchor="w",
                     font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=2, padx=8, pady=8)
        ctk.CTkLabel(header, text="SIG", width=150, anchor="w",
                     font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=3, padx=8, pady=8)

        add_row_btn = ctk.CTkButton(header, text="Add Prescription Row", width=150,
                                    command=self.add_row)
        add_row_btn.grid(row=0, column=4, padx=8, pady=8)

        # Insert button frame (hidden initially)
        self.insert_btn_frame = ctk.CTkFrame(self.left_container, fg_color="transparent")

        # --- Insert Button ---
        self.insert_btn = ctk.CTkButton(
            self.insert_btn_frame,
            text="Insert",
            width=150,
            fg_color="#2ecc71",
            hover_color="#27ae60",
            command=self.insert_prescriptions
        )
        self.insert_btn.grid(row=0, column=0, padx=2, pady=5)

        self.insert_btn_frame.pack_forget()  # hidden initially

        # Placeholder text when no rows
        self.placeholder_label = ctk.CTkLabel(self.left_container, text="NO data. Add Prescription Row.",
                                              font=ctk.CTkFont(size=16), text_color="#7f8c8d")
        self.placeholder_label.pack(pady=50)

    # -------------------
    # PRESCRIPTION METHODS
    # -------------------
    def add_row(self):
        if hasattr(self, "placeholder_label") and self.placeholder_label.winfo_exists():
            self.placeholder_label.destroy()

        self.insert_btn_frame.pack(after=None, anchor="w", padx=(202, 0), pady=(5, 10))

        row_frame = ctk.CTkFrame(self.left_container, fg_color="transparent")
        row_frame.pack(fill="x", pady=2)

        presc_entry = ctk.CTkEntry(row_frame, width=200, placeholder_text="Medication Name")
        presc_entry.grid(row=0, column=0, padx=2, pady=2)

        amount_entry = ctk.CTkEntry(row_frame, width=100, placeholder_text="Amount")
        amount_entry.grid(row=0, column=1, padx=2, pady=2)

        unit_options = ["Tablet", "Capsule", "ml", "Liter", "mg", "g"]
        unit_var = tk.StringVar(value=unit_options[0])
        unit_dropdown = ctk.CTkOptionMenu(row_frame, values=unit_options, variable=unit_var, width=90)
        unit_dropdown.grid(row=0, column=2, padx=2, pady=2)

        sig_options = ["Once a Day", "Two Times a Day", "Three Times A Day", "As Needed", "At Bed Time"]
        sig_var = tk.StringVar(value=sig_options[0])
        sig_dropdown = ctk.CTkOptionMenu(row_frame, values=sig_options, variable=sig_var, width=150)
        sig_dropdown.grid(row=0, column=3, padx=2, pady=2)

        remove_btn = ctk.CTkButton(row_frame, text="🗑️", width=30, fg_color="#c0392b", hover_color="#e74c3c",
                                   command=lambda rf=row_frame: self.remove_left_row(rf))
        remove_btn.grid(row=0, column=4, padx=2, pady=2)

        self.rows.append({
            "frame": row_frame,
            "prescription": presc_entry,
            "amount": amount_entry,
            "unit": unit_var,
            "sig": sig_var,
            "right_frame": None
        })

        self.insert_btn_frame.pack_forget()
        self.insert_btn_frame.pack(after=row_frame, anchor="w", padx=(202, 0), pady=(5, 10))

    def remove_left_row(self, row_frame):
        row_data = next((r for r in self.rows if r["frame"] == row_frame), None)
        if row_data:
            if row_data["right_frame"]:
                row_data["right_frame"].destroy()
            row_data["frame"].destroy()
            self.rows.remove(row_data)

        if len(self.rows) == 0:
            self.insert_btn_frame.pack_forget()
            self.right_button_frame.pack_forget()
            self.placeholder_label = ctk.CTkLabel(self.left_container, text="NO data. Add Prescription Row.",
                                                  font=ctk.CTkFont(size=16), text_color="#7f8c8d")
            self.placeholder_label.pack(pady=50)

    # -------------------
    # INSERT PRESCRIPTIONS
    # -------------------
    def insert_prescriptions(self):
        has_data = False
        for row in self.rows:
            presc = row["prescription"].get()
            amount = row["amount"].get()
            unit = row["unit"].get()
            sig = row["sig"].get()

            if not presc:
                continue
            has_data = True

            if row["right_frame"] is not None:
                right_frame = row["right_frame"]
                for w in right_frame.winfo_children():
                    w.destroy()
            else:
                right_frame = ctk.CTkFrame(self.right_rows_frame, fg_color="transparent")
                right_frame.pack(fill="x", expand=False, pady=2, padx=10)
                row["right_frame"] = right_frame

            right_frame.grid_columnconfigure(0, weight=0)
            right_frame.grid_columnconfigure(1, weight=0)
            right_frame.grid_columnconfigure(2, weight=0)
            right_frame.grid_columnconfigure(3, weight=0)

            ctk.CTkLabel(right_frame, text=presc, anchor="w", width=180)\
                .grid(row=0, column=0, sticky="w", padx=0, pady=4)
            ctk.CTkLabel(right_frame, text=amount, anchor="w", width=40)\
                .grid(row=0, column=1, sticky="w", padx=0, pady=4)
            ctk.CTkLabel(right_frame, text=unit, anchor="w", width=70)\
                .grid(row=0, column=2, sticky="w", padx=0, pady=4)
            ctk.CTkLabel(right_frame, text=sig, anchor="w", width=110)\
                .grid(row=0, column=3, sticky="w", padx=0, pady=4)

        # Show Paste button only if there is at least one prescription inserted
        if has_data:
            self.right_button_frame.pack(side="top", pady=10)
        else:
            self.right_button_frame.pack_forget()

        self.update_scroll_region()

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

    # -------------------
    # PASTE TO FORM
    # -------------------
    def paste_to_form(self):
        prescriptions = self.get_all_prescriptions()
        print("Pasting to form:", prescriptions)
        # Replace with actual form-pasting logic

    # -------------------
    # GET ALL PRESCRIPTIONS
    # -------------------
    def get_all_prescriptions(self):
        data = []
        for r in self.rows:
            presc = r["prescription"].get()
            amount = r["amount"].get()
            unit = r["unit"].get()
            sig = r["sig"].get()
            if presc:
                data.append((presc, amount, unit, sig))
        return data
