from flask import Flask, render_template, redirect, url_for, flash, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin, LoginManager, login_required, login_user, logout_user, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import InputRequired, Length, ValidationError, Email
from flask_bcrypt import Bcrypt
from flask_mail import Mail, Message
from itsdangerous import URLSafeTimedSerializer
import os
import numpy as np
from PIL import Image
import tensorflow as tf
from dotenv import load_dotenv
from werkzeug.utils import secure_filename
from model import load_and_predict
from time import time
import os
from supabase import create_client, Client

class_mapping = {
    0: 'Benign',
    1: 'Malignant',
    2: 'Normal',
}

load_dotenv()  # Load variables from the .env file

# Initialize Flask app
app = Flask(__name__)
url: str = os.getenv("SUPABASE_URL")
key: str = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(url, key)

basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = f'postgresql://postgres.ogtqmriyvunupcsuqvzy:{os.getenv("DB_PASS")}@aws-0-ap-southeast-1.pooler.supabase.com:5432/postgres'
app.config['SECRET_KEY'] = 'thisisasecretkey'

# Email configuration for Flask-Mail
app.config['MAIL_SERVER'] = 'smtp-relay.brevo.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USERNAME'] = os.getenv(
    'MAIL_USERNAME')  # Get from environment variables
app.config['MAIL_PASSWORD'] = os.getenv(
    'MAIL_PASSWORD')  # Get from environment variables
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False
app.config['MAIL_DEFAULT_SENDER'] = 'memofidetection@gmail.com'

# Initialize extensions
db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
mail = Mail(app)

# load ML model
model = tf.keras.models.load_model("model.keras")

# Flask-Login setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# URL Serializer for secure tokens
serializer = URLSafeTimedSerializer(app.config['SECRET_KEY'])

# Flask-Login user loader


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# User model
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), nullable=False, unique=True)
    email = db.Column(db.String(100), nullable=False, unique=True)
    password = db.Column(db.String(80), nullable=False)


# Registration form
class RegisterForm(FlaskForm):
    username = StringField('Username', validators=[InputRequired(), Length(
        min=4, max=20)], render_kw={"placeholder": "Username"})
    email = StringField(validators=[InputRequired(), Email()], render_kw={
                        "placeholder": "Email"})
    password = PasswordField(validators=[InputRequired(), Length(
        min=4, max=20)], render_kw={"placeholder": "Password"})
    submit = SubmitField("Register")

    def validate_username(self, username):
        existing_user = User.query.filter_by(username=username.data).first()
        if existing_user:
            raise ValidationError("Username already exists. Choose another.")

    def validate_email(self, email):
        existing_user = User.query.filter_by(email=email.data).first()
        if existing_user:
            raise ValidationError("Email already registered. Use another.")


# Login form
class LoginForm(FlaskForm):
    email = StringField(validators=[InputRequired()], render_kw={
                        "placeholder": "Email"})
    password = PasswordField(validators=[InputRequired(), Length(
        min=4, max=20)], render_kw={"placeholder": "Password"})
    submit = SubmitField("Login")


# Forgot Password form
class ForgotPasswordForm(FlaskForm):
    email = StringField(validators=[InputRequired(), Email()], render_kw={
                        "placeholder": "Email"})
    submit = SubmitField("Send Reset Link")


# Reset Password form
class ResetPasswordForm(FlaskForm):
    password = PasswordField(validators=[InputRequired(), Length(
        min=4, max=20)], render_kw={"placeholder": "New Password"})
    submit = SubmitField("Reset Password")


# Routes
@app.route("/")
def home():
    if current_user.is_authenticated:
        return render_template('index.html', username=current_user.username)
    return redirect(url_for('login'))


@app.route("/login", methods=['GET', 'POST'])
def login():
    form = LoginForm()

    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and bcrypt.check_password_hash(user.password, form.password.data):
            login_user(user)
            flash('Login Successful!', 'success')
            return redirect(url_for('home'))
        else:
            flash('Invalid username or password.', 'danger')
    else:
        # Clear the form
        form = LoginForm()
    return render_template('login.html', form=form)


@app.route("/dashboard")
@login_required
def dashboard():
    return render_template('dashboard.html', username=current_user.username)


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


