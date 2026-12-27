import customtkinter as ctk
from paths import resource_path, user_data_path
from datetime import datetime
from tkcalendar import DateEntry
from datetime import datetime
import tkinter as tk
from tkinter import messagebox
import json
import os
import re
import sys
import mysql.connector
from customtkinter import CTkImage
from PIL import Image
import calendar
from tkinter import messagebox

class FormsPage(ctk.CTkFrame):
    def __init__(self, parent, app=None, data_page=None, medicine_page=None):
        super().__init__(parent)
        self.data_page = data_page  
        self.medicine_page = medicine_page
        self.prescription_page = None
        self.app = app
        
        if self.data_page:
            self.data_page.refresh_table()
            
        if sys.stdout is not None:
            sys.stdout.reconfigure(encoding='utf-8')
            
        base_path = resource_path("psgc_data")

        with open(os.path.join(base_path, "provinces.json"), "r", encoding="utf-8") as f:
            provinces_data = json.load(f)

        with open(os.path.join(base_path, "municipalities.json"), "r", encoding="utf-8") as f:
            municipalities_data = json.load(f)

        with open(os.path.join(base_path, "barangays.json"), "r", encoding="utf-8") as f:
            barangays_data = json.load(f)

        # Province -> list of municipalities
        province_municipal_map = {}
        for m in municipalities_data:
            province_name = m["province"]
            province_municipal_map.setdefault(province_name, []).append(m["name"])

        # Municipality -> list of barangays
        municipal_barangay_map = {}
        for b in barangays_data:
            municipality_name = b["citymun"]
            municipal_barangay_map.setdefault(municipality_name, []).append(b["name"])

        # Combine: Province -> Municipality -> Barangays
        self.province_municipal_barangay = {}
        for prov, mun_list in province_municipal_map.items():
            self.province_municipal_barangay[prov] = {}
            for mun in mun_list:
                self.province_municipal_barangay[prov][mun] = municipal_barangay_map.get(mun, [])

        vcmd_letters = (self.register(self.letters_only), "%P")
        vcmd_middle = (self.register(self.middle_initial_only), "%P")
        vcmd_numbers = (self.register(self.numbers_only), "%P")
        vcmd_phone = (self.register(self.phone_number_only), "%P")
        vcmd_email = (self.register(self.email_valid), "%P")
        vcmd_weight = (self.register(self.weight_valid), "%P")  
        vcmd_height = (self.register(self.height_valid), "%P")
        
        # Global font sizes
        title_font = ctk.CTkFont(size=32, weight="bold")
        section_font = ctk.CTkFont(size=22, weight="bold")
        label_font = ctk.CTkFont(size=20)
        
        # Title
        title = ctk.CTkLabel(self, text=" Patient Registration", font=title_font)
        title.pack(pady=5)

        # Container for form fields
        form_frame = ctk.CTkFrame(self, fg_color="transparent")
        form_frame.pack(padx=20, pady=10, fill="both", expand=True)

        # Make grid columns expand
        for i in range(8):
            form_frame.grid_columnconfigure(i, weight=1)

        # ---- Personal Details ---- #
        ctk.CTkLabel(form_frame, text="Personal Details", font=section_font).grid( row=0, column=0, columnspan=6, sticky="w", pady=(0,20) )

        self.first_name = ctk.CTkEntry(form_frame, font=ctk.CTkFont(size=18), placeholder_text="Enter First Name", validate="key",validatecommand=vcmd_letters)
        self.last_name = ctk.CTkEntry(form_frame, font=label_font, validate="key",validatecommand=vcmd_letters)
        self.middle_initial = ctk.CTkEntry(form_frame, font=label_font, validate="key",validatecommand=vcmd_middle)
        self.age = ctk.CTkEntry(form_frame, font=label_font,validate="key", validatecommand=vcmd_numbers)
        self.status = ctk.CTkOptionMenu(form_frame, values=["Single", "Married", "Widowed", "Separated"], font=label_font)
    
         # Birthday as a calendar picker
        # self.birthday = DateEntry(form_frame, font=label_font, date_pattern='yyyy-mm-dd')
        
        # Row 1
        ctk.CTkLabel(form_frame, text="First Name:", font=label_font).grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.first_name.grid(row=1, column=1, sticky="ew", padx=5, pady=25)

        ctk.CTkLabel(form_frame, text="Last Name:", font=label_font).grid(row=1, column=2, sticky="w", padx=5, pady=5)
        self.last_name.grid(row=1, column=3, sticky="ew", padx=5, pady=5)

        ctk.CTkLabel(form_frame, text="Middle Initial:", font=label_font).grid(row=1, column=4, sticky="w", padx=5, pady=5)
        self.middle_initial.grid(row=1, column=5, sticky="ew", padx=5, pady=5)

        # Row 2
        ctk.CTkLabel(form_frame, text="Age:", font=label_font).grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.age.grid(row=2, column=1, sticky="ew", padx=5, pady=5)
        self.age.configure(state="disabled")

        ctk.CTkLabel(form_frame, text="Status:", font=label_font).grid(row=2, column=2, sticky="w", padx=7, pady=5)
        self.status.grid(row=2, column=3, sticky="ew", padx=5, pady=5)

        # Create a StringVar to store the selected sex
        self.sex_var = ctk.StringVar(value="Male")  # default value

        # Label
        ctk.CTkLabel(form_frame, text="Sex:", font=label_font)\
            .grid(row=2, column=4, sticky="ew", padx=(5, 2), pady=10)
        
        # Male radio button
        ctk.CTkRadioButton(form_frame, text="Male", variable=self.sex_var, value="Male", font=label_font)\
            .grid(row=2, column=5, sticky="w", padx=5, pady=5)

        # Female radio button
        ctk.CTkRadioButton(form_frame, text="Female", variable=self.sex_var, value="Female", font=label_font)\
            .grid(row=2, column=6, sticky="w", padx=5, pady=5)

        # Weight
        ctk.CTkLabel(form_frame, text="Weight (Kg):", font=label_font).grid(row=3, column=0, sticky="w", padx=5, pady=30)
        self.weight = ctk.CTkEntry(form_frame, font=label_font, validate="key", validatecommand=vcmd_weight)
        self.weight.grid(row=3, column=1, sticky="ew", padx=5, pady=10)

        # Height
        ctk.CTkLabel(form_frame, text="Height (ft):", font=label_font).grid(row=3, column=2, sticky="w", padx=5, pady=10)
        self.height = ctk.CTkEntry(form_frame, font=label_font, validate="key", validatecommand=vcmd_height)
        self.height.grid(row=3, column=3, sticky="ew", padx=5, pady=10)
        self.height.bind("<KeyRelease>", self.auto_add_ft)
                
        # Blood Pressure
        ctk.CTkLabel(form_frame, text="BP:", font=label_font)\
            .grid(row=3, column=4, sticky="ew", padx=(5, 2), pady=10)
        self.bp = ctk.CTkEntry(form_frame, font=label_font, placeholder_text="e.g. 120/80")
        self.bp.grid(row=3, column=5, sticky="w", padx=(2, 5), pady=10)

        # Temperature
        ctk.CTkLabel(form_frame, text="Temp (°C):", font=label_font)\
            .grid(row=3, column=6, sticky="w", padx=5, pady=10)

        self.temp = ctk.CTkEntry( form_frame, font=label_font, placeholder_text="36.5", width=80 )
        self.temp.grid(row=3, column=7, sticky="w", padx=5, pady=10)       
                
        self.province_var = ctk.StringVar()
        self.municipal_var = ctk.StringVar()
        self.barangay_var = ctk.StringVar()

        ctk.CTkLabel(form_frame, text="Province:", font=label_font).grid(row=4, column=0, sticky="w", padx=5, pady=5)
        self.province = ctk.CTkOptionMenu( form_frame, values=sorted(self.province_municipal_barangay.keys()), variable=self.province_var, font=label_font, command=self.update_municipalities )

        ctk.CTkLabel(form_frame, text="Municipal:", font=label_font).grid(row=4, column=2, sticky="w", padx=5, pady=20)
        self.municipal = ctk.CTkOptionMenu( form_frame, values=[], variable=self.municipal_var, font=label_font, command=self.update_barangays )
        
        ctk.CTkLabel(form_frame, text="Barangay:", font=label_font).grid(row=4, column=4, sticky="w", padx=5, pady=5)
        self.barangay = ctk.CTkOptionMenu( form_frame, values=[], variable=self.barangay_var, font=label_font )
        
        self.province.grid(row=4, column=1, sticky="ew", padx=5, pady=5)
        self.municipal.grid(row=4, column=3, sticky="ew", padx=5, pady=5)
        self.barangay.grid(row=4, column=5, sticky="ew", padx=5, pady=5)
        
        # ---- Additional Information ---- #
        ctk.CTkLabel(form_frame, text="Birthday:", font=label_font).grid(row=5, column=0, sticky="w", padx=5, pady=5)
        self.birthday_var = tk.StringVar()
        #self.birthday = ctk.CTkEntry( form_frame, font=label_font, placeholder_text="YYYY-MM-DD", textvariable=self.birthday_var, text_color=("black", "white") )
        self.birthday_btn = ctk.CTkButton( form_frame, text="Select Birthday", font=label_font, command=lambda: self.open_date_picker(self.birthday_var) )
        self.birthday_btn.grid(row=5, column=1, sticky="ew", padx=5, pady=5)
        

        ctk.CTkLabel(form_frame, text="Phone Number:", font=label_font).grid(row=5, column=2, sticky="w", padx=5, pady=5)
        self.phone = ctk.CTkEntry( form_frame, font=label_font, validate="key", validatecommand=vcmd_phone, placeholder_text="09XXXXXXXXX", text_color=("black", "white") )

        self.phone.grid(row=5, column=3, sticky="ew", padx=5, pady=5)

        ctk.CTkLabel(form_frame, text="Email:", font=label_font).grid(row=5, column=4, sticky="w", padx=5, pady=25)
        self.email = ctk.CTkEntry(form_frame, font=label_font, placeholder_text="example@email.com", validatecommand=vcmd_email )
        self.email.grid(row=5, column=5, sticky="ew", padx=5, pady=5)
        
        # ---- Medical Info ---- #
        ctk.CTkLabel(form_frame, text="Prescription:", font=label_font).grid(row=6, column=0, sticky="w", padx=5, pady=5)
        self.prescription = ctk.CTkTextbox(form_frame, height=120, width=500)
        # # self.prescription.configure(font=("Courier", 14))
        self.prescription.configure(font=("Consolas", 14))
        self.prescription.grid(row=6, column=1, columnspan=3, sticky="nsew", padx=5, pady=5)
        form_frame.grid_rowconfigure(6, weight=1)

        ctk.CTkLabel(form_frame, text="Date of Visit:", font=label_font).grid(row=6, column=4, sticky="w", padx=5, pady=5)
        # Automatically set to today, read-only
        self.date_of_visit_var = ctk.StringVar()
        self.date_of_visit = ctk.CTkEntry(form_frame, font=label_font, textvariable=self.date_of_visit_var, state="readonly")
        self.date_of_visit.grid(row=6, column=5, columnspan=3, sticky="ew", padx=5, pady=5)
        self._update_time_after_id = None
        self.update_time()

        # ---- Submit Button ---- #
        # ---- Buttons Frame ----
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=40)

        submit_btn = ctk.CTkButton(btn_frame,text="Submit", width=200,height=60, font=ctk.CTkFont(size=20, weight="bold"), command=self.submit_form)
        submit_btn.grid(row=0, column=0, padx=20)

        clear_btn = ctk.CTkButton(btn_frame, text="Clear", width=200, height=60, font=ctk.CTkFont(size=20, weight="bold"), fg_color="#8B0000", hover_color="#a30000", command=self.clear_form)
        clear_btn.grid(row=0, column=1, padx=20)
        
        camera_img = Image.open(resource_path("camera.png"))
        camera_icon = CTkImage(light_image=camera_img, dark_image=camera_img, size=(40, 40))
        picture_btn = ctk.CTkButton(btn_frame, image=camera_icon, text="", width=100, height=60, fg_color="#1cbc22", hover_color="#4cf151", command=self.open_camera)
        picture_btn.grid(row=0, column=2, padx=20)
        
        self.image_name_var = ctk.StringVar()  # store the image filename
        image_name_entry = ctk.CTkEntry(btn_frame, textvariable=self.image_name_var,placeholder_text="Enter image name",width=200,height=60,font=ctk.CTkFont(size=18))
        image_name_entry.grid(row=0, column=3, padx=10)
        
    def submit_form(self):
        prescription_text = self.prescription.get("1.0", "end").strip()

        print("Prescription:", prescription_text)
        
        required_fields = [
            (self.first_name, "First Name"),
            (self.last_name, "Last Name"),
            (self.middle_initial, "Middle Initial"),
            (self.age, "Age"),
            (self.status, "Status"),
            (self.sex_var, "Sex"),
            (self.weight, "Weight"),
            (self.height, "Height"),
            (self.bp, "Blood Pressure"),
            (self.temp, "Temperature"),
            (self.province_var, "Province"),
            (self.municipal_var, "Municipal"),
            (self.barangay_var, "Barangay"),
            (self.phone, "Phone Number"),
            (self.email, "Email"),
            (prescription_text, "Prescription"),  
            (self.image_name_var, "profile_image")
        ]

        empty_fields = []
        for field, name in required_fields:
            if isinstance(field, ctk.StringVar):
                if not field.get().strip():
                    empty_fields.append(name)
            elif isinstance(field, str):
                if not field.strip():
                    empty_fields.append(name)
            elif hasattr(field, "get"):  # For other entries
                if not field.get().strip():
                    empty_fields.append(name)

        if empty_fields:
            self.show_modal("The following fields are empty:\n" + ", ".join(empty_fields))
            return

        # Validate phone number and email format
        if self.phone.get() and not self.phone_number_only(self.phone.get()):
            self.show_modal("Phone Number is invalid! Must start with 09 and 11 digits.")
            return

        if self.email.get() and not re.match(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$", self.email.get()):
            self.show_modal("Email is invalid! Must be a valid email address.")
            return

        if empty_fields:
            # Build message with all empty fields
            msg = "The following fields are empty:\n" + ", ".join(empty_fields)
            self.show_modal(msg)
            return

        email = self.email.get().strip()
        pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"

        if not re.match(pattern, email):
            self.show_error_modal("Invalid email address! Please enter a valid email.")
            return
        

        errors = []

        if not self.first_name.get().strip():
            errors.append("First Name is required")
        if not self.last_name.get().strip():
            errors.append("Last Name is required")
        if len(self.phone.get()) != 11:
            errors.append("Phone number must be 11 digits")
        if not self.email_valid(self.email.get()):
            errors.append("Invalid email address")

        if errors:
            self.show_modal("\n".join(errors))
            return
        if self.prescription_page is not None:
            prescriptions = self.prescription_page.get_all_prescriptions()
            self.deduct_medicine_stock(prescriptions)
            
        self.save_to_database()
        self.save_to_sold_table()
        messagebox.showinfo("Success", "Patient record saved successfully")
        
        def refresh_medicine():
            self.medicine_page.current_page = 1   
            self.medicine_page.search_var.set("") 
            self.medicine_page.load_table_data()
            
        if self.medicine_page:
            self.medicine_page.after(0, self.medicine_page.load_table_data)
            self.medicine_page.after(0, lambda: self.medicine_page.show_status("Stock Updated", "#f1c40f"))
            if hasattr(self, "medicine_page"):
                self.medicine_page.refresh_table()
                
        if self.medicine_page:
            self.medicine_page.load_table_data()
        
        if self.app and hasattr(self.app, "refresh_patient_list"):
            self.app.refresh_patient_list()
        
        if self.app:
             self.app.notify_refresh()
             
    def clear_form(self):

        self.first_name.delete(0, "end")
        self.last_name.delete(0, "end")
        self.middle_initial.delete(0, "end")
        self.age.delete(0, "end")

        self.weight.delete(0, "end")
        self.height.delete(0, "end")

        self.phone.delete(0, "end")
        self.email.delete(0, "end")

        self.prescription.delete("1.0", "end")

        self.birthday_var.set("")

        self.province_var.set("")
        self.municipal_var.set("")
        self.barangay_var.set("")

        self.sex_var.set("Male")
        self.status.set("Single")

    def show_modal(self, message):
        messagebox.showerror("Error", message)

    def show_error_modal(self, message):
        messagebox.showerror("Error", message)

    def format_birthday_smooth(self, event, entry, age_entry):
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
                if year != "" and int(year) % 4 == 0 and (int(year) % 100 != 0 or int(year) % 400 == 0):
                    max_day = 29
                else:
                    max_day = 28
            day_int = max(1, min(int(day), max_day))
            day = f"{day_int:02d}"

        # Combine formatted date
        new_text = year
        if month:
            new_text += "-" + month
        if day:
            new_text += "-" + day

        # Keep cursor smooth
        cursor_pos = entry.index(tk.INSERT)
        entry.delete(0, "end")
        entry.insert(0, new_text)
        entry.icursor(min(cursor_pos, len(new_text)))

        # Update age automatically
        age_entry.configure(state="normal")
        age_entry.delete(0, "end")
        if len(new_text) == 10:
            age_entry.insert(0, self.calculate_age_from_text(new_text))
        age_entry.configure(state="disabled")


    def calculate_age_from_text(self, birth_text):
        try:
            birth = datetime.strptime(birth_text, "%Y-%m-%d")
            today = datetime.today()
            age = today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))
            return str(age)
        except:
            return ""


    def calculate_age_smooth(self):
        age = self.calculate_age_from_text(self.birthday_var.get())
        self.age.configure(state="normal")
        self.age.delete(0, "end")
        if age:
            self.age.insert(0, age)
        self.age.configure(state="disabled")
        
    def clear_placeholder(self, event):
        if self.birthday_var.get() == self.birthday_placeholder:
            self.birthday_var.set("")
            self.birthday.configure(text_color=("black","white"))  # normal text color

    def add_placeholder(self, event):
        if not self.birthday_var.get():
            self.birthday_var.set(self.birthday_placeholder)
            self.birthday.configure(text_color=("black","white"))  # gray text


    def letters_only(self, new_value):
        return new_value.replace(" ", "").isalpha() or new_value == ""

    def middle_initial_only(self, new_value):
        if new_value == "":
            return True
        return new_value.isalpha() and len(new_value) <= 2
    
    def numbers_only(self, new_value):
        if new_value == "":
            return True
        if not new_value.isdigit() or len(new_value) > 2:
            return False
        return int(new_value) > 0

    
    def update_municipalities(self, selected_province):
        municipalities = list(self.province_municipal_barangay.get(selected_province, {}).keys())
        self.municipal.configure(values=municipalities)
        if municipalities:
            self.municipal_var.set(municipalities[0])
            self.update_barangays(municipalities[0])
        else:
            self.municipal_var.set("")
            self.barangay_var.set("")
            self.barangay.configure(values=[])

    def update_barangays(self, selected_municipal):
        prov = self.province_var.get()
        barangays = self.province_municipal_barangay.get(prov, {}).get(selected_municipal, [])
        self.barangay.configure(values=barangays)
        if barangays:
            self.barangay_var.set(barangays[0])
        else:
            self.barangay_var.set("")

    def phone_number_only(self, new_value):
        if new_value == "":
            return True

        # digits only
        if not new_value.isdigit():
            return False

        # max 11 digits
        if len(new_value) > 11:
            return False

        # enforce starting with 09
        if len(new_value) >= 1 and new_value[0] != "0":
            return False
        if len(new_value) >= 2 and not new_value.startswith("09"):
            return False

        return True
    
    def email_valid(self, new_value):
        if new_value == "":
            return True

        pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
        return re.match(pattern, new_value) is not None
    def weight_valid(self, new_value):
        if new_value == "":
            return True
        if not new_value.isdigit():
            return False
        if 1 <= int(new_value) <= 999:
            return True
        return False
    
    def height_valid(self, new_value):
        if new_value == "":
            return True

        # Allow only digits, comma, and "ft"
        if not re.match(r"^[0-9, ft]*$", new_value):
            return False

        # If the user is typing "ft" at the end
        if new_value.endswith("ft"):
            base_value = new_value[:-2]
            if base_value == "":
                return False
            # Validate the part before "ft" using the same logic as below
            return self.validate_height_format(base_value)

        return self.validate_height_format(new_value)

    def validate_height_format(self, value):
        # Format: "X,Y" where X and Y are 1-9
        if len(value) == 1:
            return value in "123456789"
        
        if len(value) == 2 and value[1] == ",":
            return value[0] in "123456789"
        
        if len(value) == 3 and value[1] == ",":
            return value[0] in "123456789" and value[2] in "123456789"
        
        return False

    def auto_add_ft(self, event):
        text = self.height.get()
        # Only add "ft" if the format is exactly X,Y (3 characters)
        if len(text) == 3 and text[1] == "," and text[0] in "123456789" and text[2] in "123456789":
            self.height.insert("end", " ft")
            # Move cursor to the end or keep it before " ft"
            # Since we want it to be a label, we just append it.
            # Note: This will make the field length 6. 
            # We need to update height_valid to allow this.

    def height_valid(self, new_value):
        if new_value == "":
            return True

        # Allow digits, comma, and " ft"
        if not re.match(r"^[0-9, ft]*$", new_value):
            return False

        # If it contains " ft", validate the part before it
        if " ft" in new_value:
            base_value = new_value.replace(" ft", "")
            return self.validate_height_format(base_value)

        # If the user is typing and hasn't reached " ft" yet, 
        # we allow up to 3 characters (X,Y)
        if len(new_value) <= 3:
            return self.validate_height_format(new_value)
        
        return False

    def save_to_database(self):
        
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="root123",
            database="clinic_db"
        )

        cursor = conn.cursor()

        sql = """ INSERT INTO patients ( first_name, last_name, middle_initial, age, sex, status, weight, height, bp, temp, birthday, phone, email, province, municipal, barangay, prescription, date_of_visit, profile_image ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """

        values = (
            self.first_name.get(),
            self.last_name.get(),
            self.middle_initial.get(),
            self.age.get(),
            self.sex_var.get(),
            self.status.get(),
            self.weight.get(),
            self.height.get(),
            self.bp.get(),
            self.temp.get(),
            self.birthday_var.get(),
            self.phone.get(),
            self.email.get(),
            self.province.get(),
            self.municipal.get(),
            self.barangay.get(),
            self.prescription.get("1.0", "end-1c"),
            datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            self.image_name_var.get().strip() 
        )
        prescription_text = self.prescription.get("1.0", "end-1c")
        cursor.execute(sql, values)
        conn.commit()
        cursor.close()
        conn.close()
        
    def save_to_sold_table(self):
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="root123",
            database="clinic_db"
        )
        cursor = conn.cursor()
        
        prescriptions = self.prescription.get("1.0", "end-1c").strip().split("\n")
        for line in prescriptions:
            if not line.strip():
                continue
            parts = re.split(r"\s{2,}", line.strip())
            if len(parts) < 6:
                print("Skipping invalid line:", line)
                continue
            try:
                medicine = parts[0]
                dosage = parts[1]
                unit = parts[2]
                sig = parts[3]
                quantity = int(parts[4])
                price = float(parts[5])

                cursor.execute(""" INSERT INTO sold (medicine, dosage, unit, sig, quantity, price) VALUES (%s, %s, %s, %s, %s, %s) """, (medicine, dosage, unit, sig, quantity, price))

            except Exception as e:
                print("Error inserting sold:", e)

        conn.commit()
        cursor.close()
        conn.close()
    
    def update_forms_prescription(self):
        self.prescription.delete("1.0", "end")

        for med in self.medicine_page.medicine_list:
            line = f"{med['name']}|{med['dosage']}|{med['unit']}|{med['sig']}|{med['qty']}|{med['price']}"
            self.prescription.insert("end", line + "\n")

    def update_time(self):
            # Guard: stop scheduling if widget is gone
            if not self.winfo_exists():
                return

            now = datetime.now()
            current_time_str = now.strftime('%Y-%m-%d | %A | %I:%M:%S %p')  # include seconds
            self.date_of_visit_var.set(current_time_str)

            # Cancel any previous scheduled callback (safety)
            if self._update_time_after_id is not None:
                try:
                    self.after_cancel(self._update_time_after_id)
                except Exception:
                    pass
                self._update_time_after_id = None

            self._update_time_after_id = self.after(1000, self.update_time)

    def destroy(self):
        # Cancel repeating after() callbacks to prevent "invalid command name" after destroy
        if getattr(self, "_update_time_after_id", None) is not None:
            try:
                self.after_cancel(self._update_time_after_id)
            except Exception:
                pass
            self._update_time_after_id = None
        super().destroy()

    def open_camera(self):
        self.cap_running = True
        import cv2
        from PIL import Image, ImageTk
        import customtkinter as ctk

        self.camera_window = ctk.CTkToplevel(self)
        self.camera_window.geometry("700x450")
        self.camera_window.title("Camera")
        self.camera_window.grab_set()

        self.cap = cv2.VideoCapture(0)

        self.camera_label = ctk.CTkLabel(self.camera_window, text="")
        self.camera_label.pack(pady=(10,5))

        capture_btn = ctk.CTkButton( self.camera_window, text="Capture", command=self.capture_image )
        capture_btn.pack(pady=(5,10))

        self.show_camera()
        
    def show_camera(self):
        import cv2
        if hasattr(self, "cap_running") and not self.cap_running:
            return  # stop the loop

        if self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(frame)
                self.current_frame = img

                from customtkinter import CTkImage
                imgtk = CTkImage(light_image=img, dark_image=img, size=(500, 350))
                self.camera_label.configure(image=imgtk)
                self.camera_label.image = imgtk

        self.camera_label.after(10, self.show_camera)
            
    def capture_image(self):
        # Stop the camera loop
        self.cap_running = False  

        # Release camera
        self.cap.release()
        self.camera_window.destroy()

        # Save image file to the permanent patient images folder
        import os

        folder = user_data_path("PatientImages")

        filename = f"patient_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        filepath = os.path.join(folder, filename)

        self.current_frame.save(filepath, format="PNG")

        # Automatically set the image filename for database storage
        self.image_name_var.set(filename)


        # Show confirm popup
        self.show_confirm_popup(self.current_frame)

    def show_confirm_popup(self, image):
        import customtkinter as ctk

        popup = ctk.CTkToplevel(self)
        popup.geometry("650x450")
        popup.title("Patient Profile")
        popup.grab_set()

        # Resize the image first
        img = image.resize((400, 300))

        # Wrap the resized image in CTkImage
        imgtk = CTkImage(light_image=img, dark_image=img, size=(400, 300))

        # Display the image
        label = ctk.CTkLabel(popup, image=imgtk, text="")
        label.image = imgtk
        label.pack(pady=20)

        def confirm():
            self.captured_image = img
            if not self.image_name_var.get().strip():
                self.image_name_var.set(f"patient_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
            popup.destroy()

        def repeat():
            popup.destroy()
            self.open_camera()

        btn_frame = ctk.CTkFrame(popup, fg_color="transparent")
        btn_frame.pack(pady=10)

        confirm_btn = ctk.CTkButton(btn_frame, text="Confirm", command=confirm)
        confirm_btn.grid(row=0, column=0, padx=10)

        repeat_btn = ctk.CTkButton(btn_frame, text="Repeat", command=repeat)
        repeat_btn.grid(row=0, column=1, padx=10)   
    
    def deduct_medicine_stock(self, prescriptions):
        total_deducted = 0
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="root123",
            database="clinic_db"
        )
        cursor = conn.cursor()

        for presc, amount, unit, sig, qty, price in prescriptions:
            try:
                qty = int(qty)
                
                cursor.execute(""" SELECT id, stock FROM medicines WHERE name=%s AND unit=%s """, (presc, unit))

                row = cursor.fetchone()
                print("BEFORE:", row)

                if not row:
                    continue

                med_id, current_stock = row

                cursor.execute(""" UPDATE medicines SET stock = GREATEST(stock - %s, 0) WHERE id = %s """, (qty, med_id))

                print("UPDATED ROWS:", cursor.rowcount)
                cursor.execute("SELECT stock FROM medicines WHERE id=%s", (med_id,))
                print("NEW STOCK:", cursor.fetchone())
                cursor.fetchall()
            except Exception as e:
                print("Deduction error:", e)
        
        conn.commit()
        self.medicine_page.load_table_data()
                    
        cursor.close()
        conn.close()
        
    def open_date_picker(self, target_var):

        modal = ctk.CTkToplevel(self)
        modal.title("Select Date")

        width, height = 380, 350
        modal.update_idletasks()

        x = (modal.winfo_screenwidth() // 2) - (width // 2)
        y = (modal.winfo_screenheight() // 2) - (height // 2)

        modal.geometry(f"{width}x{height}+{x}+{y}")
        modal.grab_set()
        modal.focus()

        import calendar
        from datetime import datetime

        today = datetime.today()

        self.cal_year = today.year
        self.cal_month = today.month

        frame = ctk.CTkFrame(modal)
        frame.pack(expand=True, fill="both", padx=10, pady=10)

        # HEADER (premium controls)
        header = ctk.CTkFrame(frame, fg_color="transparent")
        header.pack(pady=5)

        months = list(calendar.month_name)[1:]
        years = [str(y) for y in range(1950, 2101)]

        month_var = tk.StringVar(value=months[self.cal_month - 1])
        year_var = tk.StringVar(value=str(self.cal_year))

        def render_calendar():
            for w in cal_frame.winfo_children():
                w.destroy()

            days = ["Mo","Tu","We","Th","Fr","Sa","Su"]
            for i, d in enumerate(days):
                ctk.CTkLabel(cal_frame, text=d).grid(row=0, column=i)

            cal = calendar.monthcalendar(self.cal_year, self.cal_month)

            for r, week in enumerate(cal, 1):
                for c, day in enumerate(week):
                    if day == 0:
                        continue

                    btn = ctk.CTkButton( cal_frame, text=str(day), width=32, command=lambda d=day: select_date(d) )
                    btn.grid(row=r, column=c, padx=2, pady=2)

        def on_month_change(choice):
            self.cal_month = months.index(choice) + 1
            render_calendar()

        def on_year_change(choice):
            self.cal_year = int(choice)
            render_calendar()

        ctk.CTkOptionMenu(header, values=months, variable=month_var, command=on_month_change).pack(side="left", padx=5)
        year_container = ctk.CTkFrame(header)
        year_container.pack(side="left", padx=5)

        year_btn = ctk.CTkButton( year_container, text=str(self.cal_year), width=80 )
        year_btn.pack()

        # IMPORTANT: keep it hidden first
        year_frame = ctk.CTkScrollableFrame( year_container, width=100, height=150 )

        year_frame_visible = False


        def select_year(y):
            nonlocal year_frame_visible
            self.cal_year = int(y)
            year_btn.configure(text=str(y))
            render_calendar()

            year_frame.pack_forget()
            year_frame_visible = False


        def toggle_year_list():
            nonlocal year_frame_visible

            if year_frame_visible:
                year_frame.pack_forget()
                year_frame_visible = False
            else:
                year_frame.pack(pady=5)
                year_frame_visible = True


        year_btn.configure(command=toggle_year_list)

        # fill years
        for y in range(1950, 2101):
            btn = ctk.CTkButton( year_frame, text=str(y), width=80, height=25, command=lambda yy=y: select_year(yy) )
            btn.pack(pady=2)

        def toggle_year_list():
            if year_frame.winfo_ismapped():
                year_frame.pack_forget()
            else:
                year_frame.pack(pady=5)

        cal_frame = ctk.CTkFrame(frame, fg_color="transparent")
        cal_frame.pack(expand=True)

        def select_date(day):
            date_str = f"{self.cal_year}-{self.cal_month:02d}-{day:02d}"

            # convert to datetime for validation
            selected_date = datetime.strptime(date_str, "%Y-%m-%d")
            today = datetime.today()

            # ❌ BLOCK FUTURE DATE
            if selected_date > today:
                self.show_modal("Invalid birthdate! Future dates are not allowed.")
                return

            # set birthday
            target_var.set(date_str)
            self.birthday_btn.configure(text=date_str)

            # auto age
            age = self.calculate_age_from_text(date_str)

            self.age.configure(state="normal")
            self.age.delete(0, "end")
            self.age.insert(0, age)
            self.age.configure(state="disabled")

            modal.destroy()

        render_calendar()
