import warnings
warnings.filterwarnings('ignore')

import os
import torch
import torch.nn as nn
import torch.nn.functional as F
import timm
import cv2
import numpy as np
from flask import Flask, render_template, request,redirect, url_for
from torchvision import transforms
import matplotlib.pyplot as plt
import sqlite3
import re

app = Flask(__name__)

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

UPLOAD_FOLDER = "uploads"
RESULT_FOLDER = "static/results"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(RESULT_FOLDER, exist_ok=True)


# SEGMENTATION MODEL


class ResidualBlock(nn.Module):
    def __init__(self,in_ch,out_ch):
        super().__init__()
        self.conv1 = nn.Conv2d(in_ch,out_ch,3,padding=1)
        self.bn1 = nn.BatchNorm2d(out_ch)
        self.conv2 = nn.Conv2d(out_ch,out_ch,3,padding=1)
        self.bn2 = nn.BatchNorm2d(out_ch)
        self.shortcut = nn.Conv2d(in_ch,out_ch,1)

    def forward(self,x):
        shortcut = self.shortcut(x)
        x = F.relu(self.bn1(self.conv1(x)))
        x = self.bn2(self.conv2(x))
        x += shortcut
        return F.relu(x)


class RU_Net(nn.Module):
    def __init__(self):
        super().__init__()

        self.enc1 = ResidualBlock(3,32)
        self.pool1 = nn.MaxPool2d(2)

        self.enc2 = ResidualBlock(32,64)
        self.pool2 = nn.MaxPool2d(2)

        self.enc3 = ResidualBlock(64,128)
        self.pool3 = nn.MaxPool2d(2)

        self.bridge = ResidualBlock(128,256)

        self.up3 = nn.ConvTranspose2d(256,128,2,stride=2)
        self.dec3 = ResidualBlock(256,128)

        self.up2 = nn.ConvTranspose2d(128,64,2,stride=2)
        self.dec2 = ResidualBlock(128,64)

        self.up1 = nn.ConvTranspose2d(64,32,2,stride=2)
        self.dec1 = ResidualBlock(64,32)

        self.final = nn.Conv2d(32,1,1)

    def forward(self,x):

        e1 = self.enc1(x)
        e2 = self.enc2(self.pool1(e1))
        e3 = self.enc3(self.pool2(e2))

        b = self.bridge(self.pool3(e3))

        d3 = self.dec3(torch.cat([self.up3(b),e3],dim=1))
        d2 = self.dec2(torch.cat([self.up2(d3),e2],dim=1))
        d1 = self.dec1(torch.cat([self.up1(d2),e1],dim=1))

        return torch.sigmoid(self.final(d1))


seg_model = RU_Net().to(DEVICE)
seg_model.load_state_dict(torch.load("models/segment/RUNet.pth", map_location=DEVICE))
seg_model.eval()


# CLASSIFICATION MODEL


NUM_CLASSES = 3

cls_model = timm.create_model("vgg19_bn", pretrained=False, num_classes=NUM_CLASSES)
cls_model.load_state_dict(torch.load("models/classify/vgg19.pth", map_location=DEVICE))
cls_model = cls_model.to(DEVICE)
cls_model.eval()


# TRANSFORMS


seg_tf = transforms.Compose([
    transforms.ToPILImage(),
    transforms.Resize((256,256)),
    transforms.ToTensor()
])

cls_tf = transforms.Compose([
    transforms.ToPILImage(),
    transforms.Grayscale(num_output_channels=1),
    transforms.Resize((299,299)),
    transforms.ToTensor(),
    transforms.Lambda(lambda x: x.repeat(3,1,1)),
    transforms.Normalize([0.5,0.5,0.5],[0.5,0.5,0.5])
])


# SEVERITY LABEL


severity_labels = {
    0: "Low",
    1: "Medium",
    2: "High"
}

severity_colors = {
    "Low": "green",
    "Medium": "orange",
    "High": "red"
}

tips = {
    "Low": "No visible tumor region. Maintain healthy lifestyle.",
    "Medium": "Small tumor detected. Regular monitoring recommended.",
    "High": "Large tumor region detected. Immediate clinical consultation required."
}


# GRADCAM++


def gradcam(image_tensor):

    features = []
    grads = []

    def forward_hook(module,input,output):
        features.append(output)

    def backward_hook(module,grad_in,grad_out):
        grads.append(grad_out[0])

    target_layer = cls_model.features[-1]

    h1 = target_layer.register_forward_hook(forward_hook)
    h2 = target_layer.register_backward_hook(backward_hook)

    output = cls_model(image_tensor)
    pred = output.argmax()

    cls_model.zero_grad()
    output[:,pred].backward()

    gradient = grads[0]
    activation = features[0]

    weights = torch.mean(gradient, dim=(2,3), keepdim=True)

    cam = torch.sum(weights * activation, dim=1).squeeze()

    cam = F.relu(cam)
    cam = cam - cam.min()
    cam = cam / cam.max()

    cam = cam.cpu().detach().numpy()

    cam = cv2.resize(cam,(299,299))

    return cam


# ROUTES


