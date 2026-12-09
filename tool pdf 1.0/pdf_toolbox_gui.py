# pdf_toolbox_gui.py

import io
import os
import re
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import fitz  # PyMuPDF
from PIL import Image, ImageOps


class PDFToolboxApp:

  def __init__(self, root):
    self.root = root
    self.root.title("PDF & JPG Toolbox Pro")
    self.root.geometry("540x520")
    self.root.resizable(False, False)

    self.is_processing = False

    # State Tab 1: Kompres PDF
    self.pdf_input_file = ""
    self.pdf_output_dir = ""
    self.pdf_presets = {
        "high": (90, 30),  # Ukuran terkecil
        "medium": (120, 50),  # Seimbang
        "low": (150, 75),  # Kualitas tajam
    }

    # State Tab 2: JPG ke PDF
    self.image_files = []
    self.img_output_dir = ""

    self._build_ui()

  def _build_ui(self):
    main_frame = ttk.Frame(self.root, padding=15)
    main_frame.pack(fill="both", expand=True)

    self.notebook = ttk.Notebook(main_frame)
    self.notebook.pack(fill="both", expand=True)

    self.tab_compress = ttk.Frame(self.notebook, padding=12)
    self.tab_jpg2pdf = ttk.Frame(self.notebook, padding=12)

    self.notebook.add(self.tab_compress, text="  1. Kompres PDF  ")
    self.notebook.add(self.tab_jpg2pdf, text="  2. JPG ke PDF  ")

    self._build_compress_tab()
    self._build_jpg2pdf_tab()

  # =========================================================================
  # TAB 1: KOMPRES PDF
  # =========================================================================
  def _build_compress_tab(self):
    file_frame = ttk.LabelFrame(
        self.tab_compress, text="File PDF Sumber", padding=10
    )
    file_frame.pack(fill="x", pady=(0, 10))

    self.pdf_file_label = ttk.Label(
        file_frame, text="Belum ada file dipilih", foreground="gray"
    )
    self.pdf_file_label.pack(side="left", fill="x", expand=True, padx=(0, 10))

    self.btn_pdf_select = ttk.Button(
        file_frame, text="Pilih PDF...", command=self.select_pdf_file
    )
    self.btn_pdf_select.pack(side="right")

    dir_frame = ttk.LabelFrame(
        self.tab_compress, text="Folder Penyimpanan", padding=10
    )
    dir_frame.pack(fill="x", pady=(0, 10))

    self.pdf_dir_label = ttk.Label(
        dir_frame, text="Otomatis sama dengan folder asal", foreground="gray"
    )
    self.pdf_dir_label.pack(side="left", fill="x", expand=True, padx=(0, 10))

    self.btn_pdf_dir = ttk.Button(
        dir_frame,
        text="Ubah...",
        command=self.select_pdf_output_dir,
        state="disabled",
    )
    self.btn_pdf_dir.pack(side="right")

    quality_frame = ttk.LabelFrame(
        self.tab_compress, text="Tingkat Kompresi", padding=10
    )
    quality_frame.pack(fill="x", pady=(0, 15))

    self.pdf_quality_var = tk.StringVar(value="medium")

    ttk.Radiobutton(
        quality_frame,
        text="Tinggi — Ukuran paling kecil (cocok untuk arsip/scan)",
        variable=self.pdf_quality_var,
        value="high",
    ).pack(anchor="w", pady=2)

    ttk.Radiobutton(
        quality_frame,
        text="Sedang — Seimbang antara ukuran & kejernihan (Disarankan)",
        variable=self.pdf_quality_var,
        value="medium",
    ).pack(anchor="w", pady=2)

    ttk.Radiobutton(
        quality_frame,
        text="Rendah — Kualitas tinggi (teks kecil tetap tajam)",
        variable=self.pdf_quality_var,
        value="low",
    ).pack(anchor="w", pady=2)

    self.btn_pdf_run = tk.Button(
        self.tab_compress,
        text="Kompres PDF Sekarang",
        command=self.start_pdf_compression,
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
    self.btn_pdf_run.pack(fill="x", pady=(0, 10))

    self.pdf_progress = ttk.Progressbar(self.tab_compress, mode="indeterminate")
    self.pdf_progress.pack(fill="x", pady=(0, 8))

    bottom = ttk.Frame(self.tab_compress)
    bottom.pack(fill="x")

    self.pdf_status_label = ttk.Label(
        bottom, text="Silakan pilih file PDF terlebih dahulu."
    )
    self.pdf_status_label.pack(side="left", fill="x", expand=True)

    self.btn_pdf_open_dir = ttk.Button(
        bottom,
        text="Buka Folder Hasil",
        command=lambda: self.open_folder(self.pdf_output_dir),
        state="disabled",
    )
    self.btn_pdf_open_dir.pack(side="right")

  def select_pdf_file(self):
    if self.is_processing:
      return

    path = filedialog.askopenfilename(
        title="Pilih File PDF", filetypes=[("PDF files", "*.pdf")]
    )
    if not path:
      return

    self.pdf_input_file = path
    self.pdf_output_dir = os.path.dirname(path)

    size_mb = os.path.getsize(path) / (1024 * 1024)
    short_name = self._truncate_text(os.path.basename(path), 36)
    self.pdf_file_label.config(
        text=f"{short_name} ({size_mb:.2f} MB)", foreground="black"
    )
    self.pdf_dir_label.config(
        text=self._truncate_text(self.pdf_output_dir, 42), foreground="black"
    )

    self.btn_pdf_dir.config(state="normal")
    self.btn_pdf_run.config(state="normal")
    self.btn_pdf_open_dir.config(state="disabled")
    self.pdf_status_label.config(text="Siap dikompres.", foreground="black")

  def select_pdf_output_dir(self):
    if self.is_processing:
      return
    chosen = filedialog.askdirectory(
        title="Pilih Folder Simpan", initialdir=self.pdf_output_dir
    )
    if chosen:
      self.pdf_output_dir = chosen
      self.pdf_dir_label.config(text=self._truncate_text(chosen, 42))

  def start_pdf_compression(self):
    if not self.pdf_input_file or self.is_processing:
      return

    self._set_busy(True)
    self.btn_pdf_open_dir.config(state="disabled")
    self.pdf_progress.start(12)
    self.pdf_status_label.config(
        text="Membaca halaman PDF...", foreground="#1565C0"
    )

    dpi, quality = self.pdf_presets[self.pdf_quality_var.get()]
    threading.Thread(
        target=self._compress_pdf_worker, args=(dpi, quality), daemon=True
    ).start()

  def _compress_pdf_worker(self, dpi, quality):
    doc = None
    compressed_pages = []
    buffers = []

    try:
      doc = fitz.open(self.pdf_input_file)
      total_pages = len(doc)
      if total_pages == 0:
        raise ValueError("Tidak ada halaman yang terbaca dari file PDF.")

      for idx, page in enumerate(doc, start=1):
        self.root.after(
            0,
            lambda i=idx, t=total_pages: self.pdf_status_label.config(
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
          lambda: self.pdf_status_label.config(text="Menyimpan file PDF..."),
      )

      base_name = os.path.splitext(os.path.basename(self.pdf_input_file))[0]
      output_path = self._get_unique_output_path(
          self.pdf_output_dir, f"{base_name}_compressed.pdf"
      )

      compressed_pages[0].save(
          output_path,
          format="PDF",
          resolution=float(dpi),
          save_all=True,
          append_images=compressed_pages[1:],
      )

      orig_size = os.path.getsize(self.pdf_input_file) / (1024 * 1024)
      new_size = os.path.getsize(output_path) / (1024 * 1024)

      if orig_size > 0 and new_size < orig_size:
        saved_pct = ((orig_size - new_size) / orig_size) * 100
        summary = f"Selesai! {orig_size:.2f} MB -> {new_size:.2f} MB (Hemat {saved_pct:.0f}%)"
      else:
        summary = f"Selesai! Ukuran hasil: {new_size:.2f} MB"

      self.root.after(
          0, lambda: self._on_pdf_success(summary, output_path)
      )

    except Exception as e:
      self.root.after(0, lambda: self._on_pdf_error(str(e)))

    finally:
      if doc is not None:
        doc.close()
      for page in compressed_pages:
        page.close()
      for buf in buffers:
        buf.close()

  def _on_pdf_success(self, summary, output_path):
    self.pdf_progress.stop()
    self._set_busy(False)
    self.btn_pdf_open_dir.config(state="normal")
    self.pdf_status_label.config(text=summary, foreground="#2E7D32")
    messagebox.showinfo(
        "Kompresi Berhasil",
        f"{summary}\n\nFile tersimpan di:\n{output_path}",
    )

  def _on_pdf_error(self, err_msg):
    self.pdf_progress.stop()
    self._set_busy(False)
    self.pdf_status_label.config(
        text="Gagal memproses PDF.", foreground="#C62828"
    )
    messagebox.showerror("Error", f"Terjadi kesalahan:\n\n{err_msg}")

  # =========================================================================
  # TAB 2: JPG KE PDF (BANYAK GAMBAR -> SATU PDF)
  # =========================================================================
  def _build_jpg2pdf_tab(self):
    top_btns = ttk.Frame(self.tab_jpg2pdf)
    top_btns.pack(fill="x", pady=(0, 8))

    self.btn_img_add_files = ttk.Button(
        top_btns,
        text="+ Pilih Gambar (JPG/PNG)...",
        command=self.add_image_files,
    )
    self.btn_img_add_files.pack(side="left", padx=(0, 6))

    self.btn_img_add_folder = ttk.Button(
        top_btns,
        text="+ Pilih Satu Folder...",
        command=self.add_image_folder,
    )
    self.btn_img_add_folder.pack(side="left")

    self.img_count_label = ttk.Label(
        top_btns, text="0 gambar", foreground="gray"
    )
    self.img_count_label.pack(side="right")

    list_container = ttk.LabelFrame(
        self.tab_jpg2pdf,
        text="Daftar Gambar (Urutan dari atas ke bawah menjadi halaman PDF)",
        padding=8,
    )
    list_container.pack(fill="both", expand=True, pady=(0, 8))

    list_frame = ttk.Frame(list_container)
    list_frame.pack(side="left", fill="both", expand=True)

    scrollbar = ttk.Scrollbar(list_frame, orient="vertical")
    self.img_listbox = tk.Listbox(
        list_frame,
        height=7,
        selectmode="extended",
        yscrollcommand=scrollbar.set,
        font=("Arial", 9),
    )
    scrollbar.config(command=self.img_listbox.yview)

    self.img_listbox.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    order_btns = ttk.Frame(list_container)
    order_btns.pack(side="right", fill="y", padx=(8, 0))

    self.btn_img_up = ttk.Button(
        order_btns, text="Naik ↑", width=9, command=lambda: self.move_image(-1)
    )
    self.btn_img_up.pack(pady=(0, 4))

    self.btn_img_down = ttk.Button(
        order_btns, text="Turun ↓", width=9, command=lambda: self.move_image(1)
    )
    self.btn_img_down.pack(pady=(0, 4))

    self.btn_img_remove = ttk.Button(
        order_btns, text="Hapus", width=9, command=self.remove_selected_images
    )
    self.btn_img_remove.pack(pady=(0, 4))

    self.btn_img_clear = ttk.Button(
        order_btns, text="Kosongkan", width=9, command=self.clear_images
    )
    self.btn_img_clear.pack()

    opt_frame = ttk.LabelFrame(
        self.tab_jpg2pdf, text="Pengaturan Output PDF", padding=8
    )
    opt_frame.pack(fill="x", pady=(0, 10))

    quality_row = ttk.Frame(opt_frame)
    quality_row.pack(fill="x", pady=(0, 6))

    ttk.Label(quality_row, text="Kualitas:").pack(side="left", padx=(0, 8))
    # Default diatur ke "original" agar 100% setajam foto asli
    self.img_quality_var = tk.StringVar(value="original")

    ttk.Radiobutton(
        quality_row,
        text="Asli (100% Tajam)",
        variable=self.img_quality_var,
        value="original",
    ).pack(side="left", padx=(0, 10))

    ttk.Radiobutton(
        quality_row,
        text="Sedang (Ringan)",
        variable=self.img_quality_var,
        value="medium",
    ).pack(side="left", padx=(0, 10))

    ttk.Radiobutton(
        quality_row,
        text="Kecil (Hemat kuota)",
        variable=self.img_quality_var,
        value="compact",
    ).pack(side="left")

    dir_row = ttk.Frame(opt_frame)
    dir_row.pack(fill="x")

    ttk.Label(dir_row, text="Simpan di:").pack(side="left", padx=(0, 6))
    self.img_dir_label = ttk.Label(
        dir_row, text="Otomatis sama dengan folder gambar", foreground="gray"
    )
    self.img_dir_label.pack(side="left", fill="x", expand=True, padx=(0, 8))

    self.btn_img_dir = ttk.Button(
        dir_row, text="Ubah...", command=self.select_img_output_dir
    )
    self.btn_img_dir.pack(side="right")

    self.btn_img_run = tk.Button(
        self.tab_jpg2pdf,
        text="Gabungkan ke Satu File PDF",
        command=self.start_jpg_to_pdf,
        bg="#1565C0",
        fg="white",
        activebackground="#0D47A1",
        activeforeground="white",
        font=("Arial", 11, "bold"),
        relief="flat",
        height=2,
        state="disabled",
        cursor="hand2",
    )
    self.btn_img_run.pack(fill="x", pady=(0, 8))

    self.img_progress = ttk.Progressbar(self.tab_jpg2pdf, mode="indeterminate")
    self.img_progress.pack(fill="x", pady=(0, 6))

    bottom = ttk.Frame(self.tab_jpg2pdf)
    bottom.pack(fill="x")

    self.img_status_label = ttk.Label(
        bottom, text="Pilih beberapa gambar JPG/PNG untuk digabung."
    )
    self.img_status_label.pack(side="left", fill="x", expand=True)

    self.btn_img_open_dir = ttk.Button(
        bottom,
        text="Buka Folder Hasil",
        command=lambda: self.open_folder(self.img_output_dir),
        state="disabled",
    )
    self.btn_img_open_dir.pack(side="right")

  def add_image_files(self):
    if self.is_processing:
      return

    paths = filedialog.askopenfilenames(
        title="Pilih Satu atau Banyak Gambar",
        filetypes=[
            ("File Gambar", "*.jpg *.jpeg *.png *.webp *.bmp"),
            ("JPEG files", "*.jpg *.jpeg"),
            ("Semua file", "*.*"),
        ],
    )
    if not paths:
      return

    sorted_paths = sorted(
        paths, key=lambda p: self._natural_sort_key(os.path.basename(p))
    )
    self._append_images(sorted_paths)

  def add_image_folder(self):
    if self.is_processing:
      return

    folder = filedialog.askdirectory(title="Pilih Folder Berisi Gambar JPG")
    if not folder:
      return

    valid_exts = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
    found = [
        os.path.join(folder, f)
        for f in os.listdir(folder)
        if f.lower().endswith(valid_exts)
    ]

    if not found:
      messagebox.showwarning(
          "Folder Kosong",
          "Tidak ditemukan file gambar (.jpg / .png) di dalam folder tersebut.",
      )
      return

    found.sort(key=lambda p: self._natural_sort_key(os.path.basename(p)))
    self._append_images(found)

  def _append_images(self, new_paths):
    existing_set = set(self.image_files)
    added = 0
    for p in new_paths:
      if p not in existing_set:
        self.image_files.append(p)
        existing_set.add(p)
        added += 1

    if self.image_files and not self.img_output_dir:
      self.img_output_dir = os.path.dirname(self.image_files[0])
      self.img_dir_label.config(
          text=self._truncate_text(self.img_output_dir, 36), foreground="black"
      )

    self._refresh_image_listbox()
    if added > 0:
      self.img_status_label.config(
          text=f"{len(self.image_files)} gambar siap digabung menjadi PDF.",
          foreground="black",
      )

  def _refresh_image_listbox(self):
    self.img_listbox.delete(0, tk.END)
    for idx, path in enumerate(self.image_files, start=1):
      self.img_listbox.insert(tk.END, f"{idx}. {os.path.basename(path)}")

    count = len(self.image_files)
    self.img_count_label.config(
        text=f"{count} gambar", foreground="black" if count else "gray"
    )
    self.btn_img_run.config(state="normal" if count else "disabled")

  def move_image(self, direction):
    if self.is_processing:
      return
    selection = self.img_listbox.curselection()
    if len(selection) != 1:
      return

    idx = selection[0]
    new_idx = idx + direction
    if 0 <= new_idx < len(self.image_files):
      self.image_files[idx], self.image_files[new_idx] = (
          self.image_files[new_idx],
          self.image_files[idx],
      )
      self._refresh_image_listbox()
      self.img_listbox.selection_set(new_idx)
      self.img_listbox.see(new_idx)

  def remove_selected_images(self):
    if self.is_processing:
      return
    selection = list(self.img_listbox.curselection())
    if not selection:
      return

    for idx in reversed(selection):
      del self.image_files[idx]
    self._refresh_image_listbox()

  def clear_images(self):
    if self.is_processing:
      return
    self.image_files.clear()
    self._refresh_image_listbox()
    self.img_status_label.config(
        text="Daftar gambar dikosongkan.", foreground="gray"
    )

  def select_img_output_dir(self):
    if self.is_processing:
      return
    initial = self.img_output_dir or os.path.expanduser("~")
    chosen = filedialog.askdirectory(
        title="Pilih Folder Simpan PDF", initialdir=initial
    )
    if chosen:
      self.img_output_dir = chosen
      self.img_dir_label.config(
          text=self._truncate_text(chosen, 36), foreground="black"
      )

  def start_jpg_to_pdf(self):
    if not self.image_files or self.is_processing:
      return

    if not self.img_output_dir:
      self.img_output_dir = os.path.dirname(self.image_files[0])

    self._set_busy(True)
    self.btn_img_open_dir.config(state="disabled")
    self.img_progress.start(12)
    self.img_status_label.config(
        text="Memproses gambar...", foreground="#1565C0"
    )

    files_snapshot = list(self.image_files)
    quality_mode = self.img_quality_var.get()
    out_dir = self.img_output_dir

    threading.Thread(
        target=self._jpg_to_pdf_worker,
        args=(files_snapshot, quality_mode, out_dir),
        daemon=True,
    ).start()

  def _jpg_to_pdf_worker(self, files, quality_mode, out_dir):
    out_doc = fitz.open()
    resample_filter = getattr(Image, "Resampling", Image).LANCZOS

    try:
      total = len(files)
      for idx, path in enumerate(files, start=1):
        self.root.after(
            0,
            lambda i=idx, t=total: self.img_status_label.config(
                text=f"Memproses gambar {i} dari {t}..."
            ),
        )

        if quality_mode == "original":
          # Tanamkan file gambar asli secara langsung tanpa re-kompresi
          img_doc = fitz.open(path)
          pdf_bytes = img_doc.convert_to_pdf()
          img_doc.close()

          img_pdf = fitz.open("pdf", pdf_bytes)
          out_doc.insert_pdf(img_pdf)
          img_pdf.close()
        else:
          # Perkecil dimensi & kompres JPEG untuk mode Sedang / Kecil
          raw_img = Image.open(path)
          img = ImageOps.exif_transpose(raw_img)
          if img is not raw_img:
            raw_img.close()

          if img.mode != "RGB":
            rgb_img = img.convert("RGB")
            img.close()
            img = rgb_img

          if quality_mode == "compact":
            img.thumbnail((1600, 1600), resample_filter)
            jpeg_q = 65
          else:  # medium
            img.thumbnail((2500, 2500), resample_filter)
            jpeg_q = 85

          buf = io.BytesIO()
          img.save(buf, format="JPEG", quality=jpeg_q, optimize=True)
          img.close()

          img_doc = fitz.open(stream=buf.getvalue(), filetype="jpeg")
          pdf_bytes = img_doc.convert_to_pdf()
          img_doc.close()
          buf.close()

          img_pdf = fitz.open("pdf", pdf_bytes)
          out_doc.insert_pdf(img_pdf)
          img_pdf.close()

      if len(out_doc) == 0:
        raise ValueError("Tidak ada gambar valid yang dapat diproses.")

      self.root.after(
          0,
          lambda: self.img_status_label.config(text="Menyimpan file PDF..."),
      )

      folder_name = os.path.basename(os.path.dirname(files[0])) or "gabungan"
      output_path = self._get_unique_output_path(
          out_dir, f"{folder_name}_gabungan.pdf"
      )

      out_doc.save(output_path)

      size_mb = os.path.getsize(output_path) / (1024 * 1024)
      summary = f"Berhasil! {total} gambar -> 1 PDF ({size_mb:.2f} MB)"
      self.root.after(
          0, lambda: self._on_img_success(summary, output_path)
      )

    except Exception as e:
      self.root.after(0, lambda: self._on_img_error(str(e)))

    finally:
      out_doc.close()

  def _on_img_success(self, summary, output_path):
    self.img_progress.stop()
    self._set_busy(False)
    self.btn_img_open_dir.config(state="normal")
    self.img_status_label.config(text=summary, foreground="#2E7D32")
    messagebox.showinfo(
        "Konversi PDF Berhasil",
        f"{summary}\n\nFile tersimpan di:\n{output_path}",
    )

  def _on_img_error(self, err_msg):
    self.img_progress.stop()
    self._set_busy(False)
    self.img_status_label.config(
        text="Gagal membuat PDF.", foreground="#C62828"
    )
    messagebox.showerror("Error", f"Terjadi kesalahan:\n\n{err_msg}")

  # =========================================================================
  # UTILITAS BERSAMA
  # =========================================================================
  def _set_busy(self, busy):
    self.is_processing = busy
    state = "disabled" if busy else "normal"

    self.btn_pdf_select.config(state=state)
    self.btn_pdf_dir.config(
        state=state if self.pdf_input_file else "disabled"
    )
    self.btn_pdf_run.config(
        state=state if self.pdf_input_file else "disabled"
    )

    self.btn_img_add_files.config(state=state)
    self.btn_img_add_folder.config(state=state)
    self.btn_img_up.config(state=state)
    self.btn_img_down.config(state=state)
    self.btn_img_remove.config(state=state)
    self.btn_img_clear.config(state=state)
    self.btn_img_dir.config(state=state)
    self.btn_img_run.config(
        state=state if self.image_files else "disabled"
    )

  @staticmethod
  def open_folder(folder_path):
    if not folder_path or not os.path.exists(folder_path):
      return
    if sys.platform == "win32":
      os.startfile(folder_path)
    elif sys.platform == "darwin":
      subprocess.run(["open", folder_path], check=False)
    else:
      subprocess.run(["xdg-open", folder_path], check=False)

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
  def _natural_sort_key(text):
    return [
        int(part) if part.isdigit() else part.lower()
        for part in re.split(r"(\d+)", text)
    ]

  @staticmethod
  def _truncate_text(text, max_len):
    return text if len(text) <= max_len else f"...{text[-(max_len - 3):]}"


if __name__ == "__main__":
  root = tk.Tk()
  app = PDFToolboxApp(root)
  root.mainloop()