import csv
import json
import os
from dotenv import load_dotenv
import sys
import tkinter as tk
from tkinter import ttk
from tkinter import filedialog, messagebox
import requests
import argparse
import time
from tkinter import scrolledtext

# Veracross API required fields for creating staff and faculty (update as needed)
REQUIRED_HEADERS = [
    "name_prefix",
    "name_suffix",
    "last_name",
    "household_id",
    "gender",
    "pronouns",
    "employee_roles",
    "full_time_percentage",
    "employee_code",
    "campus",
    "primary_department",
    "faculty_type"
]

load_dotenv() # Load environment variables from .env file
API_TOKEN_URL = os.getenv("VERACROSS_TOKEN_URL", "https://api.veracross.com/oauth/token")
API_CLIENT_ID = os.getenv("VERACROSS_CLIENT_ID")
API_CLIENT_SECRET = os.getenv("VERACROSS_CLIENT_SECRET")
API_SCHOOL_ROUTE = os.getenv("VERACROSS_SCHOOL_ROUTE")
API_CREATE_URL = f"https://api.veracross.com/{API_SCHOOL_ROUTE}/v3/staff_faculty"


# --- GUI Implementation ---
class StaffFacultyUploaderGUI:
    def __init__(self, master):
        self.master = master
        # Menu bar
        menubar = tk.Menu(self.master)
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Input file...", command=self.pick_input_file)
        file_menu.add_command(label="Output file...", command=self.pick_output_file)
        file_menu.add_separator()
        file_menu.add_command(label="Quit", command=self.master.quit)
        menubar.add_cascade(label="File", menu=file_menu)
        # Edit menu
        edit_menu = tk.Menu(menubar, tearoff=0)
        edit_menu.add_command(label="Preferences", command=self.open_env_editor)
        menubar.add_cascade(label="Edit", menu=edit_menu)
        self.master.config(menu=menubar)

        master.title("Staff/Faculty Uploader")
        master.geometry("600x480")
        # macOS: use system font and scaling
        try:
            master.tk.call('tk', 'scaling', 2.0)
        except Exception:
            pass
        style = ttk.Style(master)
        style.theme_use('aqua' if 'aqua' in style.theme_names() else 'clam')
        # Input file selection
        self.input_label = ttk.Label(master, text="Input CSV File:")
        self.input_label.grid(row=0, column=0, sticky="w", padx=(12,5), pady=5)
        self.input_entry = ttk.Entry(master, width=40)
        self.input_entry.grid(row=0, column=1, sticky="w", padx=5, pady=5)
        self.input_button = ttk.Button(master, text="Browse", command=self.pick_input_file)
        self.input_button.grid(row=0, column=2, sticky="w", padx=5, pady=5)
        # Output file display and browse
        self.output_label = ttk.Label(master, text="Output CSV File:")
        self.output_label.grid(row=1, column=0, sticky="w", padx=(12,5), pady=5)
        self.output_entry = ttk.Entry(master, width=40)
        self.output_entry.grid(row=1, column=1, sticky="w", padx=5, pady=5)
        self.output_button = ttk.Button(master, text="Browse", command=self.pick_output_file)
        self.output_button.grid(row=1, column=2, sticky="w", padx=5, pady=5)
        # Go button
        self.go_button = ttk.Button(master, text="Go", command=self.run_upload, state="disabled")
        self.go_button.grid(row=2, column=0, sticky="w", padx=5, pady=10)
        # Edit .env button
        self.env_button = ttk.Button(master, text="Edit .env Variables", command=self.open_env_editor)
        self.env_button.grid(row=2, column=1, sticky="w", padx=5, pady=10)
        # Status/debug area
        self.status_text = scrolledtext.ScrolledText(master, height=12, width=60, state="normal", font="Menlo 10")
        self.status_text.grid(row=3, column=0, columnspan=3, sticky="w", padx=5, pady=5)
        self.status_text.insert(tk.END, "Ready.\n")
        # macOS: use menu bar for Quit
        master.createcommand('tk::mac::Quit', master.quit)


    def write_person_ids_gui(self, output_path, headers, original_rows, results):
        updated_rows = []
        for row, result in zip(original_rows, results):
            if result.get("success") and result.get("person_id"):
                row["person_id"] = result["person_id"]
            updated_rows.append(row)
        try:
            with open(output_path, "w", newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=headers)
                writer.writeheader()
                writer.writerows(updated_rows)
            self.log(f"Results written to {output_path}")
        except Exception as e:
            self.log(f"Error writing output file: {e}")

    def show_airplane_animation(self):
        anim_win = tk.Toplevel(self.master)
        anim_win.title("Uploading to Veracross")
        anim_win.geometry("500x200")
        canvas = tk.Canvas(anim_win, width=500, height=200, bg="white")
        canvas.pack()
        # Draw computer
        canvas.create_rectangle(30, 120, 90, 170, fill="#b0b0b0", outline="black")
        canvas.create_rectangle(45, 130, 75, 160, fill="#e0e0e0", outline="black")
        canvas.create_text(60, 180, text="Computer", font=("Arial", 10))
        # Draw cloud
        canvas.create_oval(400, 60, 470, 130, fill="#e0f7fa", outline="#90caf9")
        canvas.create_oval(430, 40, 490, 110, fill="#e0f7fa", outline="#90caf9")
        canvas.create_oval(420, 90, 480, 150, fill="#e0f7fa", outline="#90caf9")
        canvas.create_text(445, 100, text="Veracross", font=("Arial", 10, "bold"))
        # Draw paper airplane (triangle)
        airplane = canvas.create_polygon(100, 140, 120, 130, 110, 150, fill="#90caf9", outline="black")
        # Animation: move airplane from computer to cloud
        for dx in range(0, 300, 10):
            canvas.move(airplane, 10, -2)
            anim_win.update()
            anim_win.after(20)
        anim_win.after(500, anim_win.destroy)

    def open_env_editor(self):
        import datetime
        env_window = tk.Toplevel(self.master)
        env_window.title("Edit .env Variables")
        env_window.geometry("500x370")

        # Read .env file
        env_path = os.path.join(os.path.dirname(__file__), ".env")
        env_vars = {}
        try:
            with open(env_path, "r") as f:
                for line in f:
                    if "=" in line and not line.strip().startswith("#"):
                        k, v = line.strip().split("=", 1)
                        env_vars[k] = v
        except Exception as e:
            tk.Label(env_window, text=f"Error reading .env: {e}").pack()
            return

        self.env_entries = {}
        row = 0
        for k in env_vars:
            tk.Label(env_window, text=k).grid(row=row, column=0, sticky="e", padx=5, pady=5)
            entry = tk.Entry(env_window, width=50)
            entry.insert(0, env_vars[k])
            entry.grid(row=row, column=1, padx=5, pady=5)
            self.env_entries[k] = entry
            row += 1

        # Show human-readable token expiration if available
        exp = env_vars.get("VERACROSS_TOKEN_EXPIRES_AT")
        if exp:
            try:
                if exp.isdigit():
                    dt = datetime.datetime.fromtimestamp(int(exp))
                else:
                    dt = datetime.datetime.fromisoformat(exp)
                readable = dt.strftime("%Y-%m-%d %H:%M:%S")
            except Exception:
                readable = exp
            tk.Label(env_window, text=f"Token expires: {readable}", fg="blue").grid(row=row, column=0, columnspan=2, pady=(5,0))
            row += 1

        def save_env():
            try:
                with open(env_path, "w") as f:
                    for k, entry in self.env_entries.items():
                        f.write(f"{k}={entry.get()}\n")
                tk.Label(env_window, text="Saved!").grid(row=row+1, column=0, columnspan=2)
            except Exception as e:
                tk.Label(env_window, text=f"Error saving: {e}").grid(row=row+1, column=0, columnspan=2)

        save_btn = tk.Button(env_window, text="Save", command=save_env)
        save_btn.grid(row=row, column=1, pady=10)

    def pick_input_file(self):
        file_path = filedialog.askopenfilename(title="Select Staff/Faculty CSV", filetypes=[("CSV Files", "*.csv")])
        if file_path:
            self.input_entry.delete(0, tk.END)
            self.input_entry.insert(0, file_path)
        self.update_go_button_state()

    def pick_output_file(self):
        file_path = filedialog.asksaveasfilename(
            title="Select Output CSV File",
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")]
        )
        if file_path:
            self.output_entry.config(state="normal")
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, file_path)
            self.output_entry.config(state="readonly")
        self.update_go_button_state()

    def update_go_button_state(self):
        input_path = self.input_entry.get().strip()
        output_path = self.output_entry.get().strip()
        if input_path and output_path:
            self.go_button.config(state="normal")
        else:
            self.go_button.config(state="disabled")

    def log(self, msg):
        self.status_text.insert(tk.END, msg + "\n")
        self.status_text.see(tk.END)

    def run_upload(self):
        csv_path = self.input_entry.get().strip()
        output_path = self.output_entry.get().strip()
        if not csv_path:
            self.log("No input file selected.")
            return
        if not output_path:
            self.log("No output file selected. Please select an output file.")
            self.go_button.config(state="disabled")
            return
        self.log(f"Processing file: {csv_path}")
        try:
            headers, rows = read_csv_rows(csv_path)
        except Exception as e:
            self.log(f"Error reading CSV: {e}")
            return
        if not rows:
            self.log("No new staff/faculty to create.")
            return
        try:
            token = get_token()
        except Exception as e:
            self.log(f"Failed to get API token: {e}")
            return
        results = []
        for idx, row in enumerate(rows):
            payload = build_payload(row)
            self.log(f"Uploading row {idx+1}: {json.dumps(payload, indent=2)}")
            # self.show_airplane_animation()
            resp = post_staff_faculty(payload, token)
            try:
                resp.raise_for_status()
                data = resp.json()
                person_id = data.get("person_id") or data.get("data", {}).get("person_id")
                results.append({"success": True, "person_id": person_id, "row": idx})
                self.log(f"Success: person_id={person_id}")
            except Exception as e:
                results.append({"success": False, "error": str(e), "row": idx})
                self.log(f"Failed: {e}")
        self.write_person_ids_gui(output_path, headers, rows, results)
        success_count = sum(1 for r in results if r["success"])
        fail_count = len(results) - success_count
        summary = f"Staff/Faculty Upload Complete! Success: {success_count} Failed: {fail_count}"
        if fail_count:
            summary += "\nFailed rows: " + ", ".join(str(r["row"]+2) for r in results if not r["success"])
        self.log(summary)

    def open_env_editor(self):
        env_window = tk.Toplevel(self.master)
        env_window.title("Edit .env Variables")
        env_window.geometry("800x350")

        # Read .env file
        env_path = os.path.join(os.path.dirname(__file__), ".env")
        env_vars = {}
        try:
            with open(env_path, "r") as f:
                for line in f:
                    if "=" in line and not line.strip().startswith("#"):
                        k, v = line.strip().split("=", 1)
                        env_vars[k] = v
        except Exception as e:
            tk.Label(env_window, text=f"Error reading .env: {e}").pack()
            return

        self.env_entries = {}
        row = 0
        for k in env_vars:
            tk.Label(env_window, text=k).grid(row=row, column=0, sticky="e", padx=5, pady=5)
            entry = tk.Entry(env_window, width=50)
            entry.insert(0, env_vars[k])
            entry.grid(row=row, column=1, padx=5, pady=5)
            self.env_entries[k] = entry
            row += 1

        def save_env():
            try:
                with open(env_path, "w") as f:
                    for k, entry in self.env_entries.items():
                        f.write(f"{k}={entry.get()}\n")
                tk.Label(env_window, text="Saved!").grid(row=row+1, column=0, columnspan=2)
            except Exception as e:
                tk.Label(env_window, text=f"Error saving: {e}").grid(row=row+1, column=0, columnspan=2)

        save_btn = tk.Button(env_window, text="Save", command=save_env)
        save_btn.grid(row=row, column=1, pady=10)


    def pick_input_file(self):
        file_path = filedialog.askopenfilename(title="Select Staff/Faculty CSV", filetypes=[("CSV Files", "*.csv")])
        if file_path:
            self.input_entry.delete(0, tk.END)
            self.input_entry.insert(0, file_path)
        self.update_go_button_state()

    def pick_output_file(self):
        file_path = filedialog.asksaveasfilename(
            title="Select Output CSV File",
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")]
        )
        if file_path:
            self.output_entry.config(state="normal")
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, file_path)
            self.output_entry.config(state="readonly")
        self.update_go_button_state()
    def update_go_button_state(self):
        input_path = self.input_entry.get().strip()
        output_path = self.output_entry.get().strip()
        if input_path and output_path:
            self.go_button.config(state="normal")
        else:
            self.go_button.config(state="disabled")


    def log(self, msg):
        self.status_text.insert(tk.END, msg + "\n")
        self.status_text.see(tk.END)

    def run_upload(self):
        csv_path = self.input_entry.get().strip()
        output_path = self.output_entry.get().strip()
        if not csv_path:
            self.log("No input file selected.")
            return
        if not output_path:
            self.log("No output file selected. Please select an output file.")
            self.go_button.config(state="disabled")
            return
        self.log(f"Processing file: {csv_path}")
        try:
            headers, rows = read_csv_rows(csv_path)
        except Exception as e:
            self.log(f"Error reading CSV: {e}")
            return
        if not rows:
            self.log("No new staff/faculty to create.")
            return
        try:
            token = get_token()
        except Exception as e:
            self.log(f"Failed to get API token: {e}")
            return
        results = []
        for idx, row in enumerate(rows):
            payload = build_payload(row)
            self.log(f"Uploading row {idx+1}: {json.dumps(payload, indent=2)}")
            self.show_airplane_animation()
            resp = post_staff_faculty(payload, token)
            try:
                resp.raise_for_status()
                data = resp.json()
                person_id = data.get("person_id") or data.get("data", {}).get("person_id")
                results.append({"success": True, "person_id": person_id, "row": idx})
                self.log(f"Success: person_id={person_id}")
            except Exception as e:
                results.append({"success": False, "error": str(e), "row": idx})
                self.log(f"Failed: {e}")
        self.write_person_ids_gui(output_path, headers, rows, results)
        success_count = sum(1 for r in results if r["success"])
        fail_count = len(results) - success_count
        summary = f"Staff/Faculty Upload Complete! Success: {success_count} Failed: {fail_count}"
        if fail_count:
            summary += "\nFailed rows: " + ", ".join(str(r["row"]+2) for r in results if not r["success"])
        self.log(summary)

