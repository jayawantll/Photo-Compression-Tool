
import os
import uuid
import warnings
from io import BytesIO
from functools import wraps

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    abort
)

from PIL import Image, ImageOps, UnidentifiedImageError
from database import get_db_connection
from flask_bcrypt import Bcrypt


# --------------------------------------------------
# FLASK APPLICATION
# --------------------------------------------------

app = Flask(__name__)

app.secret_key = "replace-this-with-a-long-random-secret-key"

bcrypt = Bcrypt(app)


# --------------------------------------------------
# ADMIN ACCESS PROTECTION
# --------------------------------------------------

def admin_required(function):

    @wraps(function)
    def decorated_function(*args, **kwargs):

        if "user_id" not in session:
            return redirect(url_for("login"))

        if session.get("role") != "admin":
            abort(403)

        return function(*args, **kwargs)

    return decorated_function


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
COMPRESSED_FOLDER = os.path.join(BASE_DIR, "static", "compressed")

ALLOWED_FORMATS = {
    "JPEG": "jpg",
    "PNG": "png",
    "WEBP": "webp"
}

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 25_000_000

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["COMPRESSED_FOLDER"] = COMPRESSED_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(COMPRESSED_FOLDER, exist_ok=True)

Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS

warnings.simplefilter(
    "error",
    Image.DecompressionBombWarning
)


# --------------------------------------------------
# IMAGE COMPRESSION FUNCTION
# --------------------------------------------------

def compress_image(input_data, output_path, target_size_kb, output_format):

    target_size = target_size_kb * 1024

    with Image.open(BytesIO(input_data)) as original:

        image = ImageOps.exif_transpose(original)
        image.load()

        # Prepare image for selected format
        if output_format == "JPEG":

            if image.mode in ("RGBA", "LA") or "transparency" in image.info:

                image = image.convert("RGBA")

                background = Image.new("RGB", image.size, "white")

                background.paste(
                    image,
                    mask=image.getchannel("A")
                )

                image = background

            else:
                image = image.convert("RGB")

        elif output_format == "WEBP":

            if image.mode not in ("RGB", "RGBA"):

                image = image.convert(
                    "RGBA" if "transparency" in image.info else "RGB"
                )

        elif output_format == "PNG":

            if image.mode == "CMYK":
                image = image.convert("RGB")

        else:
            raise ValueError("Unsupported output format.")

        # Save image into memory
        def save_to_memory(current_image, quality=90):

            buffer = BytesIO()

            if output_format == "JPEG":

                current_image.save(
                    buffer,
                    format="JPEG",
                    quality=quality,
                    optimize=True
                )

            elif output_format == "WEBP":

                current_image.save(
                    buffer,
                    format="WEBP",
                    quality=quality,
                    method=6
                )

            else:

                current_image.save(
                    buffer,
                    format="PNG",
                    optimize=True
                )

            return buffer.getvalue()

        # First try without reducing dimensions
        if output_format == "PNG":

            image_data = save_to_memory(image)

        else:

            image_data = save_to_memory(image, quality=95)

        if len(image_data) <= target_size:

            with open(output_path, "wb") as output_file:
                output_file.write(image_data)

            return

        # Reduce quality for JPEG and WEBP
        if output_format in ("JPEG", "WEBP"):

            best_data = None

            low = 10
            high = 95

            while low <= high:

                quality = (low + high) // 2

                test_data = save_to_memory(image, quality)

                if len(test_data) <= target_size:

                    best_data = test_data
                    low = quality + 1

                else:

                    high = quality - 1

            if best_data is not None:

                with open(output_path, "wb") as output_file:
                    output_file.write(best_data)

                return

        # Reduce image dimensions
        current_image = image.copy()

        for attempt in range(50):

            new_width = max(1, int(current_image.width * 0.9))
            new_height = max(1, int(current_image.height * 0.9))

            if (new_width, new_height) == current_image.size:
                break

            current_image = current_image.resize(
                (new_width, new_height),
                Image.Resampling.LANCZOS
            )

            if output_format == "PNG":

                test_data = save_to_memory(current_image)

            else:

                test_data = save_to_memory(current_image, 75)

            if len(test_data) <= target_size:

                with open(output_path, "wb") as output_file:
                    output_file.write(test_data)

                return

        raise ValueError(
            "Could not reduce this image to the requested target size."
        )


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def home():

    return render_template("index.html")


# --------------------------------------------------
# UPLOAD IMAGE
# --------------------------------------------------

