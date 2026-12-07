import re

from .models import Registration, ContactMessage
from django.forms import ModelForm
from django import forms
from django.core.validators import RegexValidator

class RegistrationForm(ModelForm):
    class Meta:
        model = Registration
        fields = ["name", "email", "phone", "comment"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "comment": forms.Textarea(attrs={"class": "form-control"}),
        }
        labels = {
            "name": "Имя",
            "email": "Email",
            "phone": "Телефон",
            "comment": "Комментарий",
        }

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        if phone and not re.fullmatch(r"^(\+7|8)[0-9]{10}$", phone):
            raise forms.ValidationError("Введите корректный номер телефона!")
        return phone

    def clean_name(self):
        name = self.cleaned_data["name"]
        if name and not re.fullmatch(r"^[a-zA-Zа-яА-Я\s-]+$", name):
            raise forms.ValidationError("Имя должно состоять только из букв!")
        return name

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()

class ContactForm(ModelForm):
    class Meta:
        model = ContactMessage
        fields = ["name", "email", "message"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "message": forms.Textarea(attrs={"class": "form-control"}),
        }
        labels = {
            "name": "Имя",
            "email": "Email",
            "message": "Сообщение",
        }

    def clean_name(self):
        name = self.cleaned_data["name"]
        if name and not re.fullmatch(r"^[a-zA-Zа-яА-Я\s-]+$", name):
            raise forms.ValidationError("Имя должно состоять только из букв!")
        return name

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()