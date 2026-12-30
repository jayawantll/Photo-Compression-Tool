

import mysql.connector


def get_db_connection():

    try:
        connection = mysql.connector.connect(
            host="localhost",
            port=3306,
            user="root",
            password="123456",
            database="photo_compress_db"
        )

        return connection

    except mysql.connector.Error as error:
        print("MySQL connection error:", error)
        return None
