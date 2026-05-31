import re

from django import forms
from django.core.exceptions import ValidationError

from .models import AppUser, Book


def validate_safe_text(value, field_name):
    forbidden = [
        '<script',
        '</script>',
        'drop ',
        'delete ',
        'insert ',
        'update ',
        'select ',
        '--',
        ';'
    ]

    value_lower = value.lower()

    for item in forbidden:
        if item in value_lower:
            raise ValidationError(
                f'Поле "{field_name}" содержит недопустимые символы или команды.'
            )

    return value


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = ['title', 'author', 'price']

    def clean_title(self):
        title = self.cleaned_data['title'].strip()

        if len(title) < 2:
            raise ValidationError('Название книги должно содержать минимум 2 символа.')

        return validate_safe_text(title, 'Название')

    def clean_author(self):
        author = self.cleaned_data['author'].strip()

        if len(author) < 2:
            raise ValidationError('Имя автора должно содержать минимум 2 символа.')

        return validate_safe_text(author, 'Автор')

    def clean_price(self):
        price = self.cleaned_data['price']

        if price <= 0:
            raise ValidationError('Цена должна быть больше нуля.')

        return price


class RegisterForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput, label='Пароль')

    class Meta:
        model = AppUser
        fields = ['login', 'password', 'email']

    def clean_login(self):
        login = self.cleaned_data['login'].strip()

        if not re.match(r'^[A-Za-z0-9_]+$', login):
            raise ValidationError(
                'Логин может содержать только латинские буквы, цифры и знак подчёркивания.'
            )

        if AppUser.objects.filter(login=login).exists():
            raise ValidationError('Пользователь с таким логином уже существует.')

        return login

    def clean_password(self):
        password = self.cleaned_data['password']

        if len(password) < 6:
            raise ValidationError('Пароль должен содержать минимум 6 символов.')

        return password


class LoginForm(forms.Form):
    login = forms.CharField(label='Логин')
    password = forms.CharField(widget=forms.PasswordInput, label='Пароль')


class ProfileForm(forms.ModelForm):
    new_password = forms.CharField(
        widget=forms.PasswordInput,
        label='Новый пароль',
        required=False
    )

    class Meta:
        model = AppUser
        fields = ['login', 'email']

    def __init__(self, *args, **kwargs):
        self.current_user = kwargs.pop('current_user', None)
        super().__init__(*args, **kwargs)

    def clean_login(self):
        login = self.cleaned_data['login'].strip()

        if not re.match(r'^[A-Za-z0-9_]+$', login):
            raise ValidationError(
                'Логин может содержать только латинские буквы, цифры и знак подчёркивания.'
            )

        user_exists = AppUser.objects.filter(login=login).exclude(id=self.current_user.id).exists()

        if user_exists:
            raise ValidationError('Пользователь с таким логином уже существует.')

        return login

    def clean_new_password(self):
        password = self.cleaned_data.get('new_password')

        if password and len(password) < 6:
            raise ValidationError('Новый пароль должен содержать минимум 6 символов.')

        return password