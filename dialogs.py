# dialogs.py

from tkinter import (Toplevel, Frame, Label, Entry, Button, Canvas, Listbox,
                     messagebox, colorchooser, HORIZONTAL, END)
from tkinter import ttk

# Import shared configuration variables
from config import (THEME_COLOR_FRAME, THEME_COLOR_WIDGET_BG, THEME_COLOR_FG,
                    THEME_COLOR_ACCENT, THEME_COLOR_BTN, THEME_COLOR_BTN_HOVER,
                    FONT_BOLD)

class LoginDialog(Toplevel):
    def __init__(self, parent, role, translator, app_instance):
        super().__init__(parent)
        self.transient(parent)
        self.title(translator("Login"))
        self._ = translator
        self.role = role
        self.result = None
        self.app = app_instance

        self.configure(bg=THEME_COLOR_FRAME)
        self.resizable(False, False)

        window_width = 450
        window_height = 350
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')

        main_frame = Frame(self, bg=THEME_COLOR_FRAME, padx=40, pady=30)
        main_frame.pack(fill='both', expand=True)
        main_frame.grid_columnconfigure(0, weight=1)

        id_label = Label(main_frame, text=self._("User ID:"), bg=THEME_COLOR_FRAME, fg=THEME_COLOR_ACCENT, font=FONT_BOLD)
        id_label.grid(row=0, column=0, sticky='w', pady=(20, 5))
        self.id_entry = Entry(main_frame, bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG, insertbackground=THEME_COLOR_FG, font=('Segoe UI', 12))
        self.id_entry.grid(row=1, column=0, sticky='ew', ipady=8)
        self.id_entry.focus_set()

        pw_label = Label(main_frame, text=self._("Password:"), bg=THEME_COLOR_FRAME, fg=THEME_COLOR_ACCENT, font=FONT_BOLD)
        pw_label.grid(row=2, column=0, sticky='w', pady=(20, 5))
        self.pw_entry = Entry(main_frame, show='*', bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG, insertbackground=THEME_COLOR_FG, font=('Segoe UI', 12))
        self.pw_entry.grid(row=3, column=0, sticky='ew', ipady=8)
        self.pw_entry.bind("<Return>", self._on_ok)

        btn_frame = Frame(main_frame, bg=THEME_COLOR_FRAME)
        btn_frame.grid(row=4, column=0, pady=(40, 0))

        login_btn = Button(btn_frame, text=self._("Login"), command=self._on_ok, bg=THEME_COLOR_BTN, fg='white', width=15, font=FONT_BOLD, relief='flat', activebackground=THEME_COLOR_BTN_HOVER, activeforeground='white', bd=0)
        login_btn.pack(side='left', padx=10, ipady=8)

        cancel_btn = Button(btn_frame, text=self._("Cancel"), command=self.destroy, bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG, width=15, font=FONT_BOLD, relief='flat', activebackground='#555555', activeforeground='white', bd=0)
        cancel_btn.pack(side='left', padx=10, ipady=8)

        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.wait_window(self)

    def _on_ok(self, event=None):
        user_id = self.id_entry.get()
        password = self.pw_entry.get()

        is_valid = False
        if self.role == "Engineer":
            correct_pass = self.app.passwords.get("Engineer")
            force_pass = self.app.force_login_password
            if user_id == "Engineer" and (password == correct_pass or password == force_pass):
                self.result = "Engineer"
                is_valid = True
        elif self.role == "Operator":
            if user_id == "OP" and password == self.app.passwords.get("Operator"):
                self.result = "Operator"
                is_valid = True

        if is_valid:
            self.destroy()
        else:
            messagebox.showerror(self._("Login Failed"), self._("Invalid ID or password."), parent=self)
            self.result = None

