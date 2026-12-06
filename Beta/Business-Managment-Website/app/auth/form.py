from flask_wtf import FlaskForm
from wtforms import BooleanField, StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo

class SignupForm(FlaskForm):
    name = StringField("Full Name", validators=[DataRequired(message="We need your name")])
    email = StringField("Email", validators=[DataRequired(message="We need your email"), Email(message="That dosen't look like a valid email")])
    password = PasswordField("Password", validators=[DataRequired("Please fill the password "), Length(min=8, message="password should be at least 8 characters long")])
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(message="Please confirm your password"),
            EqualTo("password", message="Passwords must match"),
        ],
    )
    submit = SubmitField("Sign Up")
    
class LoginForm(FlaskForm):
    email = StringField(
        "Email",
        validators=[
            DataRequired(message="Please enter your email"),
            Email(message="Enter a valid email address"),
        ],
    )
    password = PasswordField("Password", validators=[DataRequired(message="Please enter your password")])
    remember_me = BooleanField("Remember me")
    submit = SubmitField("Log in")


class VerifyOtpForm(FlaskForm):
    otp = StringField(
        "Verification code",
        validators=[
            DataRequired(message="Enter the 6-digit code we emailed you."),
            Length(min=6, max=6, message="The verification code must be 6 digits."),
        ],
    )
    submit = SubmitField("Verify email")


class ResendOtpForm(FlaskForm):
    submit = SubmitField("Resend code")
