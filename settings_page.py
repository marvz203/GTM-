import customtkinter as ctk

class SettingsPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self.pack_propagate(False)

        ctk.CTkLabel(self, text="Settings", font=ctk.CTkFont(size=24, weight="bold")).pack(pady=20)

        # Dark/Light mode switch
        self.mode_var = ctk.StringVar(value=ctk.get_appearance_mode())
        ctk.CTkLabel(self, text="Choose Theme:", font=ctk.CTkFont(size=16)).pack(pady=(10,5))
        
        self.mode_option = ctk.CTkOptionMenu(
            self,
            values=["Light", "Dark", "System"],
            variable=self.mode_var,
            command=self.change_mode  # callback when selection changes
        )
        self.mode_option.pack(pady=10)

    def change_mode(self, new_mode):
        ctk.set_appearance_mode(new_mode)

    
