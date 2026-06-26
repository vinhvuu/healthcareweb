from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import RegistrationForm, UserForm, ProfileForm

def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            import random
            import time
            from django.core.mail import send_mail
            from django.conf import settings
            
            # Generate 6-digit OTP
            otp = f"{random.randint(100000, 999999)}"
            
            # Serialize date_of_birth to string
            reg_data = form.cleaned_data.copy()
            if reg_data.get('date_of_birth'):
                reg_data['date_of_birth'] = reg_data['date_of_birth'].strftime('%Y-%m-%d')
                
            # Store registration data and OTP in session
            request.session['registration_data'] = reg_data
            request.session['registration_otp'] = otp
            request.session['registration_otp_expiry'] = time.time() + 300 # 5 minutes
            
            # Send OTP email
            subject = 'Mã OTP xác nhận đăng ký tài khoản - Bệnh viện Đại học Việt Nhật'
            message = f'Chào bạn,\n\nMã OTP xác nhận đăng ký tài khoản của bạn tại Bệnh viện Đại học Việt Nhật là: {otp}\n\nMã này có hiệu lực trong 5 phút. Vui lòng không chia sẻ mã này với bất kỳ ai.\n\nTrân trọng,\nHệ thống quản lý đặt lịch VJU Hospital.'
            try:
                send_mail(
                    subject,
                    message,
                    settings.DEFAULT_FROM_EMAIL or 'noreply@vjuhospital.edu.vn',
                    [reg_data['email']],
                    fail_silently=False,
                )
                import os
                with open(os.path.join(settings.BASE_DIR, 'otp.txt'), 'w', encoding='utf-8') as f:
                    f.write(f"Mã OTP đăng ký tài khoản của bạn là: {otp}\n")
                
                if settings.DEBUG:
                    messages.success(request, f'Một mã OTP đã được gửi tới email của bạn (Chế độ thử nghiệm: Mã OTP của bạn là: {otp})')
                else:
                    messages.success(request, 'Một mã OTP đã được gửi tới email của bạn. Vui lòng kiểm tra và nhập mã xác nhận.')
                return redirect('verify_otp')
            except Exception as e:
                messages.error(request, f'Không thể gửi email OTP. Lỗi: {str(e)}')
        else:
            messages.error(request, 'Đăng ký thất bại. Vui lòng kiểm tra lại thông tin.')
    else:
        form = RegistrationForm()
    return render(request, 'accounts/register.html', {'form': form})


def verify_otp_view(request):
    import time
    reg_data = request.session.get('registration_data')
    otp = request.session.get('registration_otp')
    expiry = request.session.get('registration_otp_expiry')
    
    if not reg_data or not otp or not expiry:
        messages.error(request, 'Không tìm thấy thông tin đăng ký. Vui lòng thực hiện đăng ký lại.')
        return redirect('register')
        
    if request.method == 'POST':
        user_otp = request.POST.get('otp', '').strip()
        
        if time.time() > expiry:
            messages.error(request, 'Mã OTP của bạn đã hết hạn. Vui lòng thực hiện đăng ký lại.')
            # Clear session
            request.session.pop('registration_data', None)
            request.session.pop('registration_otp', None)
            request.session.pop('registration_otp_expiry', None)
            return redirect('register')
            
        if user_otp == otp:
            # OTP is correct! Save the user and profile
            from django.contrib.auth.models import User
            import datetime
            
            try:
                user = User.objects.create_user(
                    username=reg_data['username'],
                    email=reg_data['email'],
                    password=reg_data['password'],
                    first_name=reg_data['first_name'],
                    last_name=reg_data['last_name']
                )
                profile = user.profile
                profile.role = 'patient'
                profile.phone_number = reg_data.get('phone_number')
                if reg_data.get('date_of_birth'):
                    profile.date_of_birth = datetime.datetime.strptime(reg_data['date_of_birth'], '%Y-%m-%d').date()
                profile.gender = reg_data.get('gender')
                profile.address = reg_data.get('address')
                profile.save()
                
                # Auto login
                login(request, user)
                
                # Clear session
                request.session.pop('registration_data', None)
                request.session.pop('registration_otp', None)
                request.session.pop('registration_otp_expiry', None)
                
                messages.success(request, 'Đăng ký tài khoản thành công và xác thực hoàn tất!')
                return redirect('home')
            except Exception as e:
                messages.error(request, f'Có lỗi xảy ra khi tạo tài khoản: {str(e)}')
                return redirect('register')
        else:
            messages.error(request, 'Mã OTP nhập vào không chính xác. Vui lòng thử lại.')
            
    return render(request, 'accounts/verify_otp.html', {'email': reg_data['email']})


