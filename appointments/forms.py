from django import forms
from .models import Booking, ContactRequest, TestResult, TestResultDetail
from django.core.exceptions import ValidationError
import re
import datetime

class BookingForm(forms.ModelForm):
    patient_dob = forms.DateField(
        label='Ngày sinh của người bệnh', 
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}), 
        required=True
    )
    
    class Meta:
        model = Booking
        fields = ['patient_fullname', 'patient_phone', 'patient_dob', 'patient_gender', 'symptoms_description']
        widgets = {
            'patient_fullname': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Họ và tên bệnh nhân'}),
            'patient_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Số điện thoại liên hệ'}),
            'patient_gender': forms.Select(attrs={'class': 'form-control'}),
            'symptoms_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Nhập triệu chứng cụ thể, tiền sử bệnh án (nếu có)...'}),
        }

    def clean_patient_phone(self):
        phone = self.cleaned_data.get('patient_phone')
        if phone:
            pattern = re.compile(r'^(0[35789])[0-9]{8}$')
            if not pattern.match(phone):
                raise ValidationError('Số điện thoại không đúng định dạng Việt Nam (10 chữ số, bắt đầu bằng 03, 05, 07, 08, 09).')
        return phone

    def clean_patient_dob(self):
        dob = self.cleaned_data.get('patient_dob')
        if dob and dob > datetime.date.today():
            raise ValidationError('Ngày sinh không thể ở tương lai.')
        return dob


class ContactRequestForm(forms.ModelForm):
    class Meta:
        model = ContactRequest
        fields = ['fullname', 'phone', 'email', 'subject', 'message']
        widgets = {
            'fullname': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Họ và tên của bạn'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Số điện thoại liên hệ'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Địa chỉ email (không bắt buộc)'}),
            'subject': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Chủ đề cần tư vấn (ví dụ: đặt lịch, tư vấn sức khỏe...)'}),
            'message': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Nội dung câu hỏi hoặc lời nhắn chi tiết...'}),
        }

    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if phone:
            pattern = re.compile(r'^(0[35789])[0-9]{8}$')
            if not pattern.match(phone):
                raise ValidationError('Số điện thoại không đúng định dạng Việt Nam.')
        return phone


class LabLookupForm(forms.Form):
    test_code = forms.CharField(
        label='Mã phiếu xét nghiệm',
        max_length=50,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nhập mã phiếu (Ví dụ: VJU-2026-0001)'})
    )
    patient_phone = forms.CharField(
        label='Số điện thoại bệnh nhân',
        max_length=15,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nhập số điện thoại liên kết'})
    )

    def clean_patient_phone(self):
        phone = self.cleaned_data.get('patient_phone')
        if phone:
            pattern = re.compile(r'^(0[35789])[0-9]{8}$')
            if not pattern.match(phone):
                raise ValidationError('Số điện thoại không đúng định dạng Việt Nam.')
        return phone


class DoctorTestResultForm(forms.ModelForm):
    class Meta:
        model = TestResult
        fields = ['test_code', 'diagnosis', 'conclusion', 'notes']
        widgets = {
            'test_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ví dụ: VJU-2026-0003'}),
            'diagnosis': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Chẩn đoán lâm sàng...'}),
            'conclusion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Kết luận chung của bác sĩ...'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Lời dặn, chỉ định tái khám của bác sĩ...'}),
        }

from django.forms import inlineformset_factory

TestResultDetailFormSet = inlineformset_factory(
    TestResult, TestResultDetail,
    fields=['test_name', 'result_value', 'reference_range', 'unit', 'status'],
    extra=3,
    can_delete=True,
    widgets={
        'test_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ví dụ: Đường huyết'}),
        'result_value': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ví dụ: 5.4'}),
        'reference_range': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ví dụ: 3.9 - 6.4'}),
        'unit': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ví dụ: mmol/L'}),
        'status': forms.Select(attrs={'class': 'form-control'}),
    }
)

