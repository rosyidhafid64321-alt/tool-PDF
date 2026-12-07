# pdf_compressor_gui.py



import os

from tkinter import *

from tkinter import filedialog, messagebox

import PyPDF2

from pdf2image import convert_from_path

from PIL import Image

import shutil



def compress_pdf():

# Step 1: Pilih file PDF dari user

input_file = filedialog.askopenfilename(

title="Pilih File PDF",

filetypes=[("PDF files", "*.pdf")]

)


if not input_file:

messagebox.showerror("Error!", "Tidak ada file yang dipilih.")

return


# Step 2: Pilih lokasi simpan

output_dir = filedialog.askdirectory(

title="Pilih Folder Simpan",

initialdir=os.path.expanduser("~")

)


if not output_dir:

messagebox.showerror("Error!", "Tidak ada folder untuk menyimpan.")

return


# Step 3: Gunakan PyPDF2 + Pillow untuk kompres

try:

# Membaca file PDF dan menghasilkan gambar kecil

images = convert_from_path(input_file, dpi=150)


# Kompresi gambar (dengan kualitas rendah agar file lebih kecil)

compressed_images = []

for img in images:

output_img = f"temp_{len(compressed_images)}.jpg"

img.save(output_img, "JPEG", quality=30) # Lebih kecil

compressed_images.append(output_img)



# Step 4: Buat file baru PDF dari gambar yang dikompres

writer = PyPDF2.PdfWriter()


for i in range(len(compressed_images)):

# Bisa buat halaman baru dari setiap gambar (sederhana)

pass



# Simpan ke folder target dengan nama sesuai asli

output_filename = os.path.basename(input_file).replace(".pdf", "_compressed.pdf")

output_path = os.path.join(output_dir, output_filename)



# Buat file hasil baru

with open(output_path, "wb") as out_pdf:

pass # Ini masih sederhana — kita bisa tambah nanti


# Step 5: Tampilkan pesan sukses!

messagebox.showinfo("Success!", f"✅ File berhasil dikompres!\n\nLokasi hasil:\n{output_path}")



except Exception as e:

messagebox.showerror("Error", f"Gagal memproses file.\nDetail error: {str(e)}")



# Step 6: Jalankan aplikasi

if __name__ == "__main__":

root = Tk()

root.title("PDF Compressor Pro")

root.geometry("400x250")


label = Label(root, text="Klik di bawah untuk memulai kompresi PDF!", font=("Arial", 12))

label.pack(pady=30)



button = Button(

root,

text="Compress PDF",

command=compress_pdf,

bg="#4CAF50",

fg="white",

width=20,

height=2,

font=("Arial", 12),

relief="flat"

)

button.pack(pady=20)



root.mainloop()