@app.route("/upload", methods=["POST"])
def upload():

    uploaded_file = request.files.get("photo")

    if not uploaded_file or uploaded_file.filename == "":
        return "Please select an image.", 400

    try:

        image_data = uploaded_file.read()

        if not image_data:
            return "Uploaded image is empty.", 400

        # Validate image using Pillow
        with Image.open(BytesIO(image_data)) as image:

            image_format = image.format

            if image_format not in ALLOWED_FORMATS:
                return "Only JPG, PNG and WEBP images are allowed.", 400

            image.verify()

        # Get correct extension
        extension = ALLOWED_FORMATS[image_format]

        # Generate unique image ID
        image_id = uuid.uuid4().hex

        filename = image_id + "." + extension

        # Save original image
        image_path = os.path.join(
            app.config["UPLOAD_FOLDER"],
            filename
        )

        with open(image_path, "wb") as image_file:
            image_file.write(image_data)

        # Redirect to settings page
        return redirect(
            url_for(
                "settings",
                image_id=image_id,
                extension=extension
            )
        )

    except (
        UnidentifiedImageError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        OSError,
        ValueError
    ):

        return "Unable to upload this image. Please select a valid image.", 400


# --------------------------------------------------
# SETTINGS PAGE
# --------------------------------------------------

@app.route("/settings/<image_id>/<extension>")
def settings(image_id, extension):

    if extension not in ALLOWED_FORMATS.values():
        return "Invalid image format.", 400

    filename = image_id + "." + extension

    image_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        filename
    )

    if not os.path.isfile(image_path):
        return "Uploaded image not found.", 404

    return render_template(
        "settings.html",
        image_id=image_id,
        extension=extension
    )


# --------------------------------------------------
# ABOUT PAGE
# --------------------------------------------------

@app.route("/about")
def about():

    return render_template("about.html")


# --------------------------------------------------
# REGISTER PAGE
# --------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not username or not email or not password or not confirm_password:
            return "Please fill in all fields.", 400

        if len(password) < 8:
            return "Password must contain at least 8 characters.", 400

        if password != confirm_password:
            return "Passwords do not match.", 400

        hashed_password = bcrypt.generate_password_hash(
            password
        ).decode("utf-8")

        connection = get_db_connection()

        if connection is None:
            return "Database connection failed.", 500

        cursor = connection.cursor()

        try:

            query = """
                INSERT INTO users (username, email, password)
                VALUES (%s, %s, %s)
            """

            values = (username, email, hashed_password)

            cursor.execute(query, values)

            connection.commit()

            return redirect(url_for("login"))

        except Exception as error:

            connection.rollback()

            print("Registration error:", error)

            return "Registration failed. This email may already be registered.", 400

        finally:

            cursor.close()
            connection.close()

    return render_template("register.html")


# --------------------------------------------------
# LOGIN PAGE
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email")
        password = request.form.get("password")

        connection = get_db_connection()

        if connection is None:
            return "Database connection failed.", 500

        cursor = connection.cursor(dictionary=True)

        try:

            query = """
                SELECT id, username, email, password, role
                FROM users
                WHERE email = %s
            """

            cursor.execute(query, (email,))

            user = cursor.fetchone()

            if user and bcrypt.check_password_hash(
                user["password"], password
            ):

                session["user_id"] = user["id"]
                session["username"] = user["username"]
                session["role"] = user["role"]

                if user["role"] == "admin":
                    return redirect(url_for("admin_dashboard"))

                return redirect(url_for("home"))

            return "Invalid email or password.", 401

        except Exception as error:

            print("Login error:", error)

            return "Login failed. Check the VS Code terminal.", 500

        finally:

            cursor.close()
            connection.close()

    return render_template("login.html")


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("home"))


