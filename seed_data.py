import os
import django
import datetime

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'healthcare_booking.settings')
django.setup()

from django.contrib.auth.models import User
from accounts.models import UserProfile
from appointments.models import (
    Specialty, Doctor, DoctorSchedule, MedicalService,
    TestResult, TestResultDetail, NewsCategory, NewsPost
)

def seed():
    print("Bắt đầu seeding dữ liệu Bệnh viện Đại học Việt Nhật...")
    
    # 1. Tạo Superuser Admin
    if not User.objects.filter(username='admin').exists():
        admin = User.objects.create_superuser('admin', 'admin@vjuhospital.edu.vn', 'admin123')
        admin.first_name = 'Quản trị'
        admin.last_name = 'Hệ thống'
        admin.save()
        profile = admin.profile
        profile.role = 'admin'
        profile.phone_number = '0987654321'
        profile.save()
        print("-> Đã tạo tài khoản Admin: admin / admin123")
    else:
        print("-> Tài khoản Admin đã tồn tại")
        
    # 2. Tạo Chuyên khoa (Specialties)
    specs_data = [
        {
            'name': 'Trung Tâm Tiêu Hóa VJU',
            'icon_class': 'fa-crutch',
            'description': 'Chuyên nội soi dạ dày, đại tràng không đau bằng công nghệ NBI Nhật Bản. Tầm soát ung thư sớm, cắt polyp đường tiêu hóa.'
        },
        {
            'name': 'Nhi khoa',
            'icon_class': 'fa-baby',
            'description': 'Khám Nhi, tư vấn phát triển dinh dưỡng toàn diện, tiêm chủng phòng bệnh cho trẻ dưới sự chăm sóc của các chuyên gia Bạch Mai.'
        },
        {
            'name': 'Chẩn Đoán Hình Ảnh',
            'icon_class': 'fa-x-ray',
            'description': 'Cung cấp kết quả chẩn đoán chính xác thông qua chụp MRI 1.5 Tesla, CT 16 dãy, X-Quang, siêu âm Doppler màu thế hệ mới.'
        },
        {
            'name': 'Sản Phụ khoa – Hiếm muộn',
            'icon_class': 'fa-person-pregnant',
            'description': 'Quản lý thai kỳ, điều trị các bệnh phụ khoa, tư vấn chăm sóc sức khỏe sinh sản, hiếm muộn vợ chồng.'
        },
        {
            'name': 'Chuyên khoa Tuyến giáp',
            'icon_class': 'fa-stethoscope',
            'description': 'Khám chuyên sâu, siêu âm tầm soát ung thư tuyến giáp và can thiệp điều trị bướu nhân không cần phẫu thuật.'
        },
        {
            'name': 'Nam học',
            'icon_class': 'fa-mars',
            'description': 'Khám điều trị các bệnh nam khoa, rối loạn sinh lý, vô sinh nam cùng các chuyên gia hàng đầu tuyến trung ương.'
        }
    ]
    
    specialties = {}
    for spec in specs_data:
        s, created = Specialty.objects.get_or_create(
            name=spec['name'],
            defaults={'icon_class': spec['icon_class'], 'description': spec['description']}
        )
        specialties[spec['name']] = s
        if created:
            print(f"-> Đã tạo chuyên khoa: {s.name}")
            
    # 3. Tạo Bác sĩ (Doctors)
    doctors_data = [
        {
            'username': 'bs_kien',
            'first_name': 'Kiên',
            'last_name': 'TS. BS Nguyễn Trung',
            'email': 'kien.nguyen@vjuhospital.edu.vn',
            'password': 'doctor123',
            'specialty': specialties['Nhi khoa'],
            'qualifications': 'Tiến sĩ - Bác sĩ Nhi khoa, nguyên phó khoa Nhi BV Bạch Mai',
            'room_number': 'Phòng 201 - Tầng 2',
            'consulting_fee': 300000,
            'biography': 'TS. BS Nguyễn Trung Kiên có trên 20 năm kinh nghiệm trong lĩnh vực Nhi khoa tại Bệnh viện Bạch Mai. Chuyên sâu về bệnh lý hô hấp, rối loạn dinh dưỡng và sự phát triển thể chất của trẻ nhỏ.'
        },
        {
            'username': 'bs_hung',
            'first_name': 'Hưng',
            'last_name': 'ThS. BS Trần Quang',
            'email': 'hung.tran@vjuhospital.edu.vn',
            'password': 'doctor123',
            'specialty': specialties['Trung Tâm Tiêu Hóa VJU'],
            'qualifications': 'Thạc sĩ - Bác sĩ nội trú Đại học Y Hà Nội',
            'room_number': 'Phòng 102 - Tầng 1',
            'consulting_fee': 250000,
            'biography': 'ThS. BS Trần Quang Hưng là chuyên gia chẩn đoán nội soi tiêu hóa, đã thực hiện thành công hàng nghìn ca can thiệp cắt polyp dạ dày, đại tràng thông qua phương pháp nội soi dải tần hẹp NBI.'
        },
        {
            'username': 'bs_chi',
            'first_name': 'Chi',
            'last_name': 'ThS. BS Trần Nguyễn Khánh',
            'email': 'chi.tran@vjuhospital.edu.vn',
            'password': 'doctor123',
            'specialty': specialties['Chẩn Đoán Hình Ảnh'],
            'qualifications': 'Thạc sĩ - Bác sĩ nội trú Chẩn đoán hình ảnh',
            'room_number': 'Phòng chụp MRI - Tầng 1',
            'consulting_fee': 200000,
            'biography': 'ThS. BS Trần Nguyễn Khánh Chi là chuyên gia về kỹ thuật chẩn đoán hình ảnh MRI 1.5 Tesla và CT 16 dãy. Chuyên chẩn đoán hình ảnh sọ não, mạch máu và ổ bụng.'
        },
        {
            'username': 'bs_thanh',
            'first_name': 'Thanh',
            'last_name': 'BSCKII Trương Thị',
            'email': 'thanh.truong@vjuhospital.edu.vn',
            'password': 'doctor123',
            'specialty': specialties['Chẩn Đoán Hình Ảnh'],
            'qualifications': 'Bác sĩ CKII - Bác sĩ Nội trú CĐHA',
            'room_number': 'Phòng Siêu âm 1 - Tầng 1',
            'consulting_fee': 200000,
            'biography': 'Bác sĩ CKII Trương Thị Thanh có kinh nghiệm lâu năm về siêu âm Doppler tim mạch và siêu âm đàn hồi mô tuyến giáp, tuyến vú phát hiện sớm ung thư.'
        },
        {
            'username': 'bs_cuong',
            'first_name': 'Cương',
            'last_name': 'TS. BS Nguyễn Ngọc',
            'email': 'cuong.nguyen@vjuhospital.edu.vn',
            'password': 'doctor123',
            'specialty': specialties['Chuyên khoa Tuyến giáp'],
            'qualifications': 'Tiến sĩ - Bác sĩ, Giảng viên Đại học Y Hà Nội',
            'room_number': 'Phòng Can thiệp - Tầng 1',
            'consulting_fee': 350000,
            'biography': 'TS. BS Nguyễn Ngọc Cương là chuyên gia hàng đầu về can thiệp điện quang, điều trị u xơ tử cung và bướu nhân tuyến giáp bằng phương pháp đốt sóng cao tần RFA không cần mổ.'
        }
    ]
    
    doctors = []
    for doc_info in doctors_data:
        user, created = User.objects.get_or_create(
            username=doc_info['username'],
            defaults={
                'first_name': doc_info['first_name'],
                'last_name': doc_info['last_name'],
                'email': doc_info['email'],
                'is_staff': True
            }
        )
        if created:
            user.set_password(doc_info['password'])
            user.save()
            
        profile = user.profile
        profile.role = 'doctor'
        profile.phone_number = '0912345678'
        profile.save()
        
        doctor, d_created = Doctor.objects.get_or_create(
            user=user,
            defaults={
                'specialty': doc_info['specialty'],
                'qualifications': doc_info['qualifications'],
                'room_number': doc_info['room_number'],
                'consulting_fee': doc_info['consulting_fee'],
                'biography': doc_info['biography'],
                'is_active': True
            }
        )
        doctors.append(doctor)
        if d_created:
            print(f"-> Đã tạo bác sĩ: BS. {user.get_full_name()}")

    # 4. Tạo Khung giờ khám (Doctor Schedules) cho 7 ngày tới
    print("-> Đang tạo khung giờ khám trống cho các bác sĩ VJU...")
    today = datetime.date.today()
    slots = ['08:00 - 09:00', '09:00 - 10:00', '10:00 - 11:00', '11:00 - 12:00', '13:30 - 14:30', '14:30 - 15:30', '15:30 - 16:30']
    
    schedule_count = 0
    # Create slots for the next 7 days
    for day_offset in range(1, 8):
        date = today + datetime.timedelta(days=day_offset)
        
        # Don't schedule on Sundays (weekday = 6)
        if date.weekday() == 6:
            continue
            
        for doctor in Doctor.objects.filter(is_active=True):
            for slot in slots:
                _, s_created = DoctorSchedule.objects.get_or_create(
                    doctor=doctor,
                    date=date,
                    time_slot=slot,
                    defaults={'is_available': True}
                )
                if s_created:
                    schedule_count += 1
                    
    print(f"-> Đã tạo {schedule_count} lịch khám trống.")

    # 5. Tạo Bảng giá Dịch vụ y tế (MedicalServices)
    print("-> Đang gieo danh mục bảng giá dịch vụ...")
    services_data = [
        # Khám lâm sàng
        {
            'name': 'Khám chuyên gia tuyến Trung ương',
            'category': 'exam',
            'price': 300000,
            'description': 'Khám, chẩn đoán ban đầu trực tiếp với các Giáo sư, Tiến sĩ, Bác sĩ chuyên khoa II giàu kinh nghiệm.'
        },
        {
            'name': 'Khám chuyên khoa thường quy',
            'category': 'exam',
            'price': 150000,
            'description': 'Khám tổng quát, tư vấn y khoa nội/ngoại/nhi/phụ khoa.'
        },
        # Chẩn đoán hình ảnh
        {
            'name': 'Chụp cộng hưởng từ MRI sọ não/cột sống (máy GE 1.5 Tesla)',
            'category': 'imaging',
            'price': 1800000,
            'description': 'Chụp cắt lớp từ trường cao không tia X, hiển thị sắc nét mô mềm, mạch máu não phục vụ tầm soát tai biến.'
        },
        {
            'name': 'Chụp cắt lớp vi tính CT 16 dãy lồng ngực/ổ bụng (có tiêm cản quang)',
            'category': 'imaging',
            'price': 1200000,
            'description': 'Chụp cắt lớp tốc độ cao chẩn đoán sớm khối u lồng ngực, u gan, u thận.'
        },
        {
            'name': 'Siêu âm Doppler màu tổng quát',
            'category': 'imaging',
            'price': 200000,
            'description': 'Siêu âm Doppler màu ổ bụng, đánh giá gan mật, thận, tụy, lách và các mạch máu lớn.'
        },
        {
            'name': 'Siêu âm đàn hồi mô tuyến giáp (RFA tầm soát)',
            'category': 'imaging',
            'price': 350000,
            'description': 'Đo độ cứng khối u tuyến giáp, phân loại ung thư tuyến giáp Tirads.'
        },
        # Xét nghiệm
        {
            'name': 'Xét nghiệm tổng phân tích tế bào máu ngoại vi (24 chỉ số)',
            'category': 'lab',
            'price': 120000,
            'description': 'Đánh giá thiếu máu, nhiễm trùng huyết, kiểm tra tiểu cầu, hồng cầu, bạch cầu.'
        },
        {
            'name': 'Xét nghiệm Sinh hóa máu cơ bản (Glucose, Urea, Creatinine, AST, ALT)',
            'category': 'lab',
            'price': 250000,
            'description': 'Đánh giá chức năng hoạt động của gan, thận và kiểm soát nồng độ đường trong máu.'
        },
        {
            'name': 'Xét nghiệm dấu ấn ung thư Tuyến giáp (Tg và Anti-Tg)',
            'category': 'lab',
            'price': 380000,
            'description': 'Xét nghiệm máu kiểm tra nồng độ hormone hỗ trợ chẩn đoán ung thư biểu mô tuyến giáp.'
        },
        # Thăm dò chức năng
        {
            'name': 'Nội soi dạ dày tiền mê không đau (Olympus NBI Nhật Bản)',
            'category': 'functional',
            'price': 1200000,
            'description': 'Nội soi ánh sáng dải hẹp tiền mê nhẹ nhàng, phóng đại niêm mạc dạ dày để phát hiện tế bào loạn sản sớm.'
        },
        {
            'name': 'Điện tâm đồ ECG 12 đầu cực',
            'category': 'functional',
            'price': 80000,
            'description': 'Đo điện học tim, tầm soát rối loạn nhịp tim, thiếu máu cơ tim cấp.'
        },
        # Thủ thuật & Phẫu thuật
        {
            'name': 'Đốt sóng cao tần RFA u tuyến giáp lành tính',
            'category': 'surgery',
            'price': 15000000,
            'description': 'Tiêu hủy khối bướu giáp bằng sóng cao tần dưới hướng dẫn siêu âm, không cần mổ, không để lại sẹo cổ.'
        },
        {
            'name': 'Thủ thuật cắt polyp dạ dày/đại tràng qua nội soi',
            'category': 'surgery',
            'price': 1500000,
            'description': 'Thực hiện cắt polyp trực tiếp trong quá trình nội soi dạ dày đại tràng để ngăn chặn ung thư hóa.'
        }
    ]
    
    for svc in services_data:
        MedicalService.objects.get_or_create(
            name=svc['name'],
            defaults={
                'category': svc['category'],
                'price': svc['price'],
                'description': svc['description'],
                'is_active': True
            }
        )
    print("-> Đã tạo bảng giá dịch vụ y tế.")

    # 6. Tạo kết quả xét nghiệm mẫu (Test Results) phục vụ tra cứu
    print("-> Đang gieo kết quả xét nghiệm mẫu phục vụ tra cứu...")
    
    # Kết quả 1: Lê Văn Thuận
    res1, created = TestResult.objects.get_or_create(
        test_code='VJU-2026-0001',
        defaults={
            'patient_name': 'Lê Văn Thuận',
            'patient_phone': '0912345678',
            'patient_dob': datetime.date(1985, 5, 20),
            'doctor_name': 'BS. Trần Quang Hưng',
            'diagnosis': 'Đau thượng vị, đầy hơi trướng bụng',
            'conclusion': 'Men gan ALT tăng nhẹ, các chỉ số đường huyết và chức năng thận bình thường. Nghi ngờ viêm loét dạ dày nhẹ.',
            'notes': 'Tránh sử dụng rượu bia, thuốc lá, các đồ ăn cay nóng chứa nhiều ớt, tiêu. Ăn uống đúng giờ và tái khám sau 2 tuần mang theo đơn thuốc.'
        }
    )
    if created:
        TestResultDetail.objects.create(test_result=res1, test_name='Đường huyết (Glucose)', result_value='5.4', reference_range='3.9 - 6.4', unit='mmol/L', status='normal')
        TestResultDetail.objects.create(test_result=res1, test_name='Men gan AST (GOT)', result_value='32', reference_range='dưới 40', unit='U/L', status='normal')
        TestResultDetail.objects.create(test_result=res1, test_name='Men gan ALT (GPT)', result_value='68', reference_range='dưới 41', unit='U/L', status='high')
        TestResultDetail.objects.create(test_result=res1, test_name='Creatinine huyết thanh', result_value='82', reference_range='62 - 115', unit='umol/L', status='normal')
        print("-> Đã tạo kết quả xét nghiệm cho bệnh nhân Lê Văn Thuận (Mã: VJU-2026-0001)")

    # Kết quả 2: Nguyễn Thanh Hương
    res2, created = TestResult.objects.get_or_create(
        test_code='VJU-2026-0002',
        defaults={
            'patient_name': 'Nguyễn Thanh Hương',
            'patient_phone': '0987654321',
            'patient_dob': datetime.date(1990, 10, 15),
            'doctor_name': 'BS. Nguyễn Trung Kiên',
            'diagnosis': 'Mệt mỏi kéo dài, da xanh nhẹ',
            'conclusion': 'Thiếu máu nhẹ do thiếu sắt huyết thanh.',
            'notes': 'Ăn bổ sung các thực phẩm giàu sắt như thịt bò, gan động vật, rau cải bó xôi. Uống viên sắt bổ sung sau ăn sáng 1 tiếng.'
        }
    )
    if created:
        TestResultDetail.objects.create(test_result=res2, test_name='Hàm lượng Sắt huyết thanh', result_value='7.2', reference_range='9.0 - 30.0', unit='umol/L', status='low')
        TestResultDetail.objects.create(test_result=res2, test_name='Số lượng Hồng cầu (RBC)', result_value='3.5', reference_range='3.8 - 5.2', unit='T/L', status='low')
        TestResultDetail.objects.create(test_result=res2, test_name='Đường huyết (Glucose)', result_value='4.8', reference_range='3.9 - 6.4', unit='mmol/L', status='normal')
        print("-> Đã tạo kết quả xét nghiệm cho bệnh nhân Nguyễn Thanh Hương (Mã: VJU-2026-0002)")

    # 7. Tạo bài viết tin tức (News Posts)
    print("-> Đang gieo danh mục bài viết tin tức...")
    cat_news, _ = NewsCategory.objects.get_or_create(name='Tin tức & Ưu đãi', slug='tin-tuc-va-uu-dai')
    cat_health, _ = NewsCategory.objects.get_or_create(name='Thông tin sức khỏe', slug='thong-tin-suc-khoe')
    
    posts_data = [
        {
            'title': 'Tầm soát ung thư Tuyến giáp cùng chuyên gia tuyến Trung ương tại VJU',
            'slug': 'tam-soat-ung-thu-tuyen-giap',
            'category': cat_news,
            'summary': 'Bệnh lý bướu cổ và ung thư tuyến giáp ngày càng phổ biến. Nhận tư vấn trực tiếp cùng TS. BS Nguyễn Ngọc Cương.',
            'content': 'Ung thư tuyến giáp là bệnh lý ác tính tuyến nội tiết thường gặp nhất, tuy nhiên nếu được tầm soát phát hiện ở giai đoạn sớm, tỷ lệ chữa khỏi hoàn toàn lên tới hơn 95%. Tại Bệnh viện Đại học Việt Nhật, bệnh nhân sẽ được trực tiếp TS. BS Nguyễn Ngọc Cương (Giảng viên Đại học Y Hà Nội) thực hiện siêu âm Doppler tuyến giáp độ phân giải cao và chọc hút tế bào bằng kim nhỏ (FNA) dưới hướng dẫn siêu âm khi phát hiện nhân giáp Tirads 4, Tirads 5 nghi ngờ. Điều này giúp loại trừ lo lắng và có phác đồ can thiệp sóng cao tần RFA nhẹ nhàng không cần phẫu thuật cắt giáp.',
            'image_url': 'https://images.unsplash.com/photo-1576091160550-2173dba999ef?q=80&w=600&auto=format&fit=crop',
            'author': 'Ban Biên Tập VJU'
        },
        {
            'title': 'Nội soi dạ dày đại tràng NBI không đau thế hệ mới tại VJU',
            'slug': 'cong-nghe-noi-soi-nbi',
            'category': cat_health,
            'summary': 'Công nghệ ánh sáng dải tần hẹp NBI của Olympus giúp phóng đại niêm mạc để tầm soát polyp tiền ung thư.',
            'content': 'Nội soi tiêu hóa là tiêu chuẩn vàng chẩn đoán các bệnh lý thực quản, dạ dày và đại trực tràng. Tuy nhiên, nỗi sợ đau, nghẹn khiến nhiều người trì hoãn khám. Trung tâm Tiêu hóa VJU trang bị hệ thống máy Olympus CV-170 tích hợp công nghệ NBI (Narrow Band Imaging). Bằng cách chiếu hai bước sóng ánh sáng đặc biệt, NBI làm nổi bật các vi mạch máu nhỏ nhất tăng sinh bất thường, từ đó hỗ trợ bác sĩ nhận diện polyp tiền ung thư khi kích thước chỉ từ 1-2mm để cắt bỏ trực tiếp trong quá trình nội soi tiền mê êm ái, hoàn toàn không đau đớn cho người bệnh.',
            'image_url': 'https://images.unsplash.com/photo-1579684389782-64d84b5e901a?q=80&w=600&auto=format&fit=crop',
            'author': 'ThS. BS Trần Quang Hưng'
        },
        {
            'title': 'Khuyến cáo chăm sóc sức khỏe cho trẻ nhỏ trong mùa nắng nóng',
            'slug': 'cham-soc-suc-khoe-nhi-mua-he',
            'category': cat_health,
            'summary': 'Tiến sĩ Nguyễn Trung Kiên khuyến cáo các biện pháp phòng chống dịch bệnh hô hấp và tiêu chảy mùa hè cho trẻ.',
            'content': 'Thời tiết nắng nóng gay gắt là điều kiện thuận lợi cho các loại vi khuẩn, virus bùng phát gây bệnh ở trẻ em, phổ biến là viêm phế quản phổi, tiêu chảy cấp, tay chân miệng và sốt xuất huyết. TS. BS Nguyễn Trung Kiên khuyến cáo phụ huynh cần tăng cường bổ sung nước lọc, nước trái cây giàu vitamin C để nâng cao đề kháng cho trẻ. Hạn chế cho trẻ nằm luồng gió điều hòa trực tiếp dưới 25 độ C hoặc uống nước đá lạnh đột ngột. Cần rửa tay thường xuyên cho trẻ bằng xà phòng sát khuẩn trước khi ăn và sau khi đi vệ sinh. Khi trẻ có biểu hiện sốt cao khó hạ hoặc li bì, cần đưa tới ngay khoa Nhi để khám kịp thời.',
            'image_url': 'https://images.unsplash.com/photo-1581594693702-fbdc51b2763b?q=80&w=600&auto=format&fit=crop',
            'author': 'TS. BS Nguyễn Trung Kiên'
        }
    ]
    
    for p_data in posts_data:
        NewsPost.objects.get_or_create(
            slug=p_data['slug'],
            defaults={
                'title': p_data['title'],
                'category': p_data['category'],
                'summary': p_data['summary'],
                'content': p_data['content'],
                'image_url': p_data['image_url'],
                'author': p_data['author'],
                'is_published': True
            }
        )
    print("-> Đã tạo các bài viết tin tức y tế mẫu VJU.")
    print("-> Seeding dữ liệu Bệnh viện Đại học Việt Nhật HOÀN TẤT THÀNH CÔNG!")

if __name__ == '__main__':
    seed()
