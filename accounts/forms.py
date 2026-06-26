from django import forms
from django.contrib.auth.models import User
from .models import UserProfile
from django.core.exceptions import ValidationError
import re
import datetime

class RegistrationForm(forms.ModelForm):
    first_name = forms.CharField(label='Tên', max_length=30, required=True)
    last_name = forms.CharField(label='Họ', max_length=30, required=True)
    email = forms.EmailField(label='Email', required=True)
    password = forms.CharField(label='Mật khẩu', widget=forms.PasswordInput, required=True)
    confirm_password = forms.CharField(label='Xác nhận mật khẩu', widget=forms.PasswordInput, required=True)
    
    phone_number = forms.CharField(label='Số điện thoại', max_length=15, required=True)
    date_of_birth = forms.DateField(label='Ngày sinh', widget=forms.DateInput(attrs={'type': 'date'}), required=False)
    gender = forms.ChoiceField(label='Giới tính', choices=UserProfile.GENDER_CHOICES, required=True)
    address = forms.CharField(label='Địa chỉ', max_length=255, required=False)

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name']

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exists():
            raise ValidationError('Tên đăng nhập này đã tồn tại.')
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError('Email này đã được sử dụng.')
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', 'Mật khẩu xác nhận không khớp.')

        phone_number = cleaned_data.get('phone_number')
        if phone_number:
            pattern = re.compile(r'^(0[35789])[0-9]{8}$')
            if not pattern.match(phone_number):
                self.add_error('phone_number', 'Số điện thoại không đúng định dạng Việt Nam (10 chữ số, bắt đầu bằng 03, 05, 07, 08, 09).')

        date_of_birth = cleaned_data.get('date_of_birth')
        if date_of_birth and date_of_birth > datetime.date.today():
            self.add_error('date_of_birth', 'Ngày sinh không thể ở tương lai.')

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
            # UserProfile is auto-created by signals, let's update it
            profile = user.profile
            profile.role = 'patient'
            profile.phone_number = self.cleaned_data.get('phone_number')
            profile.date_of_birth = self.cleaned_data.get('date_of_birth')
            profile.gender = self.cleaned_data.get('gender')
            profile.address = self.cleaned_data.get('address')
            profile.save()
        return user


class UserForm(forms.ModelForm):
    first_name = forms.CharField(label='Tên', max_length=30, required=True)
    last_name = forms.CharField(label='Họ', max_length=30, required=True)
    email = forms.EmailField(label='Email', required=True)

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']


class ProfileForm(forms.ModelForm):
    date_of_birth = forms.DateField(label='Ngày sinh', widget=forms.DateInput(attrs={'type': 'date'}), required=False)

    class Meta:
        model = UserProfile
        fields = ['phone_number', 'date_of_birth', 'gender', 'address']

    def clean(self):
        cleaned_data = super().clean()
        phone_number = cleaned_data.get('phone_number')
        if phone_number:
            pattern = re.compile(r'^(0[35789])[0-9]{8}$')
            if not pattern.match(phone_number):
                self.add_error('phone_number', 'Số điện thoại không đúng định dạng Việt Nam (10 chữ số, bắt đầu bằng 03, 05, 07, 08, 09).')

        date_of_birth = cleaned_data.get('date_of_birth')
        if date_of_birth and date_of_birth > datetime.date.today():
            self.add_error('date_of_birth', 'Ngày sinh không thể ở tương lai.')

        return cleaned_data