# --------------------------------------------------
# HISTORY PAGE
# --------------------------------------------------
@app.route("/history")
def history():

    if "user_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()

    if connection is None:
        return "Database connection failed.", 500

    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT
                id,
                original_filename,
                compressed_filename,
                original_size,
                compressed_size,
                created_at
            FROM compression_history
            WHERE user_id = %s
            ORDER BY created_at DESC
        """, (session["user_id"],))

        history_records = cursor.fetchall()

        return render_template(
            "history.html",
            history_records=history_records
        )

    finally:
        cursor.close()
        connection.close()
# --------------------------------------------------
# COMPRESS IMAGE
# --------------------------------------------------

@app.route("/compress", methods=["POST"])
def compress():

    image_id = request.form.get("image_id", "")
    extension = request.form.get("extension", "")
    target_size = request.form.get("target_size", "500")
    output_format = request.form.get("format", "JPEG")

    cropped_file = request.files.get("cropped_photo")

    # Validate image ID
    if len(image_id) != 32 or not all(
        character in "0123456789abcdef" for character in image_id
    ):
        return "Invalid image ID.", 400

    # Validate extension
    if extension not in ALLOWED_FORMATS.values():
        return "Invalid image extension.", 400

    # Validate target size
    try:
        target_size = int(target_size)

    except (ValueError, TypeError):

        return "Invalid target size.", 400

    if not 10 <= target_size <= 10240:
        return "Target size must be between 10 KB and 10240 KB.", 400

    # Validate output format
    if output_format not in ("JPEG", "PNG", "WEBP"):
        return "Invalid output format.", 400

    # Find original image
    original_filename = image_id + "." + extension

    original_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        original_filename
    )

    if not os.path.isfile(original_path):
        return "Original image not found.", 404

    # Read cropped image if submitted
    if cropped_file and cropped_file.filename:

        input_data = cropped_file.read()

        if not input_data:
            return "Cropped image is empty.", 400

    else:

        with open(original_path, "rb") as original_file:
            input_data = original_file.read()

    # Output extension
    output_extensions = {
        "JPEG": "jpg",
        "PNG": "png",
        "WEBP": "webp"
    }

    output_extension = output_extensions[output_format]

    # Create unique compressed filename
    compressed_filename = (
        image_id + "_compressed_" + uuid.uuid4().hex + "." + output_extension
    )

    compressed_path = os.path.join(
        app.config["COMPRESSED_FOLDER"],
        compressed_filename
    )

    try:

        # Compress image
        compress_image(
            input_data,
            compressed_path,
            target_size,
            output_format
        )

        # Calculate sizes
        original_size = os.path.getsize(original_path)

        compressed_size = os.path.getsize(compressed_path)

        saved_size = original_size - compressed_size

        compression_percentage = (
            (saved_size / original_size) * 100
            if original_size > 0 else 0
        )

        # Save compression history for logged-in users
        if session.get("user_id"):

            connection = get_db_connection()

            if connection is None:
                return "Image compressed, but history could not be saved.", 500

            cursor = connection.cursor()

            try:

                query = """
                    INSERT INTO compression_history
                    (
                        user_id,
                        original_filename,
                        compressed_filename,
                        original_size,
                        compressed_size
                    )
                    VALUES (%s, %s, %s, %s, %s)
                """

                cursor.execute(
                    query,
                    (
                        session["user_id"],
                        original_filename,
                        compressed_filename,
                        original_size,
                        compressed_size
                    )
                )

                connection.commit()

            except Exception as error:

                connection.rollback()

                print("Compression history error:", error)

                return "Image compressed, but history could not be saved.", 500

            finally:

                cursor.close()
                connection.close()

        # Check target size
        target_achieved = compressed_size <= target_size * 1024

        return render_template(
            "result.html",
            original_size=round(original_size / 1024, 2),
            compressed_size=round(compressed_size / 1024, 2),
            saved_size=round(saved_size / 1024, 2),
            compression_percentage=round(compression_percentage, 2),
            compressed_image=compressed_filename,
            target_achieved=target_achieved,
            target_size=target_size
        )

    except (
        UnidentifiedImageError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        OSError,
        ValueError
    ):

        return "Unable to compress this image.", 400


# --------------------------------------------------
# ADMIN DASHBOARD
# --------------------------------------------------

@app.route("/admin")
@admin_required
def admin_dashboard():

    connection = get_db_connection()

    if connection is None:
        return "Database connection failed.", 500

    cursor = connection.cursor(dictionary=True)

    try:

        # Total registered users
        cursor.execute("""
            SELECT COUNT(*) AS total_users
            FROM users
            WHERE role = 'user'
        """)

        total_users = cursor.fetchone()["total_users"]

        # Total administrators
        cursor.execute("""
            SELECT COUNT(*) AS total_admins
            FROM users
            WHERE role = 'admin'
        """)

        total_admins = cursor.fetchone()["total_admins"]

        # Total accounts
        cursor.execute("""
            SELECT COUNT(*) AS total_accounts
            FROM users
        """)

        total_accounts = cursor.fetchone()["total_accounts"]

        # Recent users
        cursor.execute("""
            SELECT id, username, email, role, created_at
            FROM users
            ORDER BY created_at DESC
            LIMIT 10
        """)

        recent_users = cursor.fetchall()

        # Total compressed photos
        cursor.execute("""
            SELECT COUNT(*) AS total_compressions
            FROM compression_history
        """)

        total_compressions = cursor.fetchone()["total_compressions"]

        # Total storage saved
        cursor.execute("""
            SELECT COALESCE(
                SUM(original_size - compressed_size), 0
            ) AS total_saved
            FROM compression_history
        """)

        total_saved = cursor.fetchone()["total_saved"]

        # Recent compression activity
        cursor.execute("""
            SELECT
                compression_history.id,
                users.username,
                compression_history.original_filename,
                compression_history.compressed_filename,
                compression_history.original_size,
                compression_history.compressed_size,
                compression_history.created_at
            FROM compression_history
            INNER JOIN users
                ON compression_history.user_id = users.id
            ORDER BY compression_history.created_at DESC
            LIMIT 20
        """)

        recent_compressions = cursor.fetchall()

        return render_template(
            "admin.html",
            total_users=total_users,
            total_admins=total_admins,
            total_accounts=total_accounts,
            recent_users=recent_users,
            total_compressions=total_compressions,
            total_saved=total_saved,
            recent_compressions=recent_compressions
        )

    finally:

        cursor.close()
        connection.close()


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    app.run(debug=True)
