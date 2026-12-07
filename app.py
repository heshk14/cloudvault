
from flask import Flask, render_template_string, request, redirect, url_for, flash
from werkzeug.utils import secure_filename
from azure.storage.blob import BlobServiceClient
import psycopg
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "cloudvault-session-key")

AZURE_CONNECTION = os.environ.get("AZURE_STORAGE_CONNECTION_STRING")
DATABASE_URL = os.environ.get("DATABASE_URL")
CONTAINER_NAME = "cloudvault-files"

HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>CloudVault</title>
    <style>
        body {
            font-family: Arial;
            background: #f1f5f9;
            padding: 40px;
        }
        .container {
            max-width: 650px;
            margin: auto;
            background: white;
            padding: 30px;
            border-radius: 12px;
        }
        h1 { color: #2563eb; }
        button {
            background: #2563eb;
            color: white;
            padding: 10px 18px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
        }
        li { margin: 12px 0; }
        .message { color: #15803d; }
        .error { color: #dc2626; }
    </style>
</head>
<body>
<div class="container">
    <h1>CloudVault</h1>
    <p>Secure Cloud-Based File Management System</p>

    {% with messages = get_flashed_messages(with_categories=true) %}
        {% for category, message in messages %}
            <p class="{{ category }}">{{ message }}</p>
        {% endfor %}
    {% endwith %}

    <h3>Upload a file</h3>
    <form method="POST" enctype="multipart/form-data">
        <input type="file" name="file" required>
        <button type="submit">Upload</button>
    </form>

    <h3>Stored Files</h3>
    <ul>
    {% for file in files %}
        <li>
            <a href="{{ url_for('download', filename=file[0]) }}">
                {{ file[0] }}
            </a>
            ({{ file[1] or 'Unknown type' }})
        </li>
    {% else %}
        <li>No files uploaded yet.</li>
    {% endfor %}
    </ul>
</div>
</body>
</html>
"""


def get_blob_container():
    service = BlobServiceClient.from_connection_string(AZURE_CONNECTION)
    return service.get_container_client(CONTAINER_NAME)


def get_database():
    return psycopg.connect(DATABASE_URL)


@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        file = request.files.get("file")

        if not file or not file.filename:
            flash("Please select a file.", "error")
            return redirect(url_for("home"))

        filename = secure_filename(file.filename)

        try:
            container = get_blob_container()

            container.upload_blob(
                name=filename,
                data=file,
                overwrite=True
            )

            with get_database() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO files
                        (file_name, file_type, storage_location)
                        VALUES (%s, %s, %s)
                        """,
                        (
                            filename,
                            filename.rsplit(".", 1)[-1].upper()
                            if "." in filename else "Unknown",
                            f"Azure Blob Storage / {CONTAINER_NAME}"
                        )
                    )

            flash("File uploaded successfully to Azure Blob Storage!", "message")

        except Exception:
            app.logger.exception("File upload failed")
            flash("Upload failed. Please check the application configuration.", "error")

        return redirect(url_for("home"))

    try:
        with get_database() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT file_name, file_type FROM files ORDER BY file_id DESC"
                )
                files = cur.fetchall()

    except Exception:
        app.logger.exception("Database retrieval failed")
        files = []
        flash("Could not retrieve file records.", "error")

    return render_template_string(HTML, files=files)


@app.route("/download/<filename>")
def download(filename):
    try:
        container = get_blob_container()
        blob = container.get_blob_client(filename)

        from flask import Response

        return Response(
            blob.download_blob().readall(),
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Type": "application/octet-stream"
            }
        )

    except Exception:
        app.logger.exception("File download failed")
        return "File could not be downloaded.", 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
