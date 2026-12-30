# 📸 Photo Compression Tool

A simple and user-friendly web application that reduces image file sizes while maintaining good visual quality.

## 🚀 Features

- Upload images easily.
- Crop images before compression.
- Compress images by selecting the required target size.
- Support for JPG, PNG, and WEBP formats.
- Download compressed images.
- User registration and login.
- Secure password hashing.
- Compression history stored in MySQL.
- Admin dashboard to view user and compression information.
- Responsive and attractive user interface.

## 🛠️ Technologies Used

- **Frontend:** HTML, CSS, JavaScript
- **Backend:** Python, Flask
- **Image Processing:** Pillow
- **Database:** MySQL
- **Development Environment:** Visual Studio Code

## 📂 Project Structure

```text
photo_comp_tool/
├── app.py
├── database.py
├── create_admin.py
├── requirements.txt
├── templates/
├── static/
│   ├── css/
│   ├── js/
│   ├── images/
│   ├── uploads/
│   └── compressed/
└── venv/
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_REPOSITORY_URL
```

### 2. Open the project folder

```bash
cd photo_comp_tool
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

### 4. Activate the virtual environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure MySQL

- Create a MySQL database named `photo_compress_db`.
- Create the required database tables.
- Update the database connection settings in `database.py`.

### 7. Run the application

```bash
python app.py
```

### 8. Open in your browser

```text
http://127.0.0.1:5000/
```

## 🎯 Project Objective

The main objective of this project is to make image compression simple and accessible. It helps users reduce image file sizes, save storage space, and make image uploading and sharing easier.

## 🔮 Future Improvements

- Multiple image uploads.
- Additional image formats.
- Advanced compression options.
- Cloud image storage.
- Improved user dashboard.

## 👩‍💻 Project Status

Developed as an academic project to demonstrate web development, backend programming, image processing, and database management.

## 📄 License

This project is created for educational purposes.