def resend_otp_view(request):
    import random
    import time
    from django.core.mail import send_mail
    from django.conf import settings
    
    reg_data = request.session.get('registration_data')
    if not reg_data:
        messages.error(request, 'Không tìm thấy thông tin đăng ký. Vui lòng đăng ký lại.')
        return redirect('register')
        
    # Generate new OTP
    otp = f"{random.randint(100000, 999999)}"
    request.session['registration_otp'] = otp
    request.session['registration_otp_expiry'] = time.time() + 300 # 5 minutes
    
    # Send email
    subject = 'Gửi lại mã OTP đăng ký tài khoản - Bệnh viện Đại học Việt Nhật'
    message = f'Chào bạn,\n\nMã OTP mới xác nhận đăng ký tài khoản của bạn tại Bệnh viện Đại học Việt Nhật là: {otp}\n\nMã này có hiệu lực trong 5 phút. Vui lòng không chia sẻ mã này với bất kỳ ai.\n\nTrân trọng,\nHệ thống quản lý đặt lịch VJU Hospital.'
    try:
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL or 'noreply@vjuhospital.edu.vn',
            [reg_data['email']],
            fail_silently=False,
        )
        import os
        with open(os.path.join(settings.BASE_DIR, 'otp.txt'), 'w', encoding='utf-8') as f:
            f.write(f"Mã OTP đăng ký tài khoản của bạn là: {otp}\n")
            
        if settings.DEBUG:
            messages.success(request, f'Đã gửi lại mã OTP mới tới email của bạn (Chế độ thử nghiệm: Mã OTP của bạn là: {otp})')
        else:
            messages.success(request, 'Đã gửi lại mã OTP mới tới email của bạn. Vui lòng kiểm tra.')
    except Exception as e:
        messages.error(request, f'Không thể gửi lại email OTP. Lỗi: {str(e)}')
        
    return redirect('verify_otp')

def login_view(request):
    if request.user.is_authenticated:
        # Redirect based on role
        if request.user.profile.role == 'doctor':
            return redirect('doctor_dashboard')
        return redirect('patient_dashboard')
        
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Chào mừng {user.get_full_name() or user.username} đã quay trở lại!')
                # Redirect based on role
                if user.profile.role == 'doctor':
                    return redirect('doctor_dashboard')
                elif user.profile.role == 'admin' or user.is_staff:
                    return redirect('/admin/')
                else:
                    next_url = request.GET.get('next')
                    if next_url:
                        return redirect(next_url)
                    return redirect('patient_dashboard')
        else:
            messages.error(request, 'Tên đăng nhập hoặc mật khẩu không chính xác.')
    else:
        form = AuthenticationForm()
    return render(request, 'accounts/login.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.info(request, 'Bạn đã đăng xuất khỏi hệ thống.')
    return redirect('home')

@login_required
def profile_view(request):
    user = request.user
    profile = user.profile
    
    if request.method == 'POST':
        user_form = UserForm(request.POST, instance=user)
        profile_form = ProfileForm(request.POST, instance=profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Cập nhật thông tin cá nhân thành công!')
            return redirect('profile')
        else:
            messages.error(request, 'Cập nhật thất bại. Vui lòng kiểm tra lại thông tin.')
    else:
        user_form = UserForm(instance=user)
        profile_form = ProfileForm(instance=profile)
        
    return render(request, 'accounts/profile.html', {
        'user_form': user_form,
        'profile_form': profile_form
    })

