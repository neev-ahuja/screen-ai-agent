import tkinter as tk
import customtkinter as ctk
from tkinter import messagebox
import threading
import pystray
from PIL import Image, ImageDraw, ImageGrab
import os
import subprocess
import re

def get_ai_response(user_input: str) -> dict:
    response_text = f"I understand you said: '{user_input}'. "
    commands = []
    if "file" in user_input.lower() or "directory" in user_input.lower():
        response_text += "Here are some file management commands you might find useful:"
        commands = [
            "ls -la",
            "pwd",
            "df -h",
            "du -sh *"
        ]
    elif "system" in user_input.lower() or "process" in user_input.lower():
        response_text += "Here are some system monitoring commands:"
        commands = [
            "ps aux | head -10",
            "top -n 1 | head -20",
            "free -h",
            "uname -a"
        ]
    elif "network" in user_input.lower():
        response_text += "Here are some network diagnostic commands:"
        commands = [
            "ping -c 4 google.com",
            "netstat -tuln",
            "ifconfig",
            "nslookup google.com"
        ]
    elif "git" in user_input.lower():
        response_text += "Here are some common Git commands:"
        commands = [
            "git status",
            "git log --oneline -10",
            "git branch -a",
            "git diff --stat"
        ]
    else:
        response_text += "How can I help you further? Try asking about files, system, network, or git commands."
    return {
        "text": response_text,
        "commands": commands
    }

