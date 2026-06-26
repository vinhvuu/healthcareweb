from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
import re

class Specialty(models.Model):
    name = models.CharField(verbose_name='Tên chuyên khoa', max_length=100, unique=True)
    description = models.TextField(verbose_name='Mô tả', blank=True)
    icon_class = models.CharField(
        verbose_name='Class FontAwesome Icon', 
        max_length=50, 
        default='fa-stethoscope',
        help_text='Tên class icon FontAwesome, ví dụ: fa-stethoscope, fa-heartbeat, fa-brain'
    )

    class Meta:
        verbose_name = 'Chuyên khoa'
        verbose_name_plural = 'Chuyên khoa'

    def __str__(self):
        return self.name


class Doctor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='doctor_profile')
    specialty = models.ForeignKey(Specialty, on_delete=models.SET_NULL, null=True, related_name='doctors', verbose_name='Chuyên khoa')
    biography = models.TextField(verbose_name='Tiểu sử / Kinh nghiệm', blank=True)
    qualifications = models.CharField(verbose_name='Bằng cấp chuyên môn', max_length=255, blank=True, help_text='Ví dụ: Thạc sĩ, Bác sĩ CKI, Tiến sĩ')
    room_number = models.CharField(verbose_name='Phòng khám', max_length=50, blank=True)
    consulting_fee = models.DecimalField(verbose_name='Giá khám (VNĐ)', max_digits=10, decimal_places=2, default=150000)
    is_active = models.BooleanField(verbose_name='Đang hoạt động', default=True)

    class Meta:
        verbose_name = 'Bác sĩ'
        verbose_name_plural = 'Bác sĩ'

    def __str__(self):
        return f"BS. {self.user.get_full_name() or self.user.username} - {self.specialty.name if self.specialty else 'Chưa phân chuyên khoa'}"


class DoctorSchedule(models.Model):
    TIME_SLOT_CHOICES = (
        ('08:00 - 09:00', '08:00 - 09:00'),
        ('09:00 - 10:00', '09:00 - 10:00'),
        ('10:00 - 11:00', '10:00 - 11:00'),
        ('11:00 - 12:00', '11:00 - 12:00'),
        ('13:30 - 14:30', '13:30 - 14:30'),
        ('14:30 - 15:30', '14:30 - 15:30'),
        ('15:30 - 16:30', '15:30 - 16:30'),
        ('16:30 - 17:30', '16:30 - 17:30'),
    )

    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='schedules', verbose_name='Bác sĩ')
    date = models.DateField(verbose_name='Ngày khám')
    time_slot = models.CharField(verbose_name='Khung giờ', max_length=20, choices=TIME_SLOT_CHOICES)
    is_available = models.BooleanField(verbose_name='Còn trống', default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Lịch khám của Bác sĩ'
        verbose_name_plural = 'Lịch khám của Bác sĩ'
        unique_together = ('doctor', 'date', 'time_slot')
        ordering = ['date', 'time_slot']

    def __str__(self):
        return f"{self.doctor.user.get_full_name() or self.doctor.user.username} - {self.date.strftime('%d/%m/%Y')} ({self.time_slot})"

    def clean(self):
        super().clean()
        # Prevent schedule in the past only for new schedules
        if not self.pk and self.date and self.date < timezone.now().date():
            raise ValidationError({'date': 'Không thể tạo lịch khám trong quá khứ.'})

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)


class BookingQuerySet(models.QuerySet):
    def auto_confirm_expired(self):
        from django.utils import timezone
        import datetime
        cutoff = timezone.now() - datetime.timedelta(minutes=30)
        # To prevent recursion, we only update if there are matching rows
        expired = self.filter(status='pending', created_at__isnull=False, created_at__lt=cutoff)
        if expired.exists():
            expired.update(status='confirmed')
        return self

class BookingManager(models.Manager):
    def get_queryset(self):
        return BookingQuerySet(self.model, using=self._db).auto_confirm_expired()