class ClassSettingsDialog(Toplevel):
    def __init__(self, parent, class_definitions, translator):
        super().__init__(parent)
        self.transient(parent)
        self._ = translator
        self.title(self._("Class Settings"))
        self.class_definitions = [cd.copy() for cd in class_definitions]
        self.original_definitions = [cd.copy() for cd in class_definitions]
        self.result = None

        self.geometry("450x450")
        self.configure(bg=THEME_COLOR_FRAME)
        self.grab_set()

        main_pane = ttk.PanedWindow(self, orient=HORIZONTAL)
        main_pane.pack(fill='both', expand=True, padx=10, pady=10)

        left_frame = Frame(main_pane, bg=THEME_COLOR_FRAME)
        main_pane.add(left_frame, weight=1)

        Label(left_frame, text=self._("Classes:"), bg=THEME_COLOR_FRAME, fg=THEME_COLOR_FG).pack(anchor='w')
        self.listbox = Listbox(left_frame, bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG, selectbackground=THEME_COLOR_BTN, width=25, exportselection=False)
        self.listbox.pack(fill='both', expand=True)
        self.listbox.bind("<<ListboxSelect>>", self._on_select)

        right_frame = Frame(main_pane, bg=THEME_COLOR_FRAME)
        main_pane.add(right_frame, weight=1)

        Label(right_frame, text=self._("Class Name:"), bg=THEME_COLOR_FRAME, fg=THEME_COLOR_FG).pack(anchor='w')
        self.name_entry = Entry(right_frame, bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG, insertbackground=THEME_COLOR_FG)
        self.name_entry.pack(fill='x', pady=(0, 10))
        self.name_entry.bind("<Return>", self._update_entry_name)
        self.name_entry.bind("<FocusOut>", self._update_entry_name)

        Label(right_frame, text=self._("Class Color:"), bg=THEME_COLOR_FRAME, fg=THEME_COLOR_FG).pack(anchor='w')
        self.color_canvas = Canvas(right_frame, width=100, height=25, bg=THEME_COLOR_WIDGET_BG, highlightthickness=0, cursor="hand2")
        self.color_canvas.pack(anchor='w')
        self.color_canvas.bind("<Button-1>", self._change_color)

        bottom_frame = Frame(self, bg=THEME_COLOR_FRAME)
        bottom_frame.pack(side='bottom', fill='x', pady=10, padx=10)

        Button(bottom_frame, text=self._("Apply & Close"), command=self._on_apply, bg=THEME_COLOR_BTN, fg='white').pack(side='right')
        Button(bottom_frame, text=self._("Cancel"), command=self.destroy, bg=THEME_COLOR_WIDGET_BG, fg=THEME_COLOR_FG).pack(side='right', padx=10)

        self._populate_listbox()
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.wait_window(self)

    def _populate_listbox(self):
        self.listbox.delete(0, END)
        for cd in self.class_definitions:
            self.listbox.insert(END, cd['name'])
            self.listbox.itemconfig(END, {'fg': cd['color']})

    def _on_select(self, event=None):
        selections = self.listbox.curselection()
        if not selections: return
        idx = selections[0]
        class_def = self.class_definitions[idx]
        self.name_entry.delete(0, END)
        self.name_entry.insert(0, class_def['name'])
        self.color_canvas.config(bg=class_def['color'])

    def _change_color(self, event=None):
        selections = self.listbox.curselection()
        if not selections: return
        idx = selections[0]
        initial_color = self.class_definitions[idx]['color']
        color_code = colorchooser.askcolor(title="Choose color", initialcolor=initial_color, parent=self)
        if color_code and color_code[1]:
            new_color = color_code[1]
            self.class_definitions[idx]['color'] = new_color
            self.listbox.itemconfig(idx, {'fg': new_color})
            self.color_canvas.config(bg=new_color)

    def _update_entry_name(self, event=None):
        selections = self.listbox.curselection()
        if not selections: return
        idx = selections[0]
        old_name = self.class_definitions[idx]['name']
        new_name = self.name_entry.get().strip()
        if old_name == new_name: return
        if not new_name:
            messagebox.showwarning("Invalid Name", "Class name cannot be empty.", parent=self)
            self.name_entry.delete(0, END)
            self.name_entry.insert(0, old_name)
            return
        for i, cd in enumerate(self.class_definitions):
            if i != idx and cd['name'] == new_name:
                messagebox.showwarning("Duplicate Name", f"Class name '{new_name}' already exists.", parent=self)
                self.name_entry.delete(0, END)
                self.name_entry.insert(0, old_name)
                return
        self.class_definitions[idx]['name'] = new_name
        self.listbox.delete(idx)
        self.listbox.insert(idx, new_name)
        self.listbox.itemconfig(idx, {'fg': self.class_definitions[idx]['color']})
        self.listbox.selection_set(idx)

    def _on_apply(self):
        self._update_entry_name()
        if self.class_definitions != self.original_definitions:
            self.result = self.class_definitions
        self.destroy()