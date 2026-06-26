from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.exceptions import ValidationError
from django.utils import timezone
import re

class UserProfile(models.Model):
    ROLE_CHOICES = (
        ('patient', 'Bệnh nhân'),
        ('doctor', 'Bác sĩ'),
        ('admin', 'Quản trị viên'),
    )
    GENDER_CHOICES = (
        ('male', 'Nam'),
        ('female', 'Nữ'),
        ('other', 'Khác'),
    )
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(verbose_name='Vai trò', max_length=10, choices=ROLE_CHOICES, default='patient')
    phone_number = models.CharField(verbose_name='Số điện thoại', max_length=15, blank=True, null=True)
    date_of_birth = models.DateField(verbose_name='Ngày sinh', blank=True, null=True)
    gender = models.CharField(verbose_name='Giới tính', max_length=10, choices=GENDER_CHOICES, blank=True, null=True)
    address = models.CharField(verbose_name='Địa chỉ', max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Hồ sơ người dùng'
        verbose_name_plural = 'Hồ sơ người dùng'

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.get_role_display()})"

    def clean(self):
        super().clean()
        # Validate date of birth
        if self.date_of_birth and self.date_of_birth > timezone.now().date():
            raise ValidationError({'date_of_birth': 'Ngày sinh không thể ở tương lai.'})
        
        # Validate Vietnamese phone number
        if self.phone_number:
            pattern = re.compile(r'^(0[35789])[0-9]{8}$')
            if not pattern.match(self.phone_number):
                raise ValidationError({'phone_number': 'Số điện thoại không đúng định dạng Việt Nam (10 chữ số, bắt đầu bằng 03, 05, 07, 08, 09).'})

    def save(self, *args, **kwargs):
        # Only run clean when phone_number or date_of_birth are set, to avoid failing when creating user via admin
        # where those fields are initially blank.
        self.clean()
        super().save(*args, **kwargs)

# Signals to automatically create UserProfile when User is created
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    try:
        instance.profile.save()
    except UserProfile.DoesNotExist:
        UserProfile.objects.create(user=instance)

