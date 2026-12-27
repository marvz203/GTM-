import customtkinter as ctk
from tkcalendar import DateEntry
import tkinter as tk
import os, sys, tempfile, platform, calendar, re
import mysql.connector
from customtkinter import CTkImage
from PIL import Image
from datetime import timedelta, datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from docx import Document
from docx.shared import Inches, Pt
from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from reportlab.pdfgen import canvas
from tkinter import messagebox
import uuid 
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT
from reportlab.lib.pagesizes import landscape, A4
from paths import resource_path
import io
from reportlab.lib.utils import ImageReader

class ReportPage(ctk.CTkFrame):
    def __init__(self, parent, cursor, conn):
        super().__init__(parent)
        # self.after(1000, self.force_refresh)
        
        if sys.stdout is not None:
                    sys.stdout.reconfigure(encoding='utf-8')
                    
        self.cursor = cursor
        self.conn = conn
        self.current_medicine_context = None
        self.last_medicine_snapshot = None
        
        self.report_context = { "mode": "", "start": None, "end": None, "dates": [], "counts": [], "total": 0 }
        self.medicine_context = { "labels": [], "values": [], "total": 0, "out": 0, "low": 0, "in_stock": 0, "expiry": 0, "chart_path": None }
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
        # ================= TABS ================= #
        self.tabview = ctk.CTkTabview(self)
        self.tabview.pack(fill="both", expand=True, padx=20, pady=20)

        self.tabview.add("Patients Reports")
        self.tabview.add("Medicine Reports")
        self.tabview.add("Revenue Reports")

        self.patients_tab = self.tabview.tab("Patients Reports")
        self.medicine_tab = self.tabview.tab("Medicine Reports")
        self.revenue_tab = self.tabview.tab("Revenue Reports")

        # Build UI
        self.build_patients_tab()
        self.build_medicine_tab()
        self.build_revenue_tab()
    
    def force_refresh(self):
        try:
            self.load_medicine_data(datetime.now().date())
        except Exception as e:
            print("Auto refresh error:", e)

    def reset_report_ui(self):
        # destroy all widgets inside each tab
        for widget in self.patients_tab.winfo_children():
            widget.destroy()

        for widget in self.medicine_tab.winfo_children():
            widget.destroy()

        for widget in self.revenue_tab.winfo_children():
            widget.destroy()

        # rebuild UI again
        self.build_patients_tab()
        self.build_medicine_tab()
        self.build_revenue_tab()
        
        self.chart_canvas = None
        
    # ================= PATIENTS ================= #
    def build_patients_tab(self):
        # Row 1: Buttons
        btn_frame = ctk.CTkFrame(self.patients_tab, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(5, 5))

        # Centering trick
        btn_frame.grid_columnconfigure(0, weight=1)  # left spacer
        btn_frame.grid_columnconfigure(6, weight=1)  # right spacer

        buttons = [ ("Today","today"), ("This Week","week"), ("This Month","month"), ("This Year","year") ]

        for i, (text, mode) in enumerate(buttons, start=1):
            ctk.CTkButton( btn_frame, text=text, command=lambda m=mode: self.load_patient_data(m) ).grid(row=0, column=i, padx=5)
        # Row 2: Calendar + Total
        self.patient_date_btn = ctk.CTkButton( btn_frame, text="Select Date Range", command=self.open_date_picker )
        self.patient_date_btn.grid(row=0, column=5, padx=5)
        # Row 3: Analytics
        self.analytics_frame = ctk.CTkFrame(self.patients_tab)
        self.analytics_frame.pack(fill="both", expand=True, pady=(5, 5))

        self.analytics_title = ctk.CTkLabel( self.analytics_frame, text="Analytics Overview", font=ctk.CTkFont(size=18, weight="bold") )
        self.analytics_title.pack(pady=(5, 5))
        # Add total label before the chart.
        self.total_label = ctk.CTkLabel( self.analytics_frame, text="Total Patients: 0", font=ctk.CTkFont(size=16) )
        self.total_label.pack(pady=5)
        # Chart card AFTER
        self.chart_card = ctk.CTkFrame(self.analytics_frame, corner_radius=20, fg_color=("white", "#1e1e1e"))
        self.chart_card.pack(fill="both", expand=False, padx=20, pady=10)
        self.chart_inner = ctk.CTkFrame(self.chart_card, fg_color="transparent")
        self.chart_inner.pack(fill="both", expand=True, padx=10, pady=10)

        self.chart_card.configure(height=350)
        self.chart_card.pack_propagate(False)
        self.chart_canvas = None
        
        export_frame = ctk.CTkFrame(self.analytics_frame, fg_color="transparent")
        export_frame.pack(pady=10)
        word_icon = ctk.CTkImage(Image.open(resource_path("Image", "word.png")), size=(40, 40))
        excel_icon = ctk.CTkImage(Image.open(resource_path("Image", "excel.png")), size=(40, 40))
        pdf_icon = ctk.CTkImage(Image.open(resource_path("Image", "pdf.png")), size=(40, 40))
        
        word_btn = ctk.CTkButton( export_frame, text="", image=word_icon, width=40 )
        word_btn.grid(row=0, column=0, padx=10)

        excel_btn = ctk.CTkButton( export_frame, text="", image=excel_icon, width=40 )
        excel_btn.grid(row=0, column=1, padx=10)

        pdf_btn = ctk.CTkButton( export_frame, text="", image=pdf_icon, width=40 )
        pdf_btn.grid(row=0, column=2, padx=10)
        
        word_btn.configure(command=self.export_word)
        excel_btn.configure(command=self.export_excel)
        pdf_btn.configure(command=self.export_pdf)

    # ================= MEDICINE ================= #
    def build_medicine_tab(self):
        # Row 1: Title + Calendar
        top = ctk.CTkFrame(self.medicine_tab, fg_color="transparent")
        top.pack(fill="x", pady=10)

        top.grid_columnconfigure(0, weight=1)
        top.grid_columnconfigure(1, weight=1)
        top.grid_columnconfigure(2, weight=1)
        
        ctk.CTkLabel(top, text="Medicine Reports", font=ctk.CTkFont(size=18, weight="bold") ).grid(row=0, column=1)
        save_icon = ctk.CTkImage(Image.open(resource_path("Image", "save.png")), size=(40, 40))
        save_btn = ctk.CTkButton( top, text="", image=save_icon, width=40, fg_color="transparent", hover_color="#2a2a2a",command=self.save_medicine_report )
        save_btn.grid(row=0, column=2, sticky="e", padx=10)

        history_icon = ctk.CTkImage(Image.open(resource_path("Image", "history.png")), size=(40, 40))
        history_btn = ctk.CTkButton( top, text="", image=history_icon, width=40, fg_color="transparent", hover_color="#2a2a2a", command=self.open_history_modal )
        history_btn.grid(row=0, column=3, sticky="e", padx=5)

        # self.med_date_btn = ctk.CTkButton(top, text="Select Date")
        # self.med_date_btn.grid(row=0, column=1, padx=10)

        def box(parent, title, color):
            frame = ctk.CTkFrame( parent, height=160, corner_radius=20, fg_color=color )

            frame.grid_propagate(False)
            frame.pack_propagate(False)
            frame.grid_columnconfigure(0, weight=1)
            inner = ctk.CTkFrame(frame, fg_color="transparent")
            inner.place(relx=0.5, rely=0.5, anchor="center") 

            title_lbl = ctk.CTkLabel( inner, text=title, font=ctk.CTkFont(size=16, weight="bold"), text_color="white" )
            title_lbl.pack()

            value_lbl = ctk.CTkLabel( inner, text="0", font=ctk.CTkFont(size=30, weight="bold"), text_color="white" )
            value_lbl.pack()

            return frame, value_lbl
        
        center_wrapper = ctk.CTkFrame(self.medicine_tab, fg_color="transparent")
        center_wrapper.pack(fill="both", expand=True)

        center_wrapper.grid_columnconfigure(0, weight=1)
        center_wrapper.grid_columnconfigure(1, weight=1)
        center_wrapper.grid_columnconfigure(2, weight=1)
        center_wrapper.grid_columnconfigure(3, weight=1)
        center_wrapper.grid_columnconfigure(4, weight=1)

        cards_frame = ctk.CTkFrame(center_wrapper, fg_color="transparent")
        cards_frame.grid(row=0, column=0, sticky="nsew", padx=20)
        
        for i in range(5):
            cards_frame.grid_columnconfigure(i, weight=1)

        self.total_box, self.total_value = box(cards_frame, "Total Medicine Sold", "#2a9d8f")
        self.total_box.grid(row=0, column=1, padx=25)
        
        self.out_box, self.out_value = box(cards_frame, "Out of Stock Medicine", "#e63946")
        self.out_box.grid(row=0, column=2, padx=25)

        self.low_box, self.low_value = box(cards_frame, "Low Stock Medicine", "#00BEEE")
        self.low_box.grid(row=0, column=3, padx=25)
        
        self.in_box, self.in_value = box(cards_frame, "In Stock of Medicine", "#39e639")
        self.in_box.grid(row=0, column=4, padx=25)

        self.expiry_box, self.expiry_value = box(cards_frame, "Near Expiry Medicine", "#f4a261")
        self.expiry_box.grid(row=0, column=5, padx=25)

        # ================= ANALYTICS =================
        self.medicine_analytics_frame = ctk.CTkFrame(self.medicine_tab)
        self.medicine_analytics_frame.pack(fill="both", expand=True, pady=10)

        self.medicine_analytics_title = ctk.CTkLabel( self.medicine_analytics_frame, text="Analytics Overview", font=ctk.CTkFont(size=18, weight="bold") )
        self.medicine_analytics_title.pack(pady=(5, 2))

        self.medicine_chart_frame = ctk.CTkFrame(self.medicine_analytics_frame)
        self.medicine_chart_frame.pack(fill="both", expand=True, pady=(0, 10))
        
        medicine_export_frame = ctk.CTkFrame(self.medicine_analytics_frame, fg_color="transparent")
        medicine_export_frame.pack(pady=(5, 10))
        self.medicine_chart_canvas = None
        
        word_icon = ctk.CTkImage(Image.open(resource_path("Image", "word.png")), size=(40, 40))
        excel_icon = ctk.CTkImage(Image.open(resource_path("Image", "excel.png")), size=(40, 40))
        pdf_icon = ctk.CTkImage(Image.open(resource_path("Image", "pdf.png")), size=(40, 40))
        
        word_btn = ctk.CTkButton( medicine_export_frame, text="", image=word_icon, width=40 )
        word_btn.grid(row=0, column=0, padx=10)

        excel_btn = ctk.CTkButton( medicine_export_frame, text="", image=excel_icon, width=40 )
        excel_btn.grid(row=0, column=1, padx=10)

        pdf_btn = ctk.CTkButton( medicine_export_frame, text="", image=pdf_icon, width=40 )
        pdf_btn.grid(row=0, column=2, padx=10)
        
        word_btn.configure(command=self.export_medicine_word)
        excel_btn.configure(command=self.export_medicine_excel)
        pdf_btn.configure(command=self.export_medicine_pdf)
        self.back_btn = ctk.CTkButton( self.medicine_analytics_frame, text="Back to Current Data", fg_color="#3a89ce", hover_color="#5a6268", command=self.back_to_current )
        self.back_btn.pack(pady=(2, 5))
        self.back_btn.pack_forget()
        # self.load_medicine_data(datetime.now().date())
        
    def build_revenue_tab(self):
        # Row 1: Title
        ctk.CTkLabel(self.revenue_tab, text="Revenue Reports", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=10)

        # Row 2: Buttons + Calendar
        filter_frame = ctk.CTkFrame(self.revenue_tab, fg_color="transparent")
        filter_frame.pack(fill="x", pady=10)

        filter_frame.grid_columnconfigure(0, weight=1)
        filter_frame.grid_columnconfigure(6, weight=1)

        buttons = [ ("Today", "today"), ("This Week", "week"), ("This Month", "month"), ("This Year", "year") ]

        for i, (text, mode) in enumerate(buttons, start=1): ctk.CTkButton( filter_frame, text=text, width=120, command=lambda m=mode: self.load_revenue_data(m) ).grid(row=0, column=i, padx=5)

        self.rev_date_btn = ctk.CTkButton(filter_frame, text="Select Date", command=self.open_revenue_date_picker)
        self.rev_date_btn.grid(row=0, column=5, padx=10)

        # Row 3: 2 Boxes
        container = ctk.CTkFrame(self.revenue_tab, fg_color="transparent")
        container.pack(fill="both", expand=True, pady=10)

        container.grid_columnconfigure(0, weight=1, uniform="a")
        container.grid_columnconfigure(1, weight=1, uniform="a")    
        # Para sa left
        left = ctk.CTkFrame(container, corner_radius=15)
        left.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")

        self.revenue_title = ctk.CTkLabel( left, text="Revenue Summary (Today)", font=ctk.CTkFont(size=16, weight="bold") )
        self.revenue_title.pack(pady=10)

        # VALUE
        self.revenue_value = ctk.CTkLabel( left, text="₱0.00", font=ctk.CTkFont(size=35, weight="bold"), text_color="#2a9d8f" )
        self.revenue_value.pack(pady=10)
        info_frame = ctk.CTkFrame(left, fg_color="transparent")
        info_frame.pack(pady=10)

        info_frame.grid_columnconfigure(0, weight=0)
        info_frame.grid_columnconfigure(1, weight=0)
        ctk.CTkLabel( info_frame, text="Number of Medicine Sold:" ).grid(row=0, column=0, sticky="w", pady=3, padx=(0, 10))
        self.revenue_sold_value = ctk.CTkLabel( info_frame, text="0", font=ctk.CTkFont(weight="bold") )
        self.revenue_sold_value.grid(row=0, column=1, sticky="w", pady=3)
        # Row 1
        ctk.CTkLabel( info_frame, text="Top Medicine Sold:" ).grid(row=1, column=0, sticky="w", pady=3, padx=(0, 10))
        self.top_medicine_label = ctk.CTkLabel( info_frame, text="-", font=ctk.CTkFont(weight="bold") )
        self.top_medicine_label.grid(row=1, column=1, sticky="w", pady=3)
    
        #Para sa Right
        right = ctk.CTkFrame(container, corner_radius=15)
        right.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")

        ctk.CTkLabel( right, text="Analytics Overview", font=ctk.CTkFont(size=16, weight="bold") ).pack(pady=10)
        self.revenue_chart_frame = ctk.CTkFrame(right)
        self.revenue_chart_frame.pack(fill="both", expand=True, padx=10, pady=10)
    
        self.after(500, lambda: self.load_revenue_data("today"))
        
        revenue_export_frame = ctk.CTkFrame(self.revenue_tab, fg_color="transparent")
        revenue_export_frame.pack(pady=10)

        word_icon = ctk.CTkImage(Image.open(resource_path("Image", "word.png")), size=(40, 40))
        excel_icon = ctk.CTkImage(Image.open(resource_path("Image", "excel.png")), size=(40, 40))
        pdf_icon = ctk.CTkImage(Image.open(resource_path("Image", "pdf.png")), size=(40, 40))

        word_btn = ctk.CTkButton(revenue_export_frame, text="", image=word_icon, width=40)
        word_btn.grid(row=0, column=0, padx=10)

        excel_btn = ctk.CTkButton(revenue_export_frame, text="", image=excel_icon, width=40)
        excel_btn.grid(row=0, column=1, padx=10)

        pdf_btn = ctk.CTkButton(revenue_export_frame, text="", image=pdf_icon, width=40)
        pdf_btn.grid(row=0, column=2, padx=10)

        # CONNECT FUNCTIONS
        word_btn.configure(command=self.export_revenue_word)
        excel_btn.configure(command=self.export_revenue_excel)
        pdf_btn.configure(command=self.export_revenue_pdf)
        
    def load_revenue_by_date(self, selected_date):
        start = selected_date
        end = selected_date
        labels = [selected_date.strftime("%B %d, %Y")]

        daily_revenue, total_revenue, total_sold, top_medicine = self.get_patient_revenue_summary(start, end)
        values = [daily_revenue.get(selected_date, 0)]

        self.revenue_title.configure( text=f"Revenue Summary ({selected_date.strftime('%B %d, %Y')})" )
        self.revenue_value.configure(text=f"₱{total_revenue:,.2f}")
        self.revenue_sold_value.configure(text=str(total_sold))
        self.top_medicine_label.configure(text=top_medicine)

        self.draw_revenue_chart(labels, values, self.revenue_chart_frame)
        
        self.revenue_context = { "title": self.revenue_title.cget("text"), "total_revenue": total_revenue, "total_sold": total_sold, "top_medicine": top_medicine, "labels": labels, "values": values, "mode": "custom_date", "start": selected_date, "end": selected_date }
        self.revenue_context["start"] = start
        self.revenue_context["end"] = end

    def parse_patient_prescription(self, prescription):
        parsed_lines = []

        for line in (prescription or "").splitlines():
            line = line.strip()
            if not line:
                continue

            if "|" in line:
                fields = [field.strip() for field in line.split("|")]
                if len(fields) < 6:
                    continue
                medicine, quantity_text, price_text = fields[0], fields[-2], fields[-1]
            else:
                match = re.match(r"^(.*?)\s+(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s*$", line)
                if not match:
                    continue
                details, quantity_text, price_text = match.groups()
                columns = re.split(r"\s{2,}", details.strip())
                medicine = columns[0].strip() if columns and columns[0].strip() else ""
                if not medicine and details.strip():
                    medicine = details.strip().split()[0]

            try:
                quantity = float(quantity_text)
                line_total = float(price_text)
            except ValueError:
                continue

            if medicine and quantity >= 0 and line_total >= 0:
                parsed_lines.append((medicine, quantity, line_total))

        return parsed_lines

    def get_patient_revenue_summary(self, start, end):
        self.cursor.execute(
            """SELECT DATE(date_of_visit), prescription
               FROM patients
               WHERE DATE(date_of_visit) BETWEEN %s AND %s""",
            (start, end)
        )

        daily_revenue = {}
        medicine_quantities = {}
        total_sold = 0.0

        for visit_date, prescription in self.cursor.fetchall():
            visit_date = datetime.strptime(str(visit_date), "%Y-%m-%d").date()
            for medicine, quantity, line_total in self.parse_patient_prescription(prescription):
                daily_revenue[visit_date] = daily_revenue.get(visit_date, 0) + line_total
                total_sold += quantity
                medicine_quantities[medicine] = medicine_quantities.get(medicine, 0) + quantity

        total_revenue = sum(daily_revenue.values())
        if total_sold.is_integer():
            total_sold = int(total_sold)
        top_medicine = max(medicine_quantities, key=medicine_quantities.get) if medicine_quantities else "-"
        return daily_revenue, total_revenue, total_sold, top_medicine
     
    def open_date_picker(self):
        min_date, max_date = self.get_patient_date_bounds()

        popup = ctk.CTkToplevel(self)
        popup.title("Select Date Range")
        self.center_window(popup, 420, 380)
        popup.resizable(False, False)

        popup.grab_set()
        popup.focus_force()

        ctk.CTkLabel( popup, text="Select Date Range", font=ctk.CTkFont(size=18, weight="bold") ).pack(pady=(15, 10))

        years = [str(y) for y in range(min_date.year, max_date.year + 1)]
        months_full = [ "Jan","Feb","Mar","Apr","May","Jun", "Jul","Aug","Sep","Oct","Nov","Dec" ]
        month_index = { "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6, "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12 }
        index_to_month = {v: k for k, v in month_index.items()}
        days = [str(d).zfill(2) for d in range(1, 32)]
        
        def update_days(year_menu, month_menu, day_menu):
            try:
                year = int(year_menu.get())
                month = month_index[month_menu.get()] 

                max_day = calendar.monthrange(year, month)[1]
                new_days = [str(d).zfill(2) for d in range(1, max_day + 1)]

                current_day = day_menu.get()
                day_menu.configure(values=new_days)

                if current_day in new_days:
                    day_menu.set(current_day)
                else:
                    day_menu.set(new_days[-1])

            except Exception as e:
                print("Day update error:", e)

        def build_section(title):
            frame = ctk.CTkFrame(popup, fg_color="transparent")
            frame.pack(pady=8)

            ctk.CTkLabel(frame, text=title, font=ctk.CTkFont(weight="bold")).pack(anchor="w")

            grid = ctk.CTkFrame(frame)
            grid.pack(pady=5)

            return grid
       
        start_grid = build_section("Start Date")

        ctk.CTkLabel(start_grid, text="Year").grid(row=0, column=0, padx=10)
        ctk.CTkLabel(start_grid, text="Month").grid(row=0, column=1, padx=10)
        ctk.CTkLabel(start_grid, text="Day").grid(row=0, column=2, padx=10)

        start_year = ctk.CTkOptionMenu(start_grid, values=years, width=80)
        start_month = ctk.CTkOptionMenu(start_grid, values=months_full, width=80)
        start_day = ctk.CTkOptionMenu(start_grid, values=days, width=60)
     
        start_year.configure(command=lambda _: update_days(start_year, start_month, start_day))
        start_month.configure(command=lambda _: update_days(start_year, start_month, start_day))

        start_year.set(str(min_date.year))
        start_month.set(index_to_month[min_date.month])
        start_day.set(str(min_date.day).zfill(2))
        
        update_days(start_year, start_month, start_day)

        start_year.grid(row=1, column=0, padx=10)
        start_month.grid(row=1, column=1, padx=10)
        start_day.grid(row=1, column=2, padx=10)

        # ================= END DATE =================
        end_grid = build_section("End Date")

        ctk.CTkLabel(end_grid, text="Year").grid(row=0, column=0, padx=10)
        ctk.CTkLabel(end_grid, text="Month").grid(row=0, column=1, padx=10)
        ctk.CTkLabel(end_grid, text="Day").grid(row=0, column=2, padx=10)

        end_year = ctk.CTkOptionMenu(end_grid, values=years, width=80)
        end_month = ctk.CTkOptionMenu(end_grid, values=months_full, width=80)
        end_day = ctk.CTkOptionMenu(end_grid, values=days, width=60)
        
        end_year.configure(command=lambda _: update_days(end_year, end_month, end_day))
        end_month.configure(command=lambda _: update_days(end_year, end_month, end_day))

        end_year.set(str(max_date.year))
        end_month.set(index_to_month[max_date.month])
        end_day.set(str(max_date.day).zfill(2))
        
        update_days(end_year, end_month, end_day)

        end_year.grid(row=1, column=0, padx=10)
        end_month.grid(row=1, column=1, padx=10)
        end_day.grid(row=1, column=2, padx=10)

        # ================= APPLY BUTTON =================
        def apply():
            
            start = datetime(
                int(start_year.get()),
                month_index[start_month.get()],
                int(start_day.get())
            ).date()

            end = datetime(
                int(end_year.get()),
                month_index[end_month.get()],
                int(end_day.get())
            ).date()

            popup.destroy()
            self.load_patient_data_custom(start, end)

        ctk.CTkButton( popup, text="Apply", width=160, height=35, fg_color="#2a9d8f", hover_color="#21867a", command=apply ).pack(pady=20)
    
    def open_revenue_date_picker(self):
        popup = ctk.CTkToplevel(self)
        popup.title("Select Date")
        self.center_window(popup, 350, 300)
        popup.grab_set()

        ctk.CTkLabel( popup, text="Select Date", font=ctk.CTkFont(size=18, weight="bold") ).pack(pady=15)

        years = [str(y) for y in range(2020, datetime.now().year + 1)]
        months = [str(m).zfill(2) for m in range(1, 13)]
        days = [str(d).zfill(2) for d in range(1, 32)]

        def update_days():
            try:
                year = int(year_cb.get())
                month = int(month_cb.get())
                max_day = calendar.monthrange(year, month)[1]

                new_days = [str(d).zfill(2) for d in range(1, max_day + 1)]
                day_cb.configure(values=new_days)

                if day_cb.get() not in new_days:
                    day_cb.set(new_days[-1])
            except:
                pass

        frame = ctk.CTkFrame(popup, fg_color="transparent")
        frame.pack(pady=15)

        ctk.CTkLabel(frame, text="Day").grid(row=0, column=0, padx=5, pady=5)
        ctk.CTkLabel(frame, text="Month").grid(row=0, column=1, padx=5, pady=5)
        ctk.CTkLabel(frame, text="Year").grid(row=0, column=2, padx=5, pady=5)

        years = [str(y) for y in range(2020, datetime.now().year + 1)]
        months_full = [ "Jan","Feb","Mar","Apr","May","Jun", "Jul","Aug","Sep","Oct","Nov","Dec" ]
        days = [str(d).zfill(2) for d in range(1, 32)]
        
        day_cb = ctk.CTkOptionMenu(frame, values=days, width=70)
        month_cb = ctk.CTkOptionMenu(frame, values=months_full, width=90)
        year_cb = ctk.CTkOptionMenu(frame, values=years, width=80)

        def update_days(*args):
            try:
                year = int(year_cb.get())
                month = months_full.index(month_cb.get()) + 1

                max_day = calendar.monthrange(year, month)[1]
                new_days = [str(d).zfill(2) for d in range(1, max_day + 1)]

                day_cb.configure(values=new_days)

                if day_cb.get() not in new_days:
                    day_cb.set(new_days[-1])
            except:
                pass

        month_cb.configure(command=lambda _: update_days())
        year_cb.configure(command=lambda _: update_days())    
        today = datetime.now()
        year_cb.set(str(today.year))
        month_cb.set(months_full[today.month - 1])
        day_cb.set(str(today.day).zfill(2))

        day_cb.grid(row=1, column=0, padx=5, pady=5)
        month_cb.grid(row=1, column=1, padx=5, pady=5)
        year_cb.grid(row=1, column=2, padx=5, pady=5)

        update_days()

        # APPLY BUTTON
        def apply():
            selected_date = datetime( int(year_cb.get()), months_full.index(month_cb.get()) + 1, int(day_cb.get()) ).date()
            popup.destroy()
            self.load_revenue_by_date(selected_date)
        ctk.CTkButton( popup, text="Apply", width=150, fg_color="#2a9d8f", command=apply ).pack(pady=20)
       
    def center_window(self, window, width, height): 
        window.update_idletasks()

        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()

        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)

        window.geometry(f"{width}x{height}+{x}+{y}")  
        
    def get_patient_date_bounds(self):
        self.cursor.execute(""" SELECT MIN(DATE(date_of_visit)), MAX(DATE(date_of_visit)) FROM patients """)
        return self.cursor.fetchone()
    
    def load_patient_data_custom(self, start, end):
        self.cursor.execute(""" SELECT COUNT(*) FROM patients WHERE DATE(date_of_visit) BETWEEN %s AND %s """, (start, end))

        total = self.cursor.fetchone()[0]

        self.cursor.execute(""" SELECT DATE(date_of_visit), COUNT(*) FROM patients WHERE DATE(date_of_visit) BETWEEN %s AND %s GROUP BY DATE(date_of_visit) ORDER BY DATE(date_of_visit) """, (start, end))

        data = self.cursor.fetchall()

        dates = [str(r[0]) for r in data]
        counts = [r[1] for r in data]

        self.update_patient_analytics("custom", start, end, dates, counts, total)
    
    def get_date_range(self, mode):
        today = datetime.now().date()
        if mode == "today":
            return today, today
        elif mode == "week":
            start = today - timedelta(days=today.weekday())
            end = start + timedelta(days=6)
            return start, end
        elif mode == "month":
            start = today.replace(day=1)
            end = today.replace(day=calendar.monthrange(today.year, today.month)[1])
            return start, end
        elif mode == "year":
            start = today.replace(month=1, day=1)
            return start, today
        
    def build_patient_labels(self, mode, start, end):
        labels = []

        if mode == "today":
            labels = [start.strftime("%b %d")]
        elif mode == "week":
            current = start
            while current <= end:
                labels.append(current.strftime("%b %d"))
                current += timedelta(days=1)
        elif mode == "month":
            labels = ["Week 1", "Week 2", "Week 3", "Week 4", "Week 5"]
        elif mode == "year":
            labels = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
        return labels   
    
    def build_revenue_labels(self, mode, start, end):
        labels = []

        if mode == "today":
            labels = [start.strftime("%B %d")]

        elif mode == "week":
            current = start
            while current <= end:
                labels.append(current.strftime("%b %d"))
                current += timedelta(days=1)
        elif mode == "month": labels = ["Week 1", "Week 2", "Week 3", "Week 4", "Week 5"]
        elif mode == "year":
            labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

        return labels   
    
    def load_medicine_data(self, selected_date):
        self.conn.ping(reconnect=True)
        cursor = self.conn.cursor(buffered=True)
        
        if not hasattr(self, "total_value"):
            return  
        # Total Medicine Sold - Reset every month (only current month)
        cursor.execute(""" 
            SELECT COUNT(*) FROM sold 
            WHERE YEAR(date_sold) = YEAR(%s) 
            AND MONTH(date_sold) = MONTH(%s) 
        """, (selected_date, selected_date))
        total_sold = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM medicines WHERE stock_status = 'Out of Stock'")
        out_stock = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM medicines WHERE stock_status = 'Low of Stock'")
        low_stock = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM medicines WHERE stock_status = 'In Stock'")
        in_stock = cursor.fetchone()[0]
        
        cursor.execute("""
            SELECT COUNT(*) 
            FROM medicines 
            WHERE expiry BETWEEN %s AND DATE_ADD(%s, INTERVAL 30 DAY)
        """, (selected_date, selected_date))
        expiry = cursor.fetchone()[0]
        
        # UPDATE UI
        self.total_value.configure(text=str(total_sold))
        self.out_value.configure(text=str(out_stock))
        self.low_value.configure(text=str(low_stock))
        self.in_value.configure(text=str(in_stock))
        self.expiry_value.configure(text=str(expiry)) 
        
        labels = ["Out", "Low", "In", "Expiry"]
        values = [out_stock, low_stock, in_stock, expiry]
        self.medicine_context = { "labels": labels, "values": values, "total": total_sold, "out": out_stock, "low": low_stock, "in_stock": in_stock, "expiry": expiry, "chart_path": None }
        self.draw_medicine_chart(labels, values)
        
    def load_revenue_data(self, mode):
        start, end = self.get_date_range(mode)
        labels = self.build_revenue_labels(mode, start, end)
        daily_revenue, total_revenue, total_sold, top_medicine = self.get_patient_revenue_summary(start, end)

        if mode in ("today", "week"):
            values = [daily_revenue.get(start + timedelta(days=index), 0) for index in range(len(labels))]
        elif mode == "month":
            values = [
                sum(amount for sale_date, amount in daily_revenue.items() if (sale_date.day - 1) // 7 == index)
                for index in range(len(labels))
            ]
        else:
            values = [
                sum(amount for sale_date, amount in daily_revenue.items() if sale_date.month == index + 1)
                for index in range(len(labels))
            ]
        
        self.revenue_title.configure(text=f"Revenue Summary ({mode.title()})")
        self.revenue_value.configure(text=f"₱{total_revenue:,.2f}")
        self.revenue_sold_value.configure(text=f"{total_sold}")
        self.top_medicine_label.configure(text=f"{top_medicine}")
        self.draw_revenue_chart(labels, values, self.revenue_chart_frame)
        
        self.revenue_context = { "title": self.revenue_title.cget("text"), "total_revenue": total_revenue, "total_sold": total_sold, "top_medicine": top_medicine, "labels": labels, "values": values }
        self.revenue_context["mode"] = mode if 'mode' in locals() else "custom"
        self.revenue_context["start"] = start
        self.revenue_context["end"] = end
        
    def draw_revenue_chart(self, labels, values, parent):
        if self.chart_canvas is not None:
            self.chart_canvas.get_tk_widget().destroy()
            self.chart_canvas = None

        fig, ax = plt.subplots(figsize=(6, 4))

        ax.bar(labels, values, alpha=0.6, label="Revenue (Bar)")
        ax.plot(labels, values, marker='o', label="Trend (Line)")
        self.revenue_chart_path = "revenue_chart.png"
        fig.savefig(self.revenue_chart_path, dpi=150, bbox_inches="tight")
        ax.set_title("Revenue Analytics Overview")
        ax.set_xlabel("Period")
        ax.set_ylabel("Revenue (₱)")
        ax.legend()
        ax.grid(True)
        
        fig.autofmt_xdate()

        self.chart_canvas = FigureCanvasTkAgg(fig, master=parent)
        self.chart_canvas.draw()
        self.chart_canvas.get_tk_widget().pack(fill="both", expand=True)    
        
    # draw chart para sa medicine tab
    def draw_medicine_chart(self, labels, values):
        if self.medicine_chart_canvas is not None:
            self.medicine_chart_canvas.get_tk_widget().destroy()
            self.medicine_chart_canvas = None
        if not labels or not values:
            return
        fig, ax = plt.subplots(figsize=(6, 4))

        ax.bar(labels, values)
        ax.set_xlabel("# Medicine")
        ax.set_ylabel("Count")
        ax.grid(True)

        fig.subplots_adjust(bottom=0.25)

        self.medicine_chart_canvas = FigureCanvasTkAgg(fig, master=self.medicine_chart_frame)
        self.medicine_chart_canvas.draw()
        self.medicine_chart_canvas.get_tk_widget().pack(fill="both", expand=True)
        
        fig.savefig("medicine_chart.png", dpi=150, bbox_inches="tight")
        self.medicine_context["chart_path"] = "medicine_chart.png"
        
    def draw_chart(self, parent, labels, values, title):
        if self.chart_canvas is not None:
            self.chart_canvas.get_tk_widget().destroy()
            self.chart_canvas = None

        fig, ax = plt.subplots(figsize=(6, 4))
        line, = ax.plot( labels, values, marker='o', linewidth=2, markersize=6 )

        ax.set_title(title)
        ax.set_ylabel("# of Patients")   
        ax.set_xlabel("Date")           
        ax.grid(True)

        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)

        fig.subplots_adjust(bottom=0.25)
        self.last_chart_path = "chart.png"
        fig.savefig(self.last_chart_path, dpi=150, bbox_inches="tight")

        annot = ax.annotate( "", xy=(0, 0), xytext=(0, 15), textcoords="offset points", ha="center", bbox=dict(boxstyle="round", fc="black", ec="white", alpha=0.0), color="white" )
        annot.set_visible(False)

        base_size = 6
        highlight_size = 10

        if self.chart_canvas is not None:
            self.chart_canvas.get_tk_widget().destroy()
            self.chart_canvas = None

        if not values or not labels:
            return
        
        def hover(event):
            if event.inaxes != ax:
                annot.set_visible(False)
                fig.canvas.draw_idle()
                return

            if event.xdata is None or event.ydata is None:
                return
            if not values or not labels:
                return
            closest_index = min(
                range(len(values)),
                key=lambda i: (
                    (event.xdata - i) ** 2 +  # X distance
                    (event.ydata - values[i]) ** 2  # Y distance
                )
            )

            x = labels[closest_index]
            y = values[closest_index]

            line.set_markersize(6)
            # highlight ONLY current point
            for j in range(len(values)):
                line.get_markersize()

            line.set_markersize(6 + 2)

            annot.xy = (closest_index, values[closest_index])
            annot.set_text(f"{x}\n{y}")
            annot.get_bbox_patch().set_alpha(0.9)
            annot.set_visible(True)

            fig.canvas.draw_idle()
        fig.canvas.mpl_connect("motion_notify_event", hover)

        self.chart_canvas = FigureCanvasTkAgg(fig, master=parent)
        self.chart_canvas.draw()
        self.chart_canvas.get_tk_widget().pack(fill="both", expand=True)
                
    def update_patient_analytics(self, mode, start, end, dates, counts, total):
        self.report_context = { "mode": mode, "start": start, "end": end, "dates": dates, "counts": counts, "total": total }

        self.analytics_title.configure( text=f"Analytics Overview ({mode.title()})" )
        # Create or update the total label.
        if not hasattr(self, "total_label"):
            self.total_label = ctk.CTkLabel( self.analytics_frame, font=ctk.CTkFont(size=16) )
            self.total_label.pack(pady=5)

        self.total_label.configure(text=f"Total Patients: {total}")

        self.draw_chart(self.chart_inner, dates, counts, f"{mode.title()} Patients Trend")
        
    def show_no_data_message(self):
        self.analytics_title.configure(text="Analytics Overview (No Data)")
        self.total_label.configure(text="Total Patients: 0")
        
        if self.chart_canvas is not None:
            self.chart_canvas.get_tk_widget().destroy()
            self.chart_canvas = None

        messagebox.showinfo("No Data", "No patients found for this period.")
        
    def build_patient_labels(self, mode, start, end):
            labels = []

            if mode == "today":
                labels = [start.strftime("%b %d")]

            elif mode == "week":
                current = start
                while current <= end:
                    labels.append(current.strftime("%b %d"))
                    current += timedelta(days=1)
            elif mode == "month":
                labels = ["Week 1", "Week 2", "Week 3", "Week 4", "Week 5"]
            elif mode == "year":
                labels = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
            return labels         
        
    def load_patient_data(self, mode):
        start, end = self.get_date_range(mode)
        
        self.cursor.execute(""" SELECT COUNT(*) FROM patients WHERE DATE(date_of_visit) BETWEEN %s AND %s """, (start, end))
        total = self.cursor.fetchone()[0]
        
        if total == 0:
            self.update_patient_analytics(mode, start, end, [], [], 0)
            return
        
        self.cursor.execute(""" SELECT DATE(date_of_visit), COUNT(*) FROM patients WHERE DATE(date_of_visit) BETWEEN %s AND %s GROUP BY DATE(date_of_visit) ORDER BY DATE(date_of_visit) """, (start, end))

        data = self.cursor.fetchall()
        raw_map = {str(r[0]): r[1] for r in data}

        labels = self.build_patient_labels(mode, start, end)

        counts = []

        for label in labels:
            match_value = 0

            for k, v in raw_map.items():
                date_obj = datetime.strptime(k, "%Y-%m-%d")

                if mode == "week":
                    if date_obj.strftime("%b %d") == label:
                        match_value = v
                        break

                elif mode == "month":
                    week_num = (date_obj.day - 1) // 7 + 1
                    if f"Week {week_num}" == label:
                        match_value += v

                elif mode == "year":
                    if date_obj.strftime("%b") == label:
                        match_value += v

                elif mode == "today":
                    if date_obj.strftime("%b %d") == label:
                        match_value = v
                        break

            counts.append(match_value)

        self.update_patient_analytics(mode, start, end, labels, counts, total)
        
    def open_file(self, path):
        if platform.system() == "Windows":
            os.startfile(path)
        elif platform.system() == "Darwin":
            os.system(f"open '{path}'")
        else:
            os.system(f"xdg-open '{path}'")
        
    def export_word(self):
        ctx = self.report_context

        if ctx["total"] == 0:
            self.show_no_data_message()
            return

        doc = Document()
        doc.add_heading(f"Analytics Report ({ctx['mode'].title()})", 0)

        doc.add_paragraph(f"Date Range: {ctx['start']} to {ctx['end']}")
        doc.add_paragraph(f"Total Patients: {ctx['total']}")

        doc.add_heading("Patient Data Table", level=1)

        table = doc.add_table(rows=1, cols=2)
        hdr = table.rows[0].cells
        hdr[0].text = "Date"
        hdr[1].text = "Patients"

        for d, c in zip(ctx["dates"], ctx["counts"]):
            row = table.add_row().cells
            row[0].text = str(d)
            row[1].text = str(c)

        doc.add_picture(self.last_chart_path, width=Inches(6))

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".docx")
        path = tmp.name
        tmp.close()

        doc.save(path)
        self.open_file(path)
            
    def export_excel(self):
        ctx = self.report_context

        if ctx["total"] == 0:
            self.show_no_data_message()
            return

        wb = Workbook()
        ws = wb.active
        ws.title = "Analytics Report"

        ws["A1"] = f"Analytics Report ({ctx['mode']})"
        ws["A2"] = f"Total Patients: {ctx['total']}"

        ws["A4"] = "Date"
        ws["B4"] = "Patients"

        for i, (d, c) in enumerate(zip(ctx["dates"], ctx["counts"]), start=5):
            ws[f"A{i}"] = str(d)
            ws[f"B{i}"] = c

        img = XLImage(self.last_chart_path)
        img.width = 600
        img.height = 350
        ws.add_image(img, "D4")

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
        path = tmp.name
        tmp.close()

        wb.save(path)
        self.open_file(path)
            
    def export_pdf(self):
        ctx = self.report_context

        if ctx["total"] == 0:
            self.show_no_data_message()
            return

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        path = tmp.name
        tmp.close()

        c = canvas.Canvas(path)

        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, 800, f"Analytics Report ({ctx['mode']})")

        c.setFont("Helvetica", 12)
        c.drawString(50, 780, f"Total Patients: {ctx['total']}")
        c.drawString(50, 760, f"Range: {ctx['start']} to {ctx['end']}")

        y = 730
        c.drawString(50, y, "Date | Patients")

        for d, v in zip(ctx["dates"], ctx["counts"]):
            y -= 15
            c.drawString(50, y, f"{d} | {v}")

        c.drawImage(self.last_chart_path, 50, 300, width=500, height=300)

        c.save()
        self.open_file(path)
        
    def export_medicine_word(self):
        ctx = self.medicine_context

        doc = Document()
        doc.add_heading("Medicine Report", 0)

        doc.add_paragraph(f"Total Sold: {ctx['total']}")
        doc.add_paragraph(f"Out of Stock: {ctx['out']}")
        doc.add_paragraph(f"Low Stock: {ctx['low']}")
        doc.add_paragraph(f"In Stock: {ctx['in_stock']}")
        doc.add_paragraph(f"Near Expiry: {ctx['expiry']}")

        doc.add_picture(ctx["chart_path"], width=Inches(6))

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".docx")
        path = tmp.name
        tmp.close()

        doc.save(path)
        self.open_file(path)
        
    def export_medicine_excel(self):
        ctx = self.medicine_context

        wb = Workbook()
        ws = wb.active
        ws.title = "Medicine Report"

        ws["A1"] = "Medicine Report"
        ws["A2"] = f"Total Sold: {ctx['total']}"

        ws["A4"] = "Category"
        ws["B4"] = "Count"

        for i, (l, v) in enumerate(zip(ctx["labels"], ctx["values"]), start=5):
            ws[f"A{i}"] = l
            ws[f"B{i}"] = v

        img = XLImage(ctx["chart_path"])
        img.width = 600
        img.height = 350
        ws.add_image(img, "D4")

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
        path = tmp.name
        tmp.close()

        wb.save(path)
        self.open_file(path)
        
    def export_medicine_pdf(self):
        ctx = self.medicine_context

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        path = tmp.name
        tmp.close()

        c = canvas.Canvas(path)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, 800, "Medicine Report")
        c.setFont("Helvetica", 12)
        c.drawString(50, 780, f"Total Sold: {ctx['total']}")
        y = 780
        for l, v in zip(ctx["labels"], ctx["values"]):
            y -= 20
            c.drawString(50, y, f"{l}: {v}")
        c.drawImage(ctx["chart_path"], 50, 300, width=500, height=300)
        c.save()
        self.open_file(path)
        
    def save_medicine_report(self):
        try:
            ctx = self.medicine_context

            if not ctx or ctx["total"] == 0:
                messagebox.showwarning("No Data", "No medicine data to save.")
                return
            self.cursor.execute(""" SELECT COUNT(*) FROM medicine_reports WHERE YEAR(created_at) = YEAR(CURDATE()) AND MONTH(created_at) = MONTH(CURDATE()) """)
            exists = self.cursor.fetchone()[0]

            if exists > 0:
                messagebox.showwarning( "Already Saved", "This data was already saved. Please wait for the next month." )
                return
            # Read chart image as binary
            chart_data = None
            if ctx["chart_path"] and os.path.exists(ctx["chart_path"]):
                with open(ctx["chart_path"], "rb") as f:
                    chart_data = f.read()

            query = """ INSERT INTO medicine_reports (total_sold, out_stock, low_stock, in_stock, expiry, chart) VALUES (%s, %s, %s, %s, %s, %s) """
            values = ( ctx["total"], ctx["out"], ctx["low"], ctx["in_stock"], ctx["expiry"], chart_data )
            self.cursor.execute(query, values)
            self.conn.commit()
            messagebox.showinfo("Success", "Medicine report saved to database!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save report:\n{e}")
            
    def open_history_modal(self):

        if hasattr(self, "history_modal") and self.history_modal.winfo_exists():
            self.history_modal.destroy()
            del self.history_modal

        self.current_medicine_context = self.medicine_context.copy()

        self.history_modal = ctk.CTkToplevel(self)
        modal = self.history_modal
        modal.title("Saved Reports History")
        self.center_window(modal, 650, 450)

        modal.grab_set()

        ctk.CTkLabel( modal, text="Saved Medicine Reports", font=ctk.CTkFont(size=18, weight="bold") ).pack(pady=10)
        
        filter_frame = ctk.CTkFrame(modal, fg_color="transparent")
        filter_frame.pack(pady=5)

        ctk.CTkLabel(filter_frame, text="Show Data of:").pack(side="left", padx=5)

        # MONTH - Use month names (Jan, Feb, Mar, etc.)
        months = [calendar.month_abbr[m] for m in range(1, 13)]  # Jan, Feb, Mar, etc.
        month_cb = ctk.CTkOptionMenu(filter_frame, values=months)
        month_cb.set(calendar.month_abbr[datetime.now().month])
        month_cb.pack(side="left", padx=5)

        # YEAR
        years = [str(y) for y in range(2020, datetime.now().year + 1)]
        year_cb = ctk.CTkOptionMenu(filter_frame, values=years)
        year_cb.set(str(datetime.now().year))
        year_cb.pack(side="left", padx=5)

        container = ctk.CTkFrame(modal)
        container.pack(fill="both", expand=True, padx=10, pady=10)

        scroll = ctk.CTkScrollableFrame(container)
        scroll.pack(fill="both", expand=True)

        def load_history():
            for w in scroll.winfo_children():
                w.destroy()

            month_name = month_cb.get()
            year = year_cb.get()
            
            # Convert month name (Jan, Feb, etc.) back to number (1, 2, etc.)
            month = list(calendar.month_abbr).index(month_name)

            self.cursor.execute(""" SELECT id, created_at FROM medicine_reports WHERE MONTH(created_at) = %s AND YEAR(created_at) = %s ORDER BY created_at DESC """, (month, year))
            records = self.cursor.fetchall()

            if not records:
                ctk.CTkLabel(scroll, text="No reports found").pack(pady=20)
                return

            for rid, date in records:
                item = ctk.CTkFrame(scroll)
                item.pack(fill="x", pady=5, padx=5)

                # Format date nicely
                formatted_date = date.strftime("%B %d, %Y %I:%M %p") if date else "N/A"
                ctk.CTkLabel( item, text=f"Report ID: {rid} | Date: {formatted_date}" ).pack(side="left", padx=10)
                ctk.CTkButton( item, text="View", width=80, command=lambda r=rid: self.view_report(r) ).pack(side="right", padx=5)
                ctk.CTkButton( item, text="Delete", width=80, fg_color="red", command=lambda r=rid: self.delete_report(r) ).pack(side="right", padx=5)
       
        # Update dropdowns with command to auto-filter
        month_cb.configure(command=lambda m: load_history())
        year_cb.configure(command=lambda y: load_history())
        
        load_history()
        
    def view_report(self, report_id):
        try:
            self.cursor.execute(""" SELECT total_sold, out_stock, low_stock, in_stock, expiry FROM medicine_reports WHERE id = %s """, (report_id,))
            row = self.cursor.fetchone()

            if not row:
                messagebox.showerror("Error", "Report not found")
                return

            total, out_s, low_s, in_s, exp = row

            self.total_value.configure(text=str(total))
            self.out_value.configure(text=str(out_s))
            self.low_value.configure(text=str(low_s))
            self.in_value.configure(text=str(in_s))
            self.expiry_value.configure(text=str(exp))

            labels = ["Out", "Low", "In", "Expiry"]
            values = [out_s, low_s, in_s, exp]

            self.medicine_context = { "labels": labels, "values": values, "total": total, "out": out_s, "low": low_s, "in_stock": in_s, "expiry": exp, "chart_path": None }
            self.draw_medicine_chart(labels, values)
            self.back_btn.pack(pady=5)
            
            if hasattr(self, "history_modal") and self.history_modal.winfo_exists():
                self.history_modal.destroy()
                del self.history_modal

        except Exception as e:
            messagebox.showerror("Error", str(e))
    def back_to_current(self):
        try:
            ctx = self.current_medicine_context

            if not ctx:
                return

            self.total_value.configure(text=str(ctx["total"]))
            self.out_value.configure(text=str(ctx["out"]))
            self.low_value.configure(text=str(ctx["low"]))
            self.in_value.configure(text=str(ctx["in_stock"]))
            self.expiry_value.configure(text=str(ctx["expiry"]))
            
            self.draw_medicine_chart(ctx["labels"], ctx["values"])
            self.medicine_context = ctx
            self.back_btn.pack_forget()
            self.medicine_analytics_title.configure(text="Analytics Overview")
        except Exception as e:
            messagebox.showerror("Error", str(e))
            
    def delete_report(self, report_id):
        try:
            confirm = messagebox.askyesno( "Confirm Delete", "Are you sure you want to delete this report?" )

            if not confirm:
                return
            self.cursor.execute(""" DELETE FROM medicine_reports WHERE id = %s """, (report_id,))
            self.conn.commit()
            messagebox.showinfo("Deleted", "Report deleted successfully!")
            # refresh modal after delete
            if hasattr(self, "history_modal") and self.history_modal.winfo_exists():
                self.history_modal.destroy()
                self.open_history_modal()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete report:\n{e}")
            
    def export_revenue_word(self):
        if not hasattr(self, "revenue_context"):
            messagebox.showerror("No Data", "Please load revenue data first.")
            return

        ctx = self.revenue_context

        doc = Document()
        doc.add_heading(ctx["title"], 0)

        doc.add_paragraph(f"Total Revenue: ₱{ctx['total_revenue']:,.2f}")
        doc.add_paragraph(f"Total Sold: {ctx['total_sold']}")
        doc.add_paragraph(f"Top Medicine: {ctx['top_medicine']}")

        doc.add_heading("Revenue Breakdown", level=1)
        doc.add_picture(self.revenue_chart_path, width=Inches(6))

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".docx")
        path = tmp.name
        tmp.close()

        doc.save(path)
        self.open_file(path)
    
    def export_revenue_excel(self):
        if not hasattr(self, "revenue_context"):
            messagebox.showerror("No Data", "Please load revenue data first.")
            return

        ctx = self.revenue_context

        wb = Workbook()
        ws = wb.active
        ws.title = "Revenue Report"

        ws["A1"] = ctx["title"]
        ws["A2"] = f"Total Revenue: {ctx['total_revenue']:,.2f}"
        ws["A3"] = f"Total Sold: {ctx['total_sold']}"
        ws["A4"] = f"Top Medicine: {ctx['top_medicine']}"

        ws["A6"] = "Label"
        ws["B6"] = "Revenue"

        for i, (l, v) in enumerate(zip(ctx["labels"], ctx["values"]), start=7):
            ws[f"A{i}"] = l
            ws[f"B{i}"] = v
        img = XLImage(self.revenue_chart_path)
        img.width = 600
        img.height = 350
        ws.add_image(img, "D5")
        
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
        path = tmp.name
        tmp.close()

        wb.save(path)
        self.open_file(path)
    
    def export_revenue_pdf(self):
        if not hasattr(self, "revenue_context"):
            messagebox.showerror("No Data", "Please load revenue data first.")
            return

        ctx = self.revenue_context

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        path = tmp.name
        tmp.close()

        c = canvas.Canvas(path, pagesize=landscape(A4))

        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, 550, ctx["title"])

        c.setFont("Helvetica", 12)
        c.drawString(50, 520, f"Total Revenue:{ctx['total_revenue']:,.2f}")
        c.drawString(50, 500, f"Total Sold: {ctx['total_sold']}")
        c.drawString(50, 480, f"Top Medicine: {ctx['top_medicine']}")

        y = 450
        c.drawImage(self.revenue_chart_path, 200, 50, width=500, height=300)
        c.drawString(50, y, "Label | Revenue")
        
        for l, v in zip(ctx["labels"], ctx["values"]):
            y -= 20
            c.drawString(50, y, f"{l} | {v:,.2f}")
        
        c.save()
        self.open_file(path)
        
    def figure_to_png(self, fig):
        image_buffer = io.BytesIO()
        fig.savefig(image_buffer, format="png", dpi=150, bbox_inches="tight")
        image_buffer.seek(0)
        return image_buffer