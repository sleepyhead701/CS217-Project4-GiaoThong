"""Trình chạy Windows. Key chỉ tồn tại trong bộ nhớ của tiến trình."""
import sys
import traceback
import gemini_queue


def masked_key(prompt):
    import tkinter as tk
    from tkinter import ttk
    root = tk.Tk()
    root.title("CS217 · Gemini Free Tier")
    root.resizable(False, False)
    frame = ttk.Frame(root, padding=22)
    frame.pack()
    ttk.Label(frame, text="Nhập Gemini API key của project Free Tier", font=("Segoe UI", 12, "bold")).pack(anchor="w")
    ttk.Label(frame, text="Dán bằng Ctrl+V. Key được che và không lưu vào tệp.").pack(anchor="w", pady=(5, 12))
    entry = ttk.Entry(frame, width=54, show="●")
    entry.pack(fill="x")
    status = ttk.Label(frame, text="Chưa nhập key")
    status.pack(anchor="w", pady=6)
    result = []
    def validate(event=None):
        key = entry.get().strip()
        ok = len(key) >= 24 and key.isascii() and key.isprintable() and " " not in key
        status.config(text=f"Đã nhập {len(key)} ký tự" if ok else "Hãy dán một key đầy đủ.")
        return ok
    def submit(event=None):
        if validate():
            result.append(entry.get().strip())
            entry.delete(0, "end")
            root.destroy()
    def paste():
        entry.delete(0, "end")
        entry.event_generate("<<Paste>>")
        validate()
    entry.bind("<KeyRelease>", validate)
    root.bind("<Return>", submit)
    ttk.Button(frame, text="Dán key", command=paste).pack(side="left")
    ttk.Button(frame, text="Tiếp tục benchmark", command=submit).pack(side="right")
    root.after(100, entry.focus_force)
    root.mainloop()
    return result[0] if result else ""


if __name__ == "__main__":
    try:
        from benchmark import main
        gemini_queue.getpass = masked_key
        sys.argv.insert(1, "--gemini-free")
        main()
    except SystemExit as exc:
        if exc.code:
            print("Tiến trình kết thúc với mã", exc.code)
    except Exception as exc:
        print("Lỗi:", type(exc).__name__)
        traceback.print_tb(exc.__traceback__)
    finally:
        input("Nhấn Enter để đóng cửa sổ.")
