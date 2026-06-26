from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db import transaction
from django.db.models import Q
from django.core.exceptions import ValidationError
from .models import (
    Specialty, Doctor, DoctorSchedule, Booking,
    MedicalService, TestResult, TestResultDetail,
    NewsCategory, NewsPost, ContactRequest
)
from .forms import BookingForm, ContactRequestForm, LabLookupForm, DoctorTestResultForm, TestResultDetailFormSet
from accounts.models import UserProfile

def home_view(request):
    specialties = Specialty.objects.all()
    featured_doctors = Doctor.objects.filter(is_active=True)[:4]
    latest_news = NewsPost.objects.filter(is_published=True)[:3]
    
    # Quick statistics
    stats = {
        'specialties_count': Specialty.objects.count(),
        'doctors_count': Doctor.objects.filter(is_active=True).count(),
        'bookings_count': Booking.objects.exclude(status='cancelled').count(),
    }
    
    return render(request, 'home.html', {
        'specialties': specialties,
        'featured_doctors': featured_doctors,
        'latest_news': latest_news,
        'stats': stats
    })


def doctor_list_view(request):
    query = request.GET.get('q', '')
    specialty_id = request.GET.get('specialty', '')
    
    doctors = Doctor.objects.filter(is_active=True)
    specialties = Specialty.objects.all()
    
    if query:
        doctors = doctors.filter(
            Q(user__first_name__icontains=query) | 
            Q(user__last_name__icontains=query) |
            Q(biography__icontains=query) |
            Q(qualifications__icontains=query)
        )
        
    if specialty_id:
        doctors = doctors.filter(specialty_id=specialty_id)
        
    return render(request, 'appointments/doctor_list.html', {
        'doctors': doctors,
        'specialties': specialties,
        'query': query,
        'selected_specialty': int(specialty_id) if specialty_id.isdigit() else ''
    })


def doctor_detail_view(request, pk):
    doctor = get_object_or_404(Doctor, pk=pk, is_active=True)
    
    # Get all available schedules from today onwards
    today = timezone.now().date()
    schedules = doctor.schedules.filter(date__gte=today, is_available=True).order_by('date', 'time_slot')
    
    # Group schedules by date in python
    grouped_schedules = {}
    for s in schedules:
        grouped_schedules.setdefault(s.date, []).append(s)
        
    return render(request, 'appointments/doctor_detail.html', {
        'doctor': doctor,
        'grouped_schedules': grouped_schedules
    })


@login_required
def booking_create_view(request, schedule_id):
    # Ensure patient role
    if request.user.profile.role != 'patient' and not request.user.is_superuser:
        messages.error(request, 'Tài khoản Bác sĩ không thể thực hiện đặt lịch khám bệnh.')
        return redirect('home')
        
    schedule = get_object_or_404(DoctorSchedule, pk=schedule_id)
    
    # Double check if slot is still available
    if not schedule.is_available:
        messages.error(request, 'Khung giờ khám này đã được đặt bởi người khác. Vui lòng chọn giờ khác.')
        return redirect('doctor_detail', pk=schedule.doctor.id)
        
    # Check if schedule date is in the past
    if schedule.date < timezone.now().date():
        messages.error(request, 'Không thể đặt lịch hẹn khám ở quá khứ.')
        return redirect('doctor_detail', pk=schedule.doctor.id)

    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            try:
                # Use a transaction to prevent race conditions
                with transaction.atomic():
                    # Re-fetch schedule with lock
                    locked_schedule = DoctorSchedule.objects.select_for_update().get(pk=schedule_id)
                    if not locked_schedule.is_available:
                        raise ValidationError('Khung giờ đã bị đặt.')
                        
                    booking = form.save(commit=False)
                    booking.patient = request.user
                    booking.doctor = schedule.doctor
                    booking.schedule = locked_schedule
                    booking.status = 'pending'
                    booking.save()
                    
                messages.success(request, f'Đặt lịch khám thành công với bác sĩ {schedule.doctor.user.get_full_name()}!')
                return redirect('patient_dashboard')
            except Exception as e:
                messages.error(request, 'Có lỗi xảy ra hoặc khung giờ đã bị đặt mất. Vui lòng thử lại.')
                return redirect('doctor_detail', pk=schedule.doctor.id)
        else:
            messages.error(request, 'Thông tin đăng ký khám không hợp lệ. Vui lòng kiểm tra lại.')
    else:
        # Pre-fill patient form details with user profile data if available
        initial_data = {
            'patient_fullname': request.user.get_full_name() or request.user.username,
            'patient_phone': request.user.profile.phone_number or '',
            'patient_dob': request.user.profile.date_of_birth or None,
            'patient_gender': request.user.profile.gender or 'male'
        }
        form = BookingForm(initial=initial_data)
        
    return render(request, 'appointments/booking_confirm.html', {
        'form': form,
        'schedule': schedule
    })