class Booking(models.Model):
    objects = BookingManager()

    STATUS_CHOICES = (
        ('pending', 'Chờ xác nhận'),
        ('confirmed', 'Đã xác nhận'),
        ('completed', 'Đã khám xong'),
        ('cancelled', 'Đã hủy'),
    )
    GENDER_CHOICES = (
        ('male', 'Nam'),
        ('female', 'Nữ'),
        ('other', 'Khác'),
    )

    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings', verbose_name='Bệnh nhân đặt')
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='bookings', verbose_name='Bác sĩ khám')
    schedule = models.OneToOneField(DoctorSchedule, on_delete=models.PROTECT, related_name='booking', verbose_name='Khung giờ khám')
    
    # Information of the actual patient (can book for family members)
    patient_fullname = models.CharField(verbose_name='Họ và tên người bệnh', max_length=100)
    patient_phone = models.CharField(verbose_name='Số điện thoại liên hệ', max_length=15)
    patient_dob = models.DateField(verbose_name='Ngày sinh người bệnh')
    patient_gender = models.CharField(verbose_name='Giới tính', max_length=10, choices=GENDER_CHOICES)
    symptoms_description = models.TextField(verbose_name='Triệu chứng & Lý do khám')
    
    status = models.CharField(verbose_name='Trạng thái', max_length=20, choices=STATUS_CHOICES, default='pending')
    cancellation_reason = models.TextField(verbose_name='Lý do hủy (nếu có)', blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Lịch hẹn khám'
        verbose_name_plural = 'Lịch hẹn khám'
        ordering = ['-created_at']

    @property
    def auto_confirm_time_left(self):
        from django.utils import timezone
        if not self.created_at:
            return 1800
        elapsed = (timezone.now() - self.created_at).total_seconds()
        remaining = 1800 - elapsed
        return max(0, int(remaining))

    def __str__(self):
        return f"Lịch hẹn #{self.id} - Bệnh nhân: {self.patient_fullname} - BS: {self.doctor.user.get_full_name() or self.doctor.user.username}"

    def clean(self):
        super().clean()
        # Validate date of birth of actual patient
        if self.patient_dob and self.patient_dob > timezone.now().date():
            raise ValidationError({'patient_dob': 'Ngày sinh không thể ở tương lai.'})

        # Validate Vietnamese phone number
        if self.patient_phone:
            pattern = re.compile(r'^(0[35789])[0-9]{8}$')
            if not pattern.match(self.patient_phone):
                raise ValidationError({'patient_phone': 'Số điện thoại không đúng định dạng Việt Nam (10 chữ số, bắt đầu bằng 03, 05, 07, 08, 09).'})

        # If booking is new, check if the schedule is still available
        from django.core.exceptions import ObjectDoesNotExist
        try:
            if not self.id and self.schedule and not self.schedule.is_available:
                raise ValidationError({'schedule': 'Khung giờ khám này đã được đặt bởi người khác. Vui lòng chọn giờ khác.'})
        except ObjectDoesNotExist:
            # Schedule relation hasn't been set yet (during initial form validation)
            pass

    def save(self, *args, **kwargs):
        self.clean()
        is_new = self.id is None
        
        # Save first
        super().save(*args, **kwargs)
        
        # If it is a new booking, mark schedule as unavailable
        if is_new and self.schedule:
            self.schedule.is_available = False
            self.schedule.save(update_fields=['is_available'])
        
        # If status was updated to cancelled, free the schedule slot
        if self.status == 'cancelled' and self.schedule:
            self.schedule.is_available = True
            self.schedule.save(update_fields=['is_available'])
        elif self.status != 'cancelled' and self.schedule and not is_new:
            # Re-verify that it's marked as unavailable if active
            if self.schedule.is_available:
                self.schedule.is_available = False
                self.schedule.save(update_fields=['is_available'])

    def delete(self, *args, **kwargs):
        # When booking is deleted, make sure to release the schedule slot
        schedule = self.schedule
        super().delete(*args, **kwargs)
        if schedule:
            schedule.is_available = True
            schedule.save(update_fields=['is_available'])


class MedicalService(models.Model):
    CATEGORY_CHOICES = (
        ('exam', 'Khám lâm sàng & Chuyên khoa'),
        ('imaging', 'Chẩn đoán hình ảnh (X-Quang, Siêu âm, CT...)'),
        ('lab', 'Xét nghiệm (Máu, Nước tiểu, Sinh hóa...)'),
        ('functional', 'Thăm dò chức năng (Điện tim, Nội soi...)'),
        ('surgery', 'Thủ thuật & Phẫu thuật'),
    )
    name = models.CharField(verbose_name='Tên dịch vụ', max_length=200, unique=True)
    category = models.CharField(verbose_name='Phân loại', max_length=20, choices=CATEGORY_CHOICES)
    price = models.DecimalField(verbose_name='Giá dịch vụ (VNĐ)', max_digits=12, decimal_places=2)
    description = models.TextField(verbose_name='Mô tả chi tiết', blank=True)
    is_active = models.BooleanField(verbose_name='Đang hoạt động', default=True)

    class Meta:
        verbose_name = 'Bảng giá dịch vụ'
        verbose_name_plural = 'Bảng giá dịch vụ'
        ordering = ['category', 'name']

    def __str__(self):
        return f"{self.name} - {self.price:,.0f} VNĐ"


class TestResult(models.Model):
    booking = models.OneToOneField('Booking', on_delete=models.SET_NULL, null=True, blank=True, related_name='test_result', verbose_name='Lịch hẹn khám')
    test_code = models.CharField(verbose_name='Mã phiếu xét nghiệm', max_length=50, unique=True)
    patient_name = models.CharField(verbose_name='Họ tên bệnh nhân', max_length=100)
    patient_phone = models.CharField(verbose_name='Số điện thoại bệnh nhân', max_length=15)
    patient_dob = models.DateField(verbose_name='Ngày sinh bệnh nhân')
    test_date = models.DateTimeField(verbose_name='Ngày thực hiện xét nghiệm', default=timezone.now)
    doctor_name = models.CharField(verbose_name='Bác sĩ chỉ định / thực hiện', max_length=100)
    diagnosis = models.CharField(verbose_name='Chẩn đoán lâm sàng', max_length=255, blank=True)
    conclusion = models.TextField(verbose_name='Kết luận chung', blank=True)
    notes = models.TextField(verbose_name='Lời dặn của Bác sĩ', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Kết quả xét nghiệm'
        verbose_name_plural = 'Kết quả xét nghiệm'
        ordering = ['-test_date']

    def __str__(self):
        return f"Phiếu {self.test_code} - {self.patient_name}"


class TestResultDetail(models.Model):
    STATUS_CHOICES = (
        ('normal', 'Bình thường'),
        ('high', 'Tăng cao'),
        ('low', 'Giảm thấp'),
    )
    test_result = models.ForeignKey(TestResult, on_delete=models.CASCADE, related_name='details', verbose_name='Phiếu xét nghiệm')
    test_name = models.CharField(verbose_name='Tên chỉ số xét nghiệm', max_length=100)
    result_value = models.CharField(verbose_name='Kết quả', max_length=50)
    reference_range = models.CharField(verbose_name='Trị số bình thường', max_length=100)
    unit = models.CharField(verbose_name='Đơn vị đo', max_length=50, blank=True)
    status = models.CharField(verbose_name='Trạng thái', max_length=10, choices=STATUS_CHOICES, default='normal')

    class Meta:
        verbose_name = 'Chi tiết chỉ số xét nghiệm'
        verbose_name_plural = 'Chi tiết chỉ số xét nghiệm'

    def __str__(self):
        return f"{self.test_name}: {self.result_value} {self.unit} ({self.get_status_display()})"


class NewsCategory(models.Model):
    name = models.CharField(verbose_name='Tên danh mục', max_length=100, unique=True)
    slug = models.SlugField(verbose_name='Slug', max_length=100, unique=True)

    class Meta:
        verbose_name = 'Danh mục tin tức'
        verbose_name_plural = 'Danh mục tin tức'

    def __str__(self):
        return self.name


class NewsPost(models.Model):
    title = models.CharField(verbose_name='Tiêu đề bài viết', max_length=200)
    slug = models.SlugField(verbose_name='Slug', max_length=200, unique=True)
    category = models.ForeignKey(NewsCategory, on_delete=models.CASCADE, related_name='posts', verbose_name='Danh mục')
    summary = models.TextField(verbose_name='Tóm tắt ngắn')
    content = models.TextField(verbose_name='Nội dung chi tiết')
    image_url = models.URLField(verbose_name='Đường dẫn ảnh đại diện', blank=True, help_text='Link ảnh hoặc để trống')
    author = models.CharField(verbose_name='Tác giả', max_length=100, default='Bệnh viện Đại học Việt Nhật')
    is_published = models.BooleanField(verbose_name='Đã đăng bài', default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Bài viết tin tức'
        verbose_name_plural = 'Bài viết tin tức'
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class ContactRequest(models.Model):
    fullname = models.CharField(verbose_name='Họ và tên', max_length=100)
    phone = models.CharField(verbose_name='Số điện thoại', max_length=15)
    email = models.EmailField(verbose_name='Email', blank=True)
    subject = models.CharField(verbose_name='Chủ đề cần tư vấn', max_length=150)
    message = models.TextField(verbose_name='Nội dung lời nhắn')
    is_processed = models.BooleanField(verbose_name='Đã xử lý', default=False)
    admin_notes = models.TextField(verbose_name='Ghi chú admin', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Yêu cầu liên hệ'
        verbose_name_plural = 'Yêu cầu liên hệ'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.fullname} - {self.subject} ({'Đã xử lý' if self.is_processed else 'Chờ xử lý'})"


