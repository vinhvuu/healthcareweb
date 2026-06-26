from django.contrib import admin
from django.utils.html import format_html
from .models import Specialty, Doctor, DoctorSchedule, Booking, MedicalService, TestResult, TestResultDetail, NewsCategory, NewsPost, ContactRequest

# Customize Admin Site Headers
admin.site.site_header = "BỆNH VIỆN ĐẠI HỌC VIỆT NHẬT - TRANG QUẢN TRỊ"
admin.site.site_title = "Quản trị Bệnh viện Đại học Việt Nhật"
admin.site.index_title = "Hệ thống quản lý đặt lịch và dịch vụ y tế"

@admin.register(Specialty)
class SpecialtyAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'icon_class', 'get_doctor_count')
    search_fields = ('name', 'description')
    ordering = ('id',)

    def get_doctor_count(self, obj):
        return obj.doctors.count()
    get_doctor_count.short_description = 'Số lượng Bác sĩ'


class DoctorScheduleInline(admin.TabularInline):
    model = DoctorSchedule
    extra = 3
    fields = ('date', 'time_slot', 'is_available')
    ordering = ('date', 'time_slot')


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ('get_fullname', 'get_username', 'specialty', 'room_number', 'consulting_fee', 'is_active')
    list_filter = ('specialty', 'is_active')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'room_number')
    ordering = ('specialty',)
    inlines = [DoctorScheduleInline]
    actions = ['generate_schedules']

    @admin.action(description='Tạo lịch khám trống cho 7 ngày tới (trừ Chủ nhật)')
    def generate_schedules(self, request, queryset):
        import datetime
        from django.contrib import messages
        
        today = datetime.date.today()
        slots = ['08:00 - 09:00', '09:00 - 10:00', '10:00 - 11:00', '11:00 - 12:00', '13:30 - 14:30', '14:30 - 15:30', '15:30 - 16:30']
        
        created_count = 0
        for doctor in queryset:
            for day_offset in range(1, 8):
                date = today + datetime.timedelta(days=day_offset)
                # Don't schedule on Sundays (weekday = 6)
                if date.weekday() == 6:
                    continue
                
                for slot in slots:
                    _, created = DoctorSchedule.objects.get_or_create(
                        doctor=doctor,
                        date=date,
                        time_slot=slot,
                        defaults={'is_available': True}
                    )
                    if created:
                        created_count += 1
                        
        self.message_user(
            request, 
            f"Đã tạo thành công {created_count} khung giờ khám mới cho các bác sĩ đã chọn.",
            messages.SUCCESS
        )

    def get_fullname(self, obj):
        return obj.user.get_full_name() or obj.user.username
    get_fullname.short_description = 'Họ và tên Bác sĩ'

    def get_username(self, obj):
        return obj.user.username
    get_username.short_description = 'Tên tài khoản'