@login_required
def patient_dashboard_view(request):
    if request.user.profile.role != 'patient' and not request.user.is_superuser:
        messages.error(request, 'Trang này chỉ dành cho bệnh nhân.')
        return redirect('doctor_dashboard')
        
    bookings = Booking.objects.filter(patient=request.user).select_related('doctor', 'doctor__user', 'doctor__specialty', 'schedule')
    
    upcoming_bookings = bookings.filter(status__in=['pending', 'confirmed']).order_by('schedule__date', 'schedule__time_slot')
    history_bookings = bookings.filter(status__in=['completed', 'cancelled']).order_by('-schedule__date')
    
    return render(request, 'appointments/patient_dashboard.html', {
        'upcoming_bookings': upcoming_bookings,
        'history_bookings': history_bookings
    })


@login_required
def doctor_dashboard_view(request):
    # Ensure doctor role
    try:
        doctor = request.user.doctor_profile
    except Doctor.DoesNotExist:
        messages.error(request, 'Tài khoản của bạn chưa được liên kết với hồ sơ bác sĩ. Vui lòng liên hệ Admin.')
        return redirect('patient_dashboard')
        
    if request.user.profile.role != 'doctor':
        messages.error(request, 'Trang này chỉ dành cho bác sĩ.')
        return redirect('patient_dashboard')
        
    bookings = Booking.objects.filter(doctor=doctor).select_related('patient', 'patient__profile', 'schedule').order_by('schedule__date', 'schedule__time_slot')
    
    # Filter bookings for convenient view tabs
    pending_bookings = bookings.filter(status='pending')
    confirmed_bookings = bookings.filter(status='confirmed')
    completed_bookings = bookings.filter(status='completed')
    cancelled_bookings = bookings.filter(status='cancelled')
    
    return render(request, 'appointments/doctor_dashboard.html', {
        'doctor': doctor,
        'pending_bookings': pending_bookings,
        'confirmed_bookings': confirmed_bookings,
        'completed_bookings': completed_bookings,
        'cancelled_bookings': cancelled_bookings
    })


@login_required
def booking_action_view(request, pk, action):
    booking = get_object_or_404(Booking, pk=pk)
    user_role = request.user.profile.role
    
    # Permission checks
    if user_role == 'patient':
        # Patient can only cancel their own pending bookings within 30 minutes of creation
        if booking.patient != request.user:
            messages.error(request, 'Bạn không có quyền thao tác trên lịch hẹn này.')
            return redirect('patient_dashboard')
        if action != 'cancel':
            messages.error(request, 'Hành động không hợp lệ.')
            return redirect('patient_dashboard')
            
        elapsed = timezone.now() - booking.created_at
        if booking.status != 'pending' or elapsed.total_seconds() > 1800:
            messages.error(request, 'Đã quá thời hạn 30 phút đếm ngược để tự động xác nhận, hoặc lịch đã được xử lý. Bạn không thể tự hủy lịch khám này.')
            return redirect('patient_dashboard')
            
    elif user_role == 'doctor':
        # Doctor can confirm, complete, or cancel booking for their own profile
        if booking.doctor.user != request.user:
            messages.error(request, 'Bạn không có quyền thao tác trên lịch hẹn này.')
            return redirect('doctor_dashboard')
        if action not in ['confirm', 'complete', 'cancel']:
            messages.error(request, 'Hành động không hợp lệ.')
            return redirect('doctor_dashboard')
    else:
        # Admins or staff
        if not request.user.is_staff:
            messages.error(request, 'Bạn không có quyền thao tác.')
            return redirect('home')

    # Execute action
    if action == 'confirm':
        if booking.status == 'pending':
            booking.status = 'confirmed'
            booking.save(update_fields=['status'])
            messages.success(request, 'Đã xác nhận lịch hẹn khám.')
        else:
            messages.warning(request, 'Chỉ có thể xác nhận lịch hẹn ở trạng thái chờ.')
            
    elif action == 'complete':
        if booking.status == 'confirmed':
            booking.status = 'completed'
            booking.save(update_fields=['status'])
            messages.success(request, 'Đã đánh dấu hoàn thành ca khám bệnh.')
        else:
            messages.warning(request, 'Chỉ có thể hoàn thành lịch hẹn đã xác nhận.')
            
    elif action == 'cancel':
        reason = request.POST.get('cancellation_reason', 'Người dùng yêu cầu hủy.')
        if booking.status in ['pending', 'confirmed']:
            booking.status = 'cancelled'
            booking.cancellation_reason = reason
            booking.save() # This automatically releases the schedule slot in models.py
            messages.success(request, 'Đã hủy lịch hẹn khám thành công và giải phóng khung giờ.')
        else:
            messages.warning(request, 'Lịch khám này không ở trạng thái có thể hủy.')
            
    # Redirect back to appropriate dashboard
    if user_role == 'doctor':
        return redirect('doctor_dashboard')
    return redirect('patient_dashboard')


def custom_404_view(request, exception):
    return render(request, '404.html', status=404)


def custom_500_view(request):
    return render(request, '500.html', status=500)


