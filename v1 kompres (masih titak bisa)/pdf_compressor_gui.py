# pdf_compressor_gui.py

import io
import os
from tkinter import *
from tkinter import filedialog, messagebox
from pdf2image import convert_from_path
from PIL import Image


def compress_pdf():
  # Step 1: Pilih file PDF dari user
  input_file = filedialog.askopenfilename(
      title="Pilih File PDF", filetypes=[("PDF files", "*.pdf")]
  )

  if not input_file:
    return

  # Step 2: Pilih lokasi simpan
  output_dir = filedialog.askdirectory(
      title="Pilih Folder Simpan", initialdir=os.path.dirname(input_file)
  )

  if not output_dir:
    return

  try:
    status_label.config(text="Sedang mengompres PDF, harap tunggu...")
    root.update()

    # Step 3: Konversi halaman PDF menjadi gambar
    # Turunkan dpi (misal 100-150) untuk ukuran file lebih kecil
    images = convert_from_path(input_file, dpi=120)

    if not images:
      messagebox.showerror("Error", "Tidak ada halaman yang terbaca dari PDF.")
      return

    # Step 4: Kompres setiap halaman sebagai JPEG di memori (tanpa file sampah temp)
    compressed_pages = []
    for img in images:
      if img.mode != "RGB":
        img = img.convert("RGB")

      buffer = io.BytesIO()
      # Atur quality (1-95): semakin kecil angkanya, semakin kecil ukuran file
      img.save(buffer, format="JPEG", quality=40, optimize=True)
      buffer.seek(0)
      compressed_pages.append(Image.open(buffer))

    # Buat nama file output yang aman untuk .pdf maupun .PDF
    base_name = os.path.splitext(os.path.basename(input_file))[0]
    output_filename = f"{base_name}_compressed.pdf"
    output_path = os.path.join(output_dir, output_filename)

    # Step 5: Gabungkan semua halaman menjadi satu file PDF baru
    first_page = compressed_pages[0]
    remaining_pages = compressed_pages[1:]

    first_page.save(
        output_path,
        format="PDF",
        resolution=100.0,
        save_all=True,
        append_images=remaining_pages,
    )

    for page in compressed_pages:
      page.close()

    # Hitung ukuran awal vs hasil
    orig_size = os.path.getsize(input_file) / (1024 * 1024)
    new_size = os.path.getsize(output_path) / (1024 * 1024)

    status_label.config(text="Klik di bawah untuk memulai kompresi PDF!")
    messagebox.showinfo(
        "Success!",
        f"File berhasil dikompres!\n\n"
        f"Ukuran awal: {orig_size:.2f} MB\n"
        f"Ukuran hasil: {new_size:.2f} MB\n\n"
        f"Lokasi hasil:\n{output_path}",
    )

  except Exception as e:
    status_label.config(text="Klik di bawah untuk memulai kompresi PDF!")
    messagebox.showerror(
        "Error", f"Gagal memproses file.\nDetail error: {str(e)}"
    )


# Step 6: Jalankan aplikasi
if __name__ == "__main__":
  root = Tk()
  root.title("PDF Compressor Pro")
  root.geometry("420x250")

  status_label = Label(
      root,
      text="Klik di bawah untuk memulai kompresi PDF!",
      font=("Arial", 11),
  )
  status_label.pack(pady=30)

  button = Button(
      root,
      text="Compress PDF",
      command=compress_pdf,
      bg="#4CAF50",
      fg="white",
      width=20,
      height=2,
      font=("Arial", 12),
      relief="flat",
  )
  button.pack(pady=10)

  root.mainloop()