@admin.register(DoctorSchedule)
class DoctorScheduleAdmin(admin.ModelAdmin):
    list_display = ('doctor', 'date', 'time_slot', 'is_available')
    list_filter = ('date', 'time_slot', 'is_available', 'doctor')
    search_fields = ('doctor__user__first_name', 'doctor__user__last_name', 'doctor__user__username')
    list_editable = ('is_available',)
    ordering = ('date', 'time_slot')


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient_fullname', 'doctor', 'get_date', 'get_time_slot', 'status', 'status_badge', 'quick_actions', 'created_at')
    list_filter = ('status', 'schedule__date', 'doctor')
    search_fields = ('patient_fullname', 'patient_phone', 'doctor__user__first_name', 'doctor__user__last_name')
    list_editable = ('status',)
    actions = ['make_confirmed', 'make_completed', 'make_cancelled']
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('Thông tin bệnh nhân', {
            'fields': ('patient', 'patient_fullname', 'patient_phone', 'patient_dob', 'patient_gender')
        }),
        ('Thông tin lịch khám', {
            'fields': ('doctor', 'schedule', 'symptoms_description')
        }),
        ('Trạng thái & Hủy lịch', {
            'fields': ('status', 'cancellation_reason')
        }),
        ('Thông tin thời gian hệ thống', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path('<int:booking_id>/confirm/', self.admin_site.admin_view(self.confirm_booking), name='booking-confirm'),
            path('<int:booking_id>/cancel/', self.admin_site.admin_view(self.cancel_booking), name='booking-cancel'),
        ]
        return custom_urls + urls

    def confirm_booking(self, request, booking_id):
        from django.shortcuts import redirect
        from django.contrib import messages
        booking = self.get_object(request, booking_id)
        if booking and booking.status != 'confirmed':
            booking.status = 'confirmed'
            booking.save()
            messages.success(request, f"Đã xác nhận lịch hẹn #{booking.id} thành công.")
        return redirect('admin:appointments_booking_changelist')

    def cancel_booking(self, request, booking_id):
        from django.shortcuts import redirect
        from django.contrib import messages
        booking = self.get_object(request, booking_id)
        if booking and booking.status != 'cancelled':
            booking.status = 'cancelled'
            booking.cancellation_reason = "Admin hủy lịch hẹn."
            booking.save()
            messages.warning(request, f"Đã hủy lịch hẹn #{booking.id} thành công và giải phóng khung giờ khám.")
        return redirect('admin:appointments_booking_changelist')

    def quick_actions(self, obj):
        if obj.status == 'pending':
            return format_html(
                '<a class="button" style="background-color: #4caf50; color: white; padding: 4px 8px; border-radius: 4px; font-weight: bold; margin-right: 5px; text-decoration: none; font-size: 11px; white-space: nowrap;" href="{}/confirm/">Xác nhận</a>'
                '<a class="button" style="background-color: #f44336; color: white; padding: 4px 8px; border-radius: 4px; font-weight: bold; text-decoration: none; font-size: 11px; white-space: nowrap;" href="{}/cancel/">Hủy</a>',
                obj.id, obj.id
            )
        elif obj.status == 'confirmed':
            return format_html(
                '<a class="button" style="background-color: #f44336; color: white; padding: 4px 8px; border-radius: 4px; font-weight: bold; text-decoration: none; font-size: 11px; white-space: nowrap;" href="{}/cancel/">Hủy lịch</a>',
                obj.id
            )
        return '-'
    quick_actions.short_description = 'Thao tác nhanh'

    def get_date(self, obj):
        return obj.schedule.date if obj.schedule else '-'
    get_date.short_description = 'Ngày khám'

    def get_time_slot(self, obj):
        return obj.schedule.time_slot if obj.schedule else '-'
    get_time_slot.short_description = 'Giờ khám'

    def status_badge(self, obj):
        colors = {
            'pending': '#ff9800',     # Orange
            'confirmed': '#4caf50',   # Green
            'completed': '#2196f3',   # Blue
            'cancelled': '#f44336'    # Red
        }
        labels = {
            'pending': 'Chờ xác nhận',
            'confirmed': 'Đã xác nhận',
            'completed': 'Đã khám xong',
            'cancelled': 'Đã hủy'
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 4px 8px; border-radius: 4px; font-weight: bold; font-size: 11px; white-space: nowrap;">{}</span>',
            colors.get(obj.status, '#777'),
            labels.get(obj.status, obj.get_status_display())
        )
    status_badge.short_description = 'Nhãn Trạng thái'
    status_badge.admin_order_field = 'status'

    @admin.action(description='Xác nhận các lịch khám đã chọn')
    def make_confirmed(self, request, queryset):
        updated = 0
        for booking in queryset:
            if booking.status != 'confirmed':
                booking.status = 'confirmed'
                booking.save(update_fields=['status'])
                updated += 1
        self.message_user(request, f'Đã xác nhận thành công {updated} lịch hẹn khám.')

    @admin.action(description='Hoàn thành các lịch khám đã chọn')
    def make_completed(self, request, queryset):
        updated = 0
        for booking in queryset:
            if booking.status != 'completed':
                booking.status = 'completed'
                booking.save(update_fields=['status'])
                updated += 1
        self.message_user(request, f'Đã đánh dấu hoàn thành {updated} lịch hẹn khám.')

    @admin.action(description='Hủy các lịch khám đã chọn')
    def make_cancelled(self, request, queryset):
        updated = 0
        for booking in queryset:
            if booking.status != 'cancelled':
                booking.status = 'cancelled'
                booking.save(update_fields=['status'])
                updated += 1
        self.message_user(request, f'Đã hủy thành công {updated} lịch hẹn khám.')


@admin.register(MedicalService)
class MedicalServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'is_active')
    list_filter = ('category', 'is_active')
    search_fields = ('name', 'description')
    list_editable = ('price', 'is_active')
    ordering = ('category', 'name')


class TestResultDetailInline(admin.TabularInline):
    model = TestResultDetail
    extra = 3
    fields = ('test_name', 'result_value', 'reference_range', 'unit', 'status')


@admin.register(TestResult)
class TestResultAdmin(admin.ModelAdmin):
    list_display = ('test_code', 'patient_name', 'patient_phone', 'test_date', 'doctor_name')
    search_fields = ('test_code', 'patient_name', 'patient_phone', 'doctor_name')
    list_filter = ('test_date',)
    ordering = ('-test_date',)
    inlines = [TestResultDetailInline]


@admin.register(NewsCategory)
class NewsCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(NewsPost)
class NewsPostAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'author', 'is_published', 'created_at')
    list_filter = ('category', 'is_published', 'created_at')
    search_fields = ('title', 'summary', 'content', 'author')
    prepopulated_fields = {'slug': ('title',)}
    list_editable = ('is_published',)
    ordering = ('-created_at',)


@admin.register(ContactRequest)
class ContactRequestAdmin(admin.ModelAdmin):
    list_display = ('fullname', 'phone', 'subject', 'is_processed', 'created_at')
    list_filter = ('is_processed', 'created_at')
    search_fields = ('fullname', 'phone', 'subject', 'message', 'admin_notes')
    list_editable = ('is_processed',)
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)
