# pdf_compressor_gui.py

import io
import os
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import fitz  # PyMuPDF (tidak butuh Poppler)
from PIL import Image


class PDFCompressorApp:

  def __init__(self, root):
    self.root = root
    self.root.title("PDF Compressor Pro")
    self.root.geometry("480x420")
    self.root.resizable(False, False)

    self.input_file = ""
    self.output_dir = ""
    self.is_processing = False

    # Preset: (DPI, JPEG Quality)
    self.presets = {
        "high": (90, 30),  # Ukuran terkecil
        "medium": (120, 50),  # Seimbang (Default)
        "low": (150, 75),  # Kualitas teks/gambar tetap tajam
    }

    self._build_ui()

  def _build_ui(self):
    main_frame = ttk.Frame(self.root, padding=20)
    main_frame.pack(fill="both", expand=True)

    # --- 1. Pilih File PDF ---
    file_frame = ttk.LabelFrame(
        main_frame, text="1. File PDF Sumber", padding=10
    )
    file_frame.pack(fill="x", pady=(0, 10))

    self.file_label = ttk.Label(
        file_frame, text="Belum ada file dipilih", foreground="gray"
    )
    self.file_label.pack(side="left", fill="x", expand=True, padx=(0, 10))

    self.btn_select_file = ttk.Button(
        file_frame, text="Pilih PDF...", command=self.select_file
    )
    self.btn_select_file.pack(side="right")

    # --- 2. Folder Simpan ---
    dir_frame = ttk.LabelFrame(
        main_frame, text="2. Folder Penyimpanan", padding=10
    )
    dir_frame.pack(fill="x", pady=(0, 10))

    self.dir_label = ttk.Label(
        dir_frame,
        text="Otomatis sama dengan folder asal",
        foreground="gray",
    )
    self.dir_label.pack(side="left", fill="x", expand=True, padx=(0, 10))

    self.btn_select_dir = ttk.Button(
        dir_frame,
        text="Ubah...",
        command=self.select_output_dir,
        state="disabled",
    )
    self.btn_select_dir.pack(side="right")

    # --- 3. Tingkat Kompresi ---
    quality_frame = ttk.LabelFrame(
        main_frame, text="3. Tingkat Kompresi", padding=10
    )
    quality_frame.pack(fill="x", pady=(0, 15))

    self.quality_var = tk.StringVar(value="medium")

    ttk.Radiobutton(
        quality_frame,
        text="Tinggi — Ukuran paling kecil (cocok untuk arsip/scan)",
        variable=self.quality_var,
        value="high",
    ).pack(anchor="w", pady=2)

    ttk.Radiobutton(
        quality_frame,
        text="Sedang — Seimbang antara ukuran & kejernihan (Disarankan)",
        variable=self.quality_var,
        value="medium",
    ).pack(anchor="w", pady=2)

    ttk.Radiobutton(
        quality_frame,
        text="Rendah — Kualitas tinggi (teks kecil tetap tajam)",
        variable=self.quality_var,
        value="low",
    ).pack(anchor="w", pady=2)

    # --- 4. Tombol Aksi & Progress ---
    self.btn_compress = tk.Button(
        main_frame,
        text="Kompres PDF Sekarang",
        command=self.start_compression,
        bg="#2E7D32",
        fg="white",
        activebackground="#1B5E20",
        activeforeground="white",
        font=("Arial", 11, "bold"),
        relief="flat",
        height=2,
        state="disabled",
        cursor="hand2",
    )
    self.btn_compress.pack(fill="x", pady=(0, 10))

    self.progress = ttk.Progressbar(main_frame, mode="indeterminate")
    self.progress.pack(fill="x", pady=(0, 6))

    # --- 5. Status & Hasil ---
    bottom_frame = ttk.Frame(main_frame)
    bottom_frame.pack(fill="x")

    self.status_label = ttk.Label(
        bottom_frame, text="Silakan pilih file PDF terlebih dahulu."
    )
    self.status_label.pack(side="left", fill="x", expand=True)

    self.btn_open_folder = ttk.Button(
        bottom_frame,
        text="Buka Folder Hasil",
        command=self.open_output_folder,
        state="disabled",
    )
    self.btn_open_folder.pack(side="right")

  def select_file(self):
    if self.is_processing:
      return

    path = filedialog.askopenfilename(
        title="Pilih File PDF", filetypes=[("PDF files", "*.pdf")]
    )
    if not path:
      return

    self.input_file = path
    self.output_dir = os.path.dirname(path)

    size_mb = os.path.getsize(path) / (1024 * 1024)
    short_name = self._truncate_text(os.path.basename(path), 32)
    self.file_label.config(
        text=f"{short_name} ({size_mb:.2f} MB)", foreground="black"
    )

    short_dir = self._truncate_text(self.output_dir, 38)
    self.dir_label.config(text=short_dir, foreground="black")

    self.btn_select_dir.config(state="normal")
    self.btn_compress.config(state="normal")
    self.btn_open_folder.config(state="disabled")
    self.status_label.config(text="Siap dikompres.", foreground="black")

  def select_output_dir(self):
    if self.is_processing:
      return

    chosen_dir = filedialog.askdirectory(
        title="Pilih Folder Simpan", initialdir=self.output_dir
    )
    if chosen_dir:
      self.output_dir = chosen_dir
      self.dir_label.config(text=self._truncate_text(chosen_dir, 38))

  def start_compression(self):
    if not self.input_file or self.is_processing:
      return

    self.is_processing = True
    self._set_controls_state("disabled")
    self.btn_open_folder.config(state="disabled")
    self.progress.start(12)
    self.status_label.config(
        text="Membaca halaman PDF...", foreground="#1565C0"
    )

    dpi, quality = self.presets[self.quality_var.get()]

    worker = threading.Thread(
        target=self._compress_worker, args=(dpi, quality), daemon=True
    )
    worker.start()

  def _compress_worker(self, dpi, quality):
    doc = None
    compressed_pages = []
    buffers = []

    try:
      doc = fitz.open(self.input_file)
      total_pages = len(doc)

      if total_pages == 0:
        raise ValueError("Tidak ada halaman yang terbaca dari file PDF.")

      for idx, page in enumerate(doc, start=1):
        self.root.after(
            0,
            lambda i=idx, t=total_pages: self.status_label.config(
                text=f"Mengompres halaman {i} dari {t}..."
            ),
        )

        pix = page.get_pixmap(dpi=dpi, alpha=False)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=True)
        img.close()
        buf.seek(0)
        buffers.append(buf)
        compressed_pages.append(Image.open(buf))

      self.root.after(
          0,
          lambda: self.status_label.config(text="Menyimpan file PDF baru..."),
      )

      base_name = os.path.splitext(os.path.basename(self.input_file))[0]
      output_path = self._get_unique_output_path(
          self.output_dir, f"{base_name}_compressed.pdf"
      )

      compressed_pages[0].save(
          output_path,
          format="PDF",
          resolution=float(dpi),
          save_all=True,
          append_images=compressed_pages[1:],
      )

      orig_size = os.path.getsize(self.input_file) / (1024 * 1024)
      new_size = os.path.getsize(output_path) / (1024 * 1024)

      self.root.after(
          0, lambda: self._on_success(orig_size, new_size, output_path)
      )

    except Exception as e:
      self.root.after(0, lambda: self._on_error(str(e)))

    finally:
      if doc is not None:
        doc.close()
      for page in compressed_pages:
        page.close()
      for buf in buffers:
        buf.close()

  def _on_success(self, orig_size, new_size, output_path):
    self.progress.stop()
    self.is_processing = False
    self._set_controls_state("normal")
    self.btn_open_folder.config(state="normal")

    if orig_size > 0 and new_size < orig_size:
      saved_pct = ((orig_size - new_size) / orig_size) * 100
      summary = f"Selesai! {orig_size:.2f} MB -> {new_size:.2f} MB (Hemat {saved_pct:.0f}%)"
    else:
      summary = f"Selesai! Ukuran hasil: {new_size:.2f} MB"

    self.status_label.config(text=summary, foreground="#2E7D32")
    messagebox.showinfo(
        "Kompresi Berhasil",
        f"{summary}\n\nFile tersimpan di:\n{output_path}",
    )

  def _on_error(self, err_msg):
    self.progress.stop()
    self.is_processing = False
    self._set_controls_state("normal")
    self.status_label.config(
        text="Gagal memproses PDF.", foreground="#C62828"
    )
    messagebox.showerror("Error", f"Terjadi kesalahan:\n\n{err_msg}")

  def _set_controls_state(self, state):
    self.btn_select_file.config(state=state)
    self.btn_select_dir.config(state=state)
    self.btn_compress.config(state=state)

  def open_output_folder(self):
    if not self.output_dir or not os.path.exists(self.output_dir):
      return
    if sys.platform == "win32":
      os.startfile(self.output_dir)
    elif sys.platform == "darwin":
      subprocess.run(["open", self.output_dir], check=False)
    else:
      subprocess.run(["xdg-open", self.output_dir], check=False)

  @staticmethod
  def _get_unique_output_path(directory, filename):
    base, ext = os.path.splitext(filename)
    candidate = os.path.join(directory, filename)
    counter = 1
    while os.path.exists(candidate):
      candidate = os.path.join(directory, f"{base} ({counter}){ext}")
      counter += 1
    return candidate

  @staticmethod
  def _truncate_text(text, max_len):
    return text if len(text) <= max_len else f"...{text[-(max_len - 3):]}"


if __name__ == "__main__":
  root = tk.Tk()
  app = PDFCompressorApp(root)
  root.mainloop()