def lab_lookup_view(request):
    form = LabLookupForm()
    result = None
    searched = False
    
    if 'test_code' in request.GET and 'patient_phone' in request.GET:
        form = LabLookupForm(request.GET)
        if form.is_valid():
            test_code = form.cleaned_data['test_code'].strip()
            patient_phone = form.cleaned_data['patient_phone'].strip()
            try:
                result = TestResult.objects.get(test_code__iexact=test_code, patient_phone__contains=patient_phone)
            except TestResult.DoesNotExist:
                messages.error(request, 'Không tìm thấy kết quả xét nghiệm phù hợp với thông tin đã nhập.')
            searched = True
            
    return render(request, 'appointments/lab_lookup.html', {
        'form': form,
        'result': result,
        'searched': searched
    })


def service_prices_view(request):
    query = request.GET.get('q', '')
    category = request.GET.get('category', '')
    services = MedicalService.objects.filter(is_active=True)
    
    if query:
        services = services.filter(Q(name__icontains=query) | Q(description__icontains=query))
    if category:
        services = services.filter(category=category)
        
    categories = MedicalService.CATEGORY_CHOICES
    
    return render(request, 'appointments/service_prices.html', {
        'services': services,
        'categories': categories,
        'query': query,
        'selected_category': category
    })


def news_list_view(request):
    query = request.GET.get('q', '')
    category_slug = request.GET.get('category', '')
    posts = NewsPost.objects.filter(is_published=True)
    categories = NewsCategory.objects.all()
    
    if query:
        posts = posts.filter(Q(title__icontains=query) | Q(summary__icontains=query) | Q(content__icontains=query))
    if category_slug:
        posts = posts.filter(category__slug=category_slug)
        
    return render(request, 'appointments/news_list.html', {
        'posts': posts,
        'categories': categories,
        'query': query,
        'selected_category': category_slug
    })


def news_detail_view(request, slug):
    post = get_object_or_404(NewsPost, slug=slug, is_published=True)
    recent_posts = NewsPost.objects.filter(is_published=True).exclude(id=post.id)[:3]
    return render(request, 'appointments/news_detail.html', {
        'post': post,
        'recent_posts': recent_posts
    })


def about_view(request):
    return render(request, 'appointments/about.html')


def contact_view(request):
    if request.method == 'POST':
        form = ContactRequestForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Cảm ơn bạn! Yêu cầu tư vấn của bạn đã được gửi thành công. Chúng tôi sẽ liên hệ lại sớm nhất.')
            return redirect('contact')
        else:
            messages.error(request, 'Gửi yêu cầu thất bại. Vui lòng kiểm tra lại thông tin.')
    else:
        form = ContactRequestForm()
        
    return render(request, 'appointments/contact.html', {
        'form': form
    })


@login_required
def doctor_test_result_view(request, booking_id):
    # Ensure role is doctor
    try:
        doctor = request.user.doctor_profile
    except Doctor.DoesNotExist:
        messages.error(request, 'Tài khoản của bạn chưa được liên kết với hồ sơ bác sĩ. Vui lòng liên hệ Admin.')
        return redirect('home')
        
    if request.user.profile.role != 'doctor':
        messages.error(request, 'Trang này chỉ dành cho bác sĩ.')
        return redirect('home')
        
    booking = get_object_or_404(Booking, pk=booking_id, doctor=doctor)
    
    # Try to get existing test result
    test_result = None
    try:
        test_result = booking.test_result
    except Exception:
        pass
        
    if request.method == 'POST':
        form = DoctorTestResultForm(request.POST, instance=test_result)
        # We need to save the main test result first before validating formset since formset needs its instance
        if form.is_valid():
            test_res = form.save(commit=False)
            test_res.booking = booking
            test_res.patient_name = booking.patient_fullname
            test_res.patient_phone = booking.patient_phone
            test_res.patient_dob = booking.patient_dob
            test_res.doctor_name = f"BS. {booking.doctor.user.get_full_name() or booking.doctor.user.username}"
            test_res.save()
            
            formset = TestResultDetailFormSet(request.POST, instance=test_res)
            if formset.is_valid():
                formset.save()
                messages.success(request, 'Đã cập nhật kết quả xét nghiệm thành công!')
                return redirect('doctor_dashboard')
            else:
                messages.error(request, 'Chi tiết chỉ số xét nghiệm không hợp lệ. Vui lòng kiểm tra lại.')
        else:
            messages.error(request, 'Thông tin kết quả xét nghiệm không hợp lệ. Vui lòng kiểm tra lại.')
    else:
        initial_data = {}
        if not test_result:
            # Auto-suggest test code based on booking ID
            initial_data['test_code'] = f"VJU-2026-{booking.id:04d}"
            initial_data['diagnosis'] = booking.symptoms_description
        form = DoctorTestResultForm(instance=test_result, initial=initial_data)
        formset = TestResultDetailFormSet(instance=test_result)
        
    return render(request, 'appointments/doctor_test_result.html', {
        'form': form,
        'formset': formset,
        'booking': booking,
        'test_result': test_result
    })