def verify_headers(headers):
    """
    Checks if all required headers are present in the provided list.

    Args:
        headers (list): List of header strings from the CSV file.

    Returns:
        list: List of missing required headers.
    """
    print(f"[DEBUG] Verifying headers: {headers}")
    normalized_headers = [h.strip().lower() for h in headers]
    print(f"[DEBUG] Normalized headers: {normalized_headers}")
    missing = [h for h in REQUIRED_HEADERS if h.lower() not in normalized_headers]
    if missing:
        print(f"[DEBUG] Missing required headers: {missing}")
    else:
        print("[DEBUG] All required headers present.")
    return missing

def read_csv_rows(path):
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames
        print(f"[DEBUG] CSV headers: {headers}")
        missing = verify_headers(headers)
        if missing:
            messagebox.showerror("Header Error", f"Missing required headers: {', '.join(missing)}")
            sys.exit(1)
        rows = [row for row in reader if not row.get("person_id")]
    return headers, rows

def get_token():
    token = os.getenv("VERACROSS_API_TOKEN")
    expires_at = os.getenv("VERACROSS_API_TOKEN_EXPIRES_AT")
    now = int(time.time())
    # Use token if not expired and present
    if token and expires_at and now < int(expires_at):
        return token

    data = {
        "grant_type": "client_credentials",
        "client_id": API_CLIENT_ID,
        "client_secret": API_CLIENT_SECRET,
        "scope": "staff_faculty:create"
    }
    headers = {
        "Content-Type": "application/x-www-form-urlencoded"
    }
    resp = requests.post(API_TOKEN_URL, data=data, headers=headers)
    resp.raise_for_status()
    resp_json = resp.json()
    access_token = f"Bearer {resp_json['access_token']}"
    expires_in = resp_json.get("expires_in", 3600)
    expires_at = str(int(time.time()) + int(expires_in))

    # Store token and expiration in .env file
    dotenv_path = os.path.join(os.path.dirname(__file__), ".env")
    with open(dotenv_path, "a") as f:
        f.write(f"\nVERACROSS_API_TOKEN={access_token}\nVERACROSS_API_TOKEN_EXPIRES_AT={expires_at}\n")

    return access_token

