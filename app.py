
from flask import Flask, render_template_string, request, redirect, send_from_directory
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>CloudVault</title>
    <style>
        body { font-family: Arial; background: #f1f5f9; padding: 40px; }
        .container { max-width: 650px; margin: auto; background: white;
                     padding: 30px; border-radius: 12px; }
        h1 { color: #2563eb; }
        button { background: #2563eb; color: white; padding: 10px 18px;
                 border: none; border-radius: 5px; cursor: pointer; }
        li { margin: 12px 0; }
    </style>
</head>
<body>
<div class="container">
    <h1>CloudVault</h1>
    <p>Secure Cloud-Based File Management System</p>
    <h3>Upload a file</h3>
    <form method="POST" enctype="multipart/form-data">
        <input type="file" name="file" required>
        <button type="submit">Upload</button>
    </form>
    <h3>Stored Files</h3>
    <ul>
    {% for file in files %}
        <li><a href="/download/{{ file }}">{{ file }}</a></li>
    {% else %}
        <li>No files uploaded yet.</li>
    {% endfor %}
    </ul>
</div>
</body>
</html>
"""

@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        file = request.files.get("file")
        if file and file.filename:
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
        return redirect("/")
    files = os.listdir(UPLOAD_FOLDER)
    return render_template_string(HTML, files=files)

@app.route("/download/<filename>")
def download(filename):
    return send_from_directory(UPLOAD_FOLDER, filename, as_attachment=True)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