@app.route("/register", methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        existing_user = User.query.filter_by(email=form.email.data).first()
        if existing_user:
            flash('Email already registered. Use another email.', 'danger')
            return redirect(url_for('register'))

        hashed_password = bcrypt.generate_password_hash(
            form.password.data).decode('utf-8')
        new_user = User(username=form.username.data,
                        email=form.email.data, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    # Clear the form
    form = RegisterForm()
    return render_template('register.html', form=form)


@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        email = form.email.data
        user = User.query.filter_by(email=email).first()
        if user:
            reset_token = serializer.dumps(email, salt='password-reset')
            reset_link = url_for(
                'reset_password', token=reset_token, _external=True)
            msg = Message('Password Reset Link',
                          sender=app.config['MAIL_DEFAULT_SENDER'],
                          recipients=[email])
            msg.body = f'Click on the following link to reset your password: {reset_link}'

            try:
                mail.send(msg)
                flash('A reset link has been sent to your email.', 'success')
            except Exception as e:
                flash(
                    'There was an issue sending the reset email. Please try again later.', 'danger')

            # Clear the form
            form = ForgotPasswordForm()
            return render_template('login.html', form=form)
        else:
            flash('No account found with that email address.', 'danger')
    return render_template('forgot_password.html', form=form)


@app.route("/reset-password/<token>", methods=['GET', 'POST'])
def reset_password(token):
    try:
        email = serializer.loads(token, salt='password-reset', max_age=3600)
    except:
        flash('The password reset link is invalid or has expired.', 'danger')
        return redirect(url_for('forgot_password'))

    form = ResetPasswordForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=email).first()
        hashed_password = bcrypt.generate_password_hash(
            form.password.data).decode('utf-8')
        user.password = hashed_password
        db.session.commit()
        flash('Your password has been reset!', 'success')
        return redirect(url_for('login'))
    # Clear the form
    form = ResetPasswordForm()
    return render_template('reset_password.html', form=form)


# Set the upload folder inside 'static/uploads'
UPLOAD_FOLDER = os.path.join('static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Ensure the upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Function to check allowed file extensions


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def predict(image, model):
    # Preprocess the image
    img_array = np.array(image)
    img_array = tf.image.resize(img_array, (256, 256))
    img_array = tf.expand_dims(img_array, 0)
    img_array = img_array / 255.0

    # Predict
    predictions = model.predict(img_array)
    predicted_index = np.argmax(predictions[0])
    confidence = predictions[0][predicted_index] * 100  # Convert to percentage
    predicted_class = class_mapping[predicted_index]

    return predicted_class, confidence

@app.route('/upload_image', methods=['POST'])
def upload_image():
    if 'ultrasound' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['ultrasound']

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)  # Sanitize filename
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)  # Save file to 'static/uploads'
        image = Image.open(file_path)
        # DENSENET
        predicted_class, classification_confidence = predict(image, model)
        classification_confidence = float(classification_confidence)
        mask_path = None
        if predicted_class != "Normal":
            # UNET
            old_mask_path, masking_confidence = load_and_predict(file_path, classification_confidence, predicted_class)
            # move the file to static/uploads
            timestamp = int(time())
            mask_path = os.path.join(os.path.dirname(__file__), 'static/uploads/', f'mask_{timestamp}.png')
            os.rename(old_mask_path, mask_path)
            with open(mask_path, "rb") as f:
                file_data = f.read()
            (
                supabase.storage
                .from_("results")
                .upload(
                    file=file_data,
                    path=f"{current_user.id}/{timestamp}.png",
                    file_options={"cache-control": "3600", "upsert": "false"}
                )
            )
            os.remove(mask_path)
        # delete the file after prediction
        os.remove(file_path)

        response = (
            supabase.storage
            .from_("results")
            .create_signed_url(
                f"{current_user.id}/{timestamp}.png",
                60
            )
        )
        return jsonify({"url": response["signedURL"], 'prediction': predicted_class, "mask_path": mask_path, "masking_confidence": masking_confidence * 100, "classification_confidence": classification_confidence }), 200
    else:
        return jsonify({'error': 'Invalid file type. Allowed types: png, jpg, jpeg'}), 400

@app.route('/all_results', methods=['GET'])
def list_uploads():
    response = (
        supabase.storage
        .from_("results")
        .list(
            path=f"{current_user.id if current_user else None}/",
        )
    )

    return [ item["name"] for item in response ]

@app.route('/get-result/<id>', methods=["GET"])
def get_result(id):
    response = (
        supabase.storage
        .from_("results")
        .create_signed_url(
            f"{current_user.id}/{id}",
            60
        )
    )
    return jsonify({"url": response["signedURL"]}), 200

if __name__ == "__main__":
    list_uploads()
    if not os.path.exists('database.db'):
        with app.app_context():
            db.create_all()

    app.run(debug=True)