def build_payload(row):
    # Start with required fields
    payload = {field: row.get(field) for field in REQUIRED_HEADERS}
    # Add any additional fields present in the CSV row
    for key, value in row.items():
        if key not in payload and value not in (None, "", " "):
            payload[key] = value
    return {"data": payload}

def post_staff_faculty(payload, token):
    headers = {
        "X-API-Revision": "",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Authorization": token
    }
    print(f"[DEBUG] Posting to {API_CREATE_URL}")
    print(f"[DEBUG] Payload: {json.dumps(payload, indent=2)}")
    try:
        resp = requests.post(API_CREATE_URL, json=payload, headers=headers, timeout=30)
        print(f"[DEBUG] Response Status: {resp.status_code}")
        print(f"[DEBUG] Response Body: {resp.text}")
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"[ERROR] Failed to post staff/faculty: {e}")
    return resp

def write_person_ids(csv_path, headers, original_rows, results):
    # Read all existing rows from the CSV
    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        all_rows = list(reader)

    # Map original_rows to their indices in all_rows (excluding those with person_id)
    updated_rows = []
    orig_idx = 0
    for row in all_rows:
        if not row.get("person_id") and orig_idx < len(results):
            result = results[orig_idx]
            if result.get("success") and result.get("person_id"):
                row["person_id"] = result["person_id"]
            orig_idx += 1
        updated_rows.append(row)

    # Prompt for output file path
    root = tk.Tk()
    root.withdraw()
    output_path = filedialog.asksaveasfilename(
        title="Save Updated CSV",
        initialfile="staff_faculty_updated.csv",
        defaultextension=".csv",
        filetypes=[("CSV Files", "*.csv")]
    )
    if not output_path:
        messagebox.showinfo("No Output File", "No output file selected. Results not saved.")
        return

    # Write to the selected output file
    with open(output_path, "w", newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(updated_rows)
    messagebox.showinfo("File Saved", f"Results written to {output_path}")

def main():

    parser = argparse.ArgumentParser(description="Staff/Faculty Upload Tool")
    parser.add_argument("--test", action="store_true", help="Test run mode: print payloads, do not upload")
    parser.add_argument("--gui", action="store_true", help="Launch GUI mode")
    args = parser.parse_args()

    if args.gui:
        root = tk.Tk()
        app = StaffFacultyUploaderGUI(root)
        root.mainloop()
        return


    # CLI mode (default)
    root = tk.Tk()
    root.withdraw()
    csv_path = filedialog.askopenfilename(title="Select Staff/Faculty CSV", filetypes=[("CSV Files", "*.csv")])
    if not csv_path:
        print("No file selected.")
        return

    headers, rows = read_csv_rows(csv_path)
    if not rows:
        messagebox.showinfo("No New Records", "No new staff/faculty to create.")
        return

    if args.test:
        print("[TEST MODE] Printing payloads to be uploaded:")
        print(f"Client secret:{API_CLIENT_SECRET}")
        for idx, row in enumerate(rows):
            payload = build_payload(row)
            print(f"Row {idx+1}:")
            print(json.dumps(payload, indent=2))
        print(f"Total records to upload: {len(rows)}")
        messagebox.showinfo("Test Run", f"Test run complete. {len(rows)} records would be uploaded.")
        return

    try:
        token = get_token()
    except Exception as e:
        messagebox.showerror("Token Error", f"Failed to get API token: {e}")
        return

    results = []
    for idx, row in enumerate(rows):
        payload = build_payload(row)
        resp = post_staff_faculty(payload, token)
        try:
            resp.raise_for_status()
            data = resp.json()
            person_id = data.get("person_id") or data.get("data", {}).get("person_id")
            results.append({"success": True, "person_id": person_id, "row": idx})
        except Exception as e:
            results.append({"success": False, "error": str(e), "row": idx})

    write_person_ids(csv_path, headers, rows, results)

    # Summary
    success_count = sum(1 for r in results if r["success"])
    fail_count = len(results) - success_count
    summary = f"Staff/Faculty Upload Complete!\n\nSuccess: {success_count}\nFailed: {fail_count}"
    if fail_count:
        summary += "\n\nFailed rows:\n" + "\n".join(str(r["row"]+2) for r in results if not r["success"])
    messagebox.showinfo("Summary", summary)

if __name__ == "__main__":
    main()