
from getpass import getpass

from app import app, bcrypt
from database import get_db_connection


with app.app_context():

    username = input("Enter admin username: ").strip()
    email = input("Enter admin email: ").strip()
    password = getpass("Enter admin password: ")
    confirm_password = getpass("Confirm admin password: ")

    if not username or not email or not password:
        print("All fields are required.")

    elif len(password) < 8:
        print("Password must contain at least 8 characters.")

    elif password != confirm_password:
        print("Passwords do not match.")

    else:

        connection = get_db_connection()

        if connection is None:
            print("Database connection failed.")

        else:

            cursor = connection.cursor()

            try:

                hashed_password = (
                    bcrypt.generate_password_hash(password)
                    .decode("utf-8")
                )

                query = """
                    INSERT INTO users (username, email, password, role)
                    VALUES (%s, %s, %s, %s)
                """

                cursor.execute(
                    query,
                    (username, email, hashed_password, "admin")
                )

                connection.commit()

                print("Admin account created successfully!")

            except Exception as error:

                connection.rollback()
                print("Admin creation failed:", error)

            finally:

                cursor.close()
                connection.close()
