from datetime import date

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password

from .models import Item, Profile


class ItemForm(forms.ModelForm):
    class Meta:
        model = Item
        fields = ['item_type', 'title', 'description', 'appearance', 'color', 'brand',
                  'distinctive_features', 'category', 'location', 'date_event', 'image',
                  'verification_detail']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Blue Nike backpack'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3,
                                                 'placeholder': 'e.g. Blue Nike backpack with a small red keychain'}),
            'appearance': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'e.g. Medium-sized rectangular backpack, two front pockets, fabric material'}),
            'color': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Navy blue with black straps'}),
            'brand': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Nike, Samsung, or Unknown'}),
            'distinctive_features': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'e.g. Small red keychain, initials on the side, torn zip'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'location': forms.Select(attrs={'class': 'form-select'}),
            'date_event': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date', 'class': 'form-control'}),
            'image': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'verification_detail': forms.TextInput(attrs={'class': 'form-control mb-2',
                                                          'placeholder': 'e.g. Initials scratched inside the cap'}),
        }

    def clean_date_event(self):
        d = self.cleaned_data['date_event']
        if d > date.today():
            raise forms.ValidationError('The date cannot be in the future.')
        return d


class EmailLoginForm(AuthenticationForm):
    """One login for everyone. The box accepts the account's email (or username).
    The account decides where the person lands: admins -> admin panel, students -> dashboard."""

    def clean_username(self):
        u = self.cleaned_data['username'].strip()
        if '@' in u:
            match = User.objects.filter(email__iexact=u).first()
            if match:
                return match.username
            return u.lower()
        return u


class RegisterForm(forms.Form):
    full_name = forms.CharField(label='Full name', max_length=150)
    usn = forms.CharField(label='USN', max_length=20)
    email = forms.EmailField(label='College email')
    password = forms.CharField(label='Password')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(username=email).exists() or User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_password(self):
        pw = self.cleaned_data['password']
        validate_password(pw)
        return pw

    def save(self):
        d = self.cleaned_data
        user = User.objects.create_user(username=d['email'], email=d['email'],
                                        password=d['password'], first_name=d['full_name'].strip())
        Profile.objects.create(user=user, usn=d['usn'].strip().upper())
        return user
