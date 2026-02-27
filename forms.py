from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, FileField
from wtforms.validators import DataRequired, Email, Length
from flask_wtf.file import FileAllowed
from wtforms.validators import ValidationError
import re


class RegisterForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    nickname = StringField('Nickname', validators=[DataRequired(), Length(min=2, max=20)])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Register')

    # 🔥 Custom password validation
    def validate_password(self, password):
        pwd = password.data

        if len(pwd) < 8:
            raise ValidationError("Password must be at least 8 characters.")

        if not re.search(r"[A-Z]", pwd):
            raise ValidationError("Password must contain at least one uppercase letter.")

        if not re.search(r"[a-z]", pwd):
            raise ValidationError("Password must contain at least one lowercase letter.")

        if not re.search(r"[0-9]", pwd):
            raise ValidationError("Password must contain at least one number.")

        if not re.search(r"[!@#$%^&*()_+=\-{};:'\",.<>?/]", pwd):
            raise ValidationError("Password must contain at least one special character.")


class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')


class PostForm(FlaskForm):
    content = TextAreaField('Content', validators=[DataRequired()])
    image = FileField('Image', validators=[FileAllowed(['jpg', 'png'])])
    submit = SubmitField('Post')


class CommentForm(FlaskForm):
    text = StringField('Comment', validators=[DataRequired()])
    submit = SubmitField('Comment')
class EditProfileForm(FlaskForm):
    nickname = StringField('Nickname', validators=[DataRequired(), Length(min=2, max=20)])
    bio = TextAreaField('Bio')
    profile_image = FileField('Profile Image', validators=[FileAllowed(['jpg', 'png', 'jpeg'])])
    submit = SubmitField('Update Profile')
