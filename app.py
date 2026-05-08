from flask import Flask, request, render_template_string, send_from_directory, url_for
import qrcode
from qrcode.constants import ERROR_CORRECT_H
from PIL import Image, ImageDraw
import os
import uuid

app = Flask(__name__)

UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = os.path.join('static', 'generated')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5 MB limit


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def generate_qr_with_logo(data, logo_path, output_path,
                          fill_color="#000000", back_color="#ffffff",
                          logo_ratio=0.22):
    """
    Create a QR code with a logo image placed in the center.
    Uses high error correction (H ~30%) so the QR stays readable.
    """
    qr = qrcode.QRCode(
        version=None,
        error_correction=ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    qr.add_data(data)
    qr.make(fit=True)

    qr_img = qr.make_image(fill_color=fill_color,
                           back_color=back_color).convert('RGBA')

    if logo_path and os.path.exists(logo_path):
        logo = Image.open(logo_path).convert('RGBA')

        qr_w, qr_h = qr_img.size
        logo_size = int(qr_w * logo_ratio)
        logo.thumbnail((logo_size, logo_size), Image.LANCZOS)

        pad = 10
        bg_size = (logo.width + pad * 2, logo.height + pad * 2)
        bg = Image.new('RGBA', bg_size, back_color)

        pos_bg = ((qr_w - bg.width) // 2, (qr_h - bg.height) // 2)
        qr_img.paste(bg, pos_bg, bg)

        pos_logo = ((qr_w - logo.width) // 2, (qr_h - logo.height) // 2)
        qr_img.paste(logo, pos_logo, logo)

    qr_img.convert('RGB').save(output_path, format='PNG')
    return output_path



HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>QR Studio</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">

<style>
*{
margin:0;
padding:0;
box-sizing:border-box;
}

body{
font-family:'Inter',sans-serif;
background:linear-gradient(135deg,#0f172a,#111827,#1e293b);
min-height:100vh;
display:flex;
justify-content:center;
align-items:center;
padding:20px;
color:white;
}

.container{
width:100%;
max-width:1000px;
display:grid;
grid-template-columns:1fr 1fr;
gap:24px;
}

.card{
background:rgba(255,255,255,0.05);
backdrop-filter:blur(14px);
border:1px solid rgba(255,255,255,0.08);
border-radius:24px;
padding:30px;
box-shadow:0 10px 40px rgba(0,0,0,0.35);
}

h1{
font-size:28px;
margin-bottom:8px;
font-weight:700;
}

.subtitle{
font-size:14px;
color:#94a3b8;
margin-bottom:24px;
}

.field{
margin-bottom:18px;
}

label{
display:block;
margin-bottom:8px;
font-size:13px;
color:#cbd5e1;
font-weight:500;
}

input[type=text]{
width:100%;
padding:14px;
background:#0f172a;
border:1px solid #334155;
border-radius:14px;
outline:none;
color:white;
font-size:14px;
transition:.3s;
}

input[type=text]:focus{
border-color:#6366f1;
box-shadow:0 0 0 4px rgba(99,102,241,.2);
}

.drop{
border:2px dashed #475569;
border-radius:16px;
padding:28px;
text-align:center;
cursor:pointer;
background:#0f172a;
transition:.3s;
display:block;
}

.drop:hover{
border-color:#6366f1;
background:rgba(99,102,241,.08);
}

.drop input{
display:none;
}

.drop-text{
font-size:14px;
color:#cbd5e1;
}

#fileName{
margin-top:10px;
font-size:12px;
color:#22c55e;
word-break:break-word;
}

.row{
display:grid;
grid-template-columns:1fr 1fr;
gap:12px;
}

.color-box{
display:flex;
align-items:center;
gap:10px;
padding:12px;
background:#0f172a;
border:1px solid #334155;
border-radius:14px;
}

input[type=color]{
width:40px;
height:40px;
border:none;
background:none;
cursor:pointer;
}

button{
width:100%;
padding:14px;
border:none;
border-radius:14px;
background:linear-gradient(135deg,#6366f1,#8b5cf6);
color:white;
font-size:15px;
font-weight:600;
cursor:pointer;
transition:.3s;
margin-top:6px;
}

button:hover{
transform:translateY(-2px);
box-shadow:0 10px 24px rgba(99,102,241,.35);
}

.preview{
display:flex;
flex-direction:column;
align-items:center;
justify-content:center;
text-align:center;
}

.preview-box{
width:100%;
max-width:340px;
aspect-ratio:1;
border-radius:20px;
background:#0f172a;
border:1px dashed #475569;
display:flex;
align-items:center;
justify-content:center;
overflow:hidden;
margin-bottom:18px;
}

.preview-box img{
width:100%;
height:100%;
object-fit:contain;
padding:18px;
}

.empty{
font-size:14px;
color:#64748b;
padding:20px;
}

.download{
padding:12px 20px;
border-radius:12px;
background:#1e293b;
color:white;
text-decoration:none;
font-size:14px;
transition:.3s;
}

.download:hover{
background:#334155;
}

.err{
background:rgba(239,68,68,.12);
border:1px solid rgba(239,68,68,.3);
color:#fca5a5;
padding:12px;
border-radius:12px;
font-size:13px;
margin-bottom:18px;
}

@media(max-width:850px){
.container{
grid-template-columns:1fr;
}
}
</style>
</head>

<body>

<div class="container">

<div class="card">
<h1>QR Studio</h1>
<p class="subtitle">Create premium custom QR codes with your logo.</p>

{% if error %}
<div class="err">{{ error }}</div>
{% endif %}

<form action="/generate" method="POST" enctype="multipart/form-data">

<div class="field">
<label>Text or URL</label>
<input type="text" name="data" placeholder="Enter text or URL" value="{{ data or '' }}" required>
</div>

<div class="field">
<label>Upload Logo</label>

<label class="drop">
<div class="drop-text">Click or drop image here</div>
<div id="fileName"></div>
<input type="file" id="logo" name="logo" accept="image/*">
</label>

</div>

<div class="field">
<label>Colors</label>

<div class="row">

<div class="color-box">
<input type="color" name="fg" value="#000000">
<span>Foreground</span>
</div>

<div class="color-box">
<input type="color" name="bg" value="#ffffff">
<span>Background</span>
</div>

</div>
</div>

<button type="submit">Generate QR Code</button>

</form>
</div>

<div class="card preview">

<h1>Preview</h1>
<p class="subtitle">Generated QR code preview.</p>

<div class="preview-box">

{% if qr_url %}
<img src="{{ qr_url }}" alt="QR Code">
{% else %}
<div class="empty">Your QR preview will appear here</div>
{% endif %}

</div>

{% if qr_url %}
<a class="download" href="{{ qr_url }}" download>Download PNG</a>
{% endif %}

</div>
</div>

<script>

const fileInput=document.getElementById('logo')
const fileName=document.getElementById('fileName')

fileInput.addEventListener('change',()=>{

if(fileInput.files[0]){
fileName.textContent='✓ '+fileInput.files[0].name
}

})

</script>

</body>
</html>
'''



@app.route('/')
def home():
    return render_template_string(HTML_TEMPLATE)


@app.route('/generate', methods=['POST'])
def generate():
    data = request.form.get('data', '').strip()
    fg = request.form.get('fg', '#000000')
    bg = request.form.get('bg', '#ffffff')

    if not data:
        return render_template_string(HTML_TEMPLATE, error="Please enter some text or a URL.")

    logo_path = None
    file = request.files.get('logo')
    if file and file.filename:
        if not allowed_file(file.filename):
            return render_template_string(HTML_TEMPLATE,
                                          error="Unsupported file type. Use PNG, JPG, WEBP, GIF, or BMP.",
                                          data=data)
        ext = file.filename.rsplit('.', 1)[1].lower()
        saved_name = f"{uuid.uuid4().hex}.{ext}"
        logo_path = os.path.join(UPLOAD_FOLDER, saved_name)
        file.save(logo_path)

    out_name = f"qr_{uuid.uuid4().hex}.png"
    out_path = os.path.join(OUTPUT_FOLDER, out_name)

    try:
        generate_qr_with_logo(data, logo_path, out_path,
                              fill_color=fg, back_color=bg)
    except Exception as e:
        return render_template_string(HTML_TEMPLATE,
                                      error=f"Could not generate QR: {e}",
                                      data=data)

    qr_url = url_for('static', filename=f'generated/{out_name}')
    return render_template_string(HTML_TEMPLATE, qr_url=qr_url, data=data)


if __name__ == '__main__':
    app.run(debug=True)