@app.route("/predict",methods=["GET","POST"])
def predict():

    if request.method == "POST":

        file = request.files["image"]
        upload_path = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(upload_path)
        display_path = os.path.join(RESULT_FOLDER, "original.png")

        img = cv2.imread(upload_path)
        cv2.imwrite(display_path, img)

        rgb = cv2.cvtColor(img,cv2.COLOR_BGR2RGB)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        
        # SEGMENTATION
        

        seg_input = seg_tf(rgb).unsqueeze(0).to(DEVICE)

        with torch.no_grad():
            mask = seg_model(seg_input)

        mask = mask.squeeze().cpu().numpy()
        mask = (mask > 0.5).astype(np.uint8)

        # resize to original size
        mask_resized = cv2.resize(mask, (img.shape[1], img.shape[0]))

        mask_path = os.path.join(RESULT_FOLDER,"mask.png")
        cv2.imwrite(mask_path, mask_resized * 255)

        # OVERLAY

        overlay = img.copy()
        overlay[mask_resized == 1] = [0,0,255]

        overlay_path = os.path.join(RESULT_FOLDER,"overlay.png")
        cv2.imwrite(overlay_path, overlay)

        
        # CLASSIFICATION
        

        cls_input = cls_tf(gray).unsqueeze(0).to(DEVICE)

        with torch.no_grad():
            out = cls_model(cls_input)
            prob = torch.softmax(out,1)

        confidence, grade = torch.max(prob,1)
        grade = grade.item()
        confidence = float(confidence.item()*100)

        severity = severity_labels.get(grade, "Unknown")
        color = severity_colors.get(severity, "black")
        tip = tips.get(severity, "")

        
        # GRADCAM
        

        cam = gradcam(cls_input)

        heatmap = cv2.applyColorMap(np.uint8(255*cam),cv2.COLORMAP_JET)
        heatmap = cv2.resize(heatmap,(img.shape[1],img.shape[0]))

        gradcam_img = cv2.addWeighted(img,0.6,heatmap,0.4,0)

        cam_path = os.path.join(RESULT_FOLDER,"gradcam.png")
        cv2.imwrite(cam_path,gradcam_img)

        return render_template(
                "result.html",
                severity=severity,
                color=color,
                confidence=round(confidence,2),
                tip=tip,
                original="results/original.png",
                mask="results/mask.png",
                overlay="results/overlay.png",
                cam="results/gradcam.png"
        )

    return render_template("home.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "GET":
        return render_template("signup.html")
    else:
        username = request.form.get('user','')
        name = request.form.get('name','')
        email = request.form.get('email','')
        number = request.form.get('mobile','')
        password = request.form.get('password','')

        # Server-side validation
        username_pattern = r'^.{6,}$'
        name_pattern = r'^[A-Za-z ]{3,}$'
        email_pattern = r'^[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,}$'
        mobile_pattern = r'^[6-9][0-9]{9}$'
        password_pattern = r'^(?=.*\d)(?=.*[a-z])(?=.*[A-Z]).{8,}$'

        if not re.match(username_pattern, username):
            return render_template("signup.html", message="Username must be at least 6 characters.")
        if not re.match(name_pattern, name):
            return render_template("signup.html", message="Full Name must be at least 3 letters, only letters and spaces allowed.")
        if not re.match(email_pattern, email):
            return render_template("signup.html", message="Enter a valid email address.")
        if not re.match(mobile_pattern, number):
            return render_template("signup.html", message="Mobile must start with 6-9 and be 10 digits.")
        if not re.match(password_pattern, password):
            return render_template("signup.html", message="Password must be at least 8 characters, with an uppercase letter, a number, and a lowercase letter.")

        con = sqlite3.connect('signup.db')
        cur = con.cursor()
        cur.execute("SELECT 1 FROM info WHERE user = ?", (username,))
        if cur.fetchone():
            con.close()
            return render_template("signup.html", message="Username already exists. Please choose another.")
        
        cur.execute("insert into `info` (`user`,`name`, `email`,`mobile`,`password`) VALUES (?, ?, ?, ?, ?)",(username,name,email,number,password))
        con.commit()
        con.close()
        return redirect(url_for('login'))

@app.route("/signin", methods=["GET", "POST"])
def signin():
    if request.method == "GET":
        return render_template("signin.html")
    else:
        mail1 = request.form.get('user','')
        password1 = request.form.get('password','')
        con = sqlite3.connect('signup.db')
        cur = con.cursor()
        cur.execute("select `user`, `password` from info where `user` = ? AND `password` = ?",(mail1,password1,))
        data = cur.fetchone()

        if data == None:
            return render_template("signin.html", message="Invalid username or password.")    

        elif mail1 == 'admin' and password1 == 'admin':
            return render_template("home.html")

        elif mail1 == str(data[0]) and password1 == str(data[1]):
            return render_template("home.html")
        else:
            return render_template("signin.html", message="Invalid username or password.")

@app.route('/')
def index():
	return render_template('index.html')

@app.route('/home')
def home():
	return render_template('home.html')

@app.route('/graphs')
def graphs():
	return render_template('graphs.html')


@app.route('/logon')
def logon():
	return render_template('signup.html')

@app.route('/login')
def login():
	return render_template('signin.html')

if __name__ == "__main__":
    app.run(debug=True)