def create_tray_icon():
    image = Image.new('RGBA', (64, 64), color=(0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse([8, 8, 56, 56], fill=(16, 163, 127), outline=(255, 255, 255), width=2)
    draw.text((28, 26), "AI", fill="white", anchor="mm")
    return image

class CommandWidget(ctk.CTkFrame):
    def __init__(self, parent, command, on_check_change=None):
        super().__init__(parent, fg_color="#21262D", corner_radius=8)
        self.command = command
        self.on_check_change = on_check_change
        self.checkbox = ctk.CTkCheckBox(
            self,
            text="",
            width=20,
            height=20,
            command=self.on_checkbox_change,
            fg_color="#238636",
            hover_color="#2EA043"
        )
        self.checkbox.pack(side="left", padx=(10, 5), pady=10)
        self.command_label = ctk.CTkLabel(
            self,
            text=command,
            font=ctk.CTkFont(family="Consolas", size=12),
            text_color="#E6EDF3",
            anchor="w"
        )
        self.command_label.pack(side="left", fill="x", expand=True, padx=(5, 10), pady=10)
    def on_checkbox_change(self):
        if self.on_check_change:
            self.on_check_change()
    def is_checked(self):
        return self.checkbox.get()
    def set_checked(self, value):
        if value:
            self.checkbox.select()
        else:
            self.checkbox.deselect()

class ModernAIChat:
    def __init__(self, root):
        self.root = root
        self.setup_window()
        self.chat_history = []
        self.create_ui()
    def setup_window(self):
        self.root.title("AI Assistant")
        self.root.geometry("420x700")
        self.root.minsize(400, 600)
        self.root.configure(bg='#0D1117')
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.root.attributes("-topmost", True)
        self.root.protocol("WM_DELETE_WINDOW", self.minimize_to_tray)
    def create_ui(self):
        main_container = ctk.CTkFrame(self.root, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=0, pady=0)
        self.create_header(main_container)
        self.create_chat_area(main_container)
        self.create_input_area(main_container)
    def create_header(self, parent):
        header_frame = ctk.CTkFrame(parent, height=70, fg_color="#1C2128", corner_radius=0)
        header_frame.pack(fill="x", padx=0, pady=0)
        header_frame.pack_propagate(False)
        title_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        title_frame.pack(expand=True, fill="both")
        title_label = ctk.CTkLabel(
            title_frame, 
            text="AI Assistant", 
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#58A6FF"
        )
        title_label.pack(side="left", padx=20, pady=20)
        button_frame = ctk.CTkFrame(title_frame, fg_color="transparent")
        button_frame.pack(side="right", padx=15, pady=15)
        screen_btn = ctk.CTkButton(
            button_frame,
            text="Start Sharing",
            width=120,
            height=32,
            command=self.share_screen,
            fg_color="#238636",
            hover_color="#2EA043",
            font=ctk.CTkFont(size=12)
        )
        screen_btn.pack(side="right", padx=(0, 10))
        settings_btn = ctk.CTkButton(
            button_frame,
            text="⚙️",
            width=32,
            height=32,
            command=self.show_settings,
            fg_color="#21262D",
            hover_color="#30363D",
            font=ctk.CTkFont(size=14)
        )
        settings_btn.pack(side="right", padx=(0, 5))
    def create_chat_area(self, parent):
        chat_container = ctk.CTkFrame(parent, fg_color="#0D1117", corner_radius=0)
        chat_container.pack(fill="both", expand=True, padx=0, pady=0)
        self.chat_frame = ctk.CTkScrollableFrame(
            chat_container,
            fg_color="transparent",
            scrollbar_button_color="#30363D",
            scrollbar_button_hover_color="#484F58"
        )
        self.chat_frame.pack(fill="both", expand=True, padx=15, pady=15)
        welcome_msg = ctk.CTkFrame(self.chat_frame, fg_color="#1C2128", corner_radius=12)
        welcome_msg.pack(fill="x", pady=(0, 15))
        welcome_label = ctk.CTkLabel(
            welcome_msg,
            text="Hello! I'm your AI assistant. How can I help you today?\nTry asking about 'file commands', 'system info', 'network tools', or 'git commands'.",
            font=ctk.CTkFont(size=14),
            text_color="#E6EDF3",
            wraplength=350,
            justify="left"
        )
        welcome_label.pack(padx=15, pady=15)
    def create_input_area(self, parent):
        input_container = ctk.CTkFrame(parent, height=80, fg_color="#1C2128", corner_radius=0)
        input_container.pack(fill="x", padx=0, pady=0)
        input_container.pack_propagate(False)
        input_frame = ctk.CTkFrame(input_container, fg_color="transparent")
        input_frame.pack(fill="both", expand=True, padx=15, pady=15)
        self.message_entry = ctk.CTkEntry(
            input_frame,
            placeholder_text="Type your message...",
            height=40,
            font=ctk.CTkFont(size=14),
            fg_color="#21262D",
            border_color="#30363D",
            placeholder_text_color="#7D8590"
        )
        self.message_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.message_entry.bind("<Return>", self.send_message)
        self.message_entry.bind("<KeyRelease>", self.on_key_release)
        self.send_button = ctk.CTkButton(
            input_frame,
            text="➤",
            width=50,
            height=40,
            command=self.send_message,
            state="disabled",
            fg_color="#238636",
            hover_color="#2EA043",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        self.send_button.pack(side="right")
    def on_key_release(self, event=None):
        text = self.message_entry.get().strip()
        if text:
            self.send_button.configure(state="normal")
        else:
            self.send_button.configure(state="disabled")
    def add_message(self, message, is_user=True):
        message_frame = ctk.CTkFrame(
            self.chat_frame, 
            fg_color="#0366D6" if is_user else "#1C2128",
            corner_radius=18
        )
        if is_user:
            message_frame.pack(fill="x", pady=(0, 10), padx=(50, 0), anchor="e")
        else:
            message_frame.pack(fill="x", pady=(0, 15), padx=(0, 50), anchor="w")
        message_label = ctk.CTkLabel(
            message_frame,
            text=message,
            font=ctk.CTkFont(size=14),
            text_color="#FFFFFF" if is_user else "#E6EDF3",
            wraplength=300,
            justify="left"
        )
        message_label.pack(padx=15, pady=12, anchor="w")
        self.chat_frame._parent_canvas.yview_moveto(1.0)
    def add_command_panel(self, commands):
        if not commands:
            return
        command_panel = ctk.CTkFrame(
            self.chat_frame,
            fg_color="#1C2128",
            corner_radius=12
        )
        command_panel.pack(fill="x", pady=(0, 15), padx=(0, 50))
        header_frame = ctk.CTkFrame(command_panel, fg_color="transparent")
        header_frame.pack(fill="x", padx=15, pady=(15, 10))
        ctk.CTkLabel(
            header_frame,
            text="🔧 Suggested Commands",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#58A6FF"
        ).pack(side="left")
        button_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        button_frame.pack(side="right")
        select_all_btn = ctk.CTkButton(
            button_frame,
            text="Select All",
            width=70,
            height=25,
            command=lambda: self.toggle_all_commands(command_panel, True),
            fg_color="#238636",
            hover_color="#2EA043",
            font=ctk.CTkFont(size=11)
        )
        select_all_btn.pack(side="left", padx=(0, 5))
        deselect_all_btn = ctk.CTkButton(
            button_frame,
            text="Deselect All",
            width=70,
            height=25,
            command=lambda: self.toggle_all_commands(command_panel, False),
            fg_color="#6F42C1",
            hover_color="#8A63D2",
            font=ctk.CTkFont(size=11)
        )
        deselect_all_btn.pack(side="right")
        commands_container = ctk.CTkFrame(command_panel, fg_color="transparent")
        commands_container.pack(fill="x", padx=15, pady=(0, 10))
        command_widgets = []
        for command in commands:
            cmd_widget = CommandWidget(
                commands_container,
                command,
                on_check_change=lambda: self.update_run_button_state(command_panel)
            )
            cmd_widget.pack(fill="x", pady=2)
            command_widgets.append(cmd_widget)
        command_panel.command_widgets = command_widgets
        execute_frame = ctk.CTkFrame(command_panel, fg_color="transparent")
        execute_frame.pack(fill="x", padx=15, pady=(0, 15))
        self.run_button = ctk.CTkButton(
            execute_frame,
            text="▶ Run Selected Commands",
            command=lambda: self.run_selected_commands(command_panel),
            state="disabled",
            fg_color="#DA3633",
            hover_color="#F85149",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.run_button.pack()
        command_panel.run_button = self.run_button
        self.chat_frame._parent_canvas.yview_moveto(1.0)
    def toggle_all_commands(self, command_panel, select_all):
        for widget in command_panel.command_widgets:
            widget.set_checked(select_all)
        self.update_run_button_state(command_panel)
    def update_run_button_state(self, command_panel):
        has_selection = any(widget.is_checked() for widget in command_panel.command_widgets)
        state = "normal" if has_selection else "disabled"
        command_panel.run_button.configure(state=state)
    def run_selected_commands(self, command_panel):
        selected_commands = [
            widget.command for widget in command_panel.command_widgets 
            if widget.is_checked()
        ]
        if not selected_commands:
            return
        self.show_command_execution_dialog(selected_commands)
    def show_command_execution_dialog(self, commands):
        exec_window = ctk.CTkToplevel(self.root)
        exec_window.title("Command Execution")
        exec_window.geometry("700x500")
        exec_window.attributes("-topmost", True)
        main_frame = ctk.CTkFrame(exec_window, fg_color="#0D1117")
        main_frame.pack(fill="both", expand=True, padx=0, pady=0)
        header = ctk.CTkLabel(
            main_frame,
            text="🔧 Executing Commands",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#58A6FF"
        )
        header.pack(pady=20)
        output_frame = ctk.CTkFrame(main_frame, fg_color="#1C2128")
        output_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        output_text = ctk.CTkTextbox(
            output_frame,
            font=ctk.CTkFont(family="Consolas", size=12),
            fg_color="#21262D",
            text_color="#E6EDF3",
            wrap="word"
        )
        output_text.pack(fill="both", expand=True, padx=15, pady=15)
        button_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        button_frame.pack(pady=(0, 20))
        close_btn = ctk.CTkButton(
            button_frame,
            text="Close",
            command=exec_window.destroy,
            fg_color="#DA3633",
            hover_color="#F85149"
        )
        close_btn.pack()
        def execute_commands():
            for i, command in enumerate(commands, 1):
                exec_window.after(0, lambda cmd=command, num=i: output_text.insert("end", f"\n{'='*50}\n[{num}/{len(commands)}] Executing: {cmd}\n{'='*50}\n"))
                try:
                    if self.is_safe_command(command):
                        result = subprocess.run(
                            command,
                            shell=True,
                            capture_output=True,
                            text=True,
                            timeout=30
                        )
                        output = f"Exit Code: {result.returncode}\n"
                        if result.stdout:
                            output += f"Output:\n{result.stdout}\n"
                        if result.stderr:
                            output += f"Error:\n{result.stderr}\n"
                    else:
                        output = "Command blocked for safety reasons\n"
                except subprocess.TimeoutExpired:
                    output = "Command timed out after 30 seconds\n"
                except Exception as e:
                    output = f"Error executing command: {str(e)}\n"
                exec_window.after(0, lambda o=output: output_text.insert("end", o))
                exec_window.after(0, lambda: output_text.see("end"))
        threading.Thread(target=execute_commands, daemon=True).start()
    def is_safe_command(self, command):
        dangerous_patterns = [
            r'rm\s+-rf\s+/',
            r'sudo\s+rm',
            r'dd\s+if=',
            r'mkfs\.',
            r'format\s+',
            r'del\s+/[qsf]',
            r'shutdown',
            r'reboot',
            r'halt'
        ]
        for pattern in dangerous_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                return False
        return True
    def send_message(self, event=None):
        message = self.message_entry.get().strip()
        if not message:
            return
        self.add_message(message, is_user=True)
        self.chat_history.append(f"User: {message}")
        self.message_entry.delete(0, tk.END)
        self.send_button.configure(state="disabled")
        self.add_typing_indicator()
        threading.Thread(target=self.get_ai_response, args=(message,), daemon=True).start()
    def add_typing_indicator(self):
        self.typing_frame = ctk.CTkFrame(
            self.chat_frame,
            fg_color="#1C2128",
            corner_radius=18,
            height=50
        )
        self.typing_frame.pack(fill="x", pady=(0, 15), padx=(0, 50), anchor="w")
        typing_label = ctk.CTkLabel(
            self.typing_frame,
            text="AI is thinking...",
            font=ctk.CTkFont(size=12, slant="italic"),
            text_color="#7D8590"
        )
        typing_label.pack(padx=15, pady=15)
    def remove_typing_indicator(self):
        if hasattr(self, 'typing_frame'):
            self.typing_frame.destroy()
    def get_ai_response(self, user_message):
        import time
        time.sleep(1.5)
        response_data = get_ai_response(user_message)
        self.root.after(0, self.remove_typing_indicator)
        self.root.after(0, lambda: self.add_message(response_data["text"], is_user=False))
        if response_data.get("commands"):
            self.root.after(0, lambda: self.add_command_panel(response_data["commands"]))
        self.chat_history.append(f"AI: {response_data['text']}")
    def share_screen(self):
        try:
            screenshot = ImageGrab.grab()
            screenshot_window = ctk.CTkToplevel(self.root)
            screenshot_window.title("Screen Shared")
            screenshot_window.geometry("500x400")
            screenshot_window.attributes("-topmost", True)
            info_frame = ctk.CTkFrame(screenshot_window, fg_color="#1C2128")
            info_frame.pack(fill="both", expand=True, padx=20, pady=20)
            ctk.CTkLabel(
                info_frame,
                text="📱 Screen Captured Successfully!",
                font=ctk.CTkFont(size=18, weight="bold"),
                text_color="#58A6FF"
            ).pack(pady=20)
            ctk.CTkLabel(
                info_frame,
                text="Your screen has been captured and is ready to share.\nIn a real implementation, this would be sent to the AI service.",
                font=ctk.CTkFont(size=14),
                text_color="#E6EDF3",
                justify="center"
            ).pack(pady=10)
            button_frame = ctk.CTkFrame(info_frame, fg_color="transparent")
            button_frame.pack(pady=20)
            ctk.CTkButton(
                button_frame,
                text="Save Screenshot",
                command=lambda: self.save_screenshot(screenshot),
                fg_color="#238636",
                hover_color="#2EA043"
            ).pack(side="left", padx=10)
            ctk.CTkButton(
                button_frame,
                text="Close",
                command=screenshot_window.destroy,
                fg_color="#DA3633",
                hover_color="#F85149"
            ).pack(side="right", padx=10)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to capture screen: {str(e)}")
    def save_screenshot(self, screenshot):
        try:
            desktop = os.path.join(os.path.expanduser("~"), "Desktop")
            filename = f"ai_screenshot_{int(time.time())}.png"
            filepath = os.path.join(desktop, filename)
            screenshot.save(filepath)
            messagebox.showinfo("Success", f"Screenshot saved to Desktop as {filename}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save screenshot: {str(e)}")
    def show_settings(self):
        settings_window = ctk.CTkToplevel(self.root)
        settings_window.title("Settings")
        settings_window.geometry("400x500")
        settings_window.attributes("-topmost", True)
        main_frame = ctk.CTkFrame(settings_window, fg_color="#0D1117")
        main_frame.pack(fill="both", expand=True, padx=0, pady=0)
        title_label = ctk.CTkLabel(
            main_frame,
            text="⚙️ Settings",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="#58A6FF"
        )
        title_label.pack(pady=30)
        settings_frame = ctk.CTkFrame(main_frame, fg_color="#1C2128")
        settings_frame.pack(fill="both", expand=True, padx=30, pady=(0, 30))
        ctk.CTkLabel(
            settings_frame,
            text="Appearance",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=20, pady=(20, 10))
        theme_frame = ctk.CTkFrame(settings_frame, fg_color="transparent")
        theme_frame.pack(fill="x", padx=20, pady=(0, 20))
        ctk.CTkLabel(theme_frame, text="Always on top").pack(side="left")
        topmost_switch = ctk.CTkSwitch(
            theme_frame,
            command=self.toggle_topmost,
            progress_color="#238636"
        )
        topmost_switch.pack(side="right")
        topmost_switch.select()
        ctk.CTkLabel(
            settings_frame,
            text="Chat",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(anchor="w", padx=20, pady=(20, 10))
        ctk.CTkButton(
            settings_frame,
            text="Clear Chat History",
            command=self.clear_chat,
            fg_color="#DA3633",
            hover_color="#F85149"
        ).pack(pady=10)
    def toggle_topmost(self):
        current = self.root.attributes("-topmost")
        self.root.attributes("-topmost", not current)
    def clear_chat(self):
        for widget in self.chat_frame.winfo_children():
            widget.destroy()
        self.chat_history.clear()
        welcome_msg = ctk.CTkFrame(self.chat_frame, fg_color="#1C2128", corner_radius=12)
        welcome_msg.pack(fill="x", pady=(0, 15))
        welcome_label = ctk.CTkLabel(
            welcome_msg,
            text="👋 Hello! I'm your AI assistant. How can I help you today?\nTry asking about 'file commands', 'system info', 'network tools', or 'git commands'.",
            font=ctk.CTkFont(size=14),
            text_color="#E6EDF3",
            wraplength=350,
            justify="left"
        )
        welcome_label.pack(padx=15, pady=15)
    def minimize_to_tray(self):
        self.root.withdraw()
        self.tray_icon = pystray.Icon(
            "AI Assistant",
            create_tray_icon(),
            "AI Assistant",
            menu=pystray.Menu(
                pystray.MenuItem("Show", self.show_window),
                pystray.MenuItem("Quit", self.quit_app)
            )
        )
        threading.Thread(target=self.tray_icon.run, daemon=True).start()
    def show_window(self, icon=None, item=None):
        if icon:
            icon.stop()
        self.root.after(0, self.root.deiconify)
    def quit_app(self, icon=None, item=None):
        if icon:
            icon.stop()
        self.root.destroy()

if __name__ == "__main__":
    import time
    root = ctk.CTk()
    app = ModernAIChat(root)
    root.mainloop()