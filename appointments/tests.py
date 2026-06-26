from django.test import TestCase
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
import datetime
from accounts.models import UserProfile
from appointments.models import Specialty, Doctor, DoctorSchedule, Booking

class HealthcareSystemTests(TestCase):
    def setUp(self):
        # Create a specialty
        self.specialty = Specialty.objects.create(
            name="Noi tong quat",
            description="Chuyen khoa noi",
            icon_class="fa-stethoscope"
        )
        
        # Create a doctor user
        self.doc_user = User.objects.create_user(
            username="doctor_an",
            email="an@healthyflow.com",
            password="password123",
            first_name="An",
            last_name="Nguyen Van"
        )
        self.doc_user.profile.role = 'doctor'
        self.doc_user.profile.save()
        
        self.doctor = Doctor.objects.create(
            user=self.doc_user,
            specialty=self.specialty,
            room_number="Phong 101",
            consulting_fee=150000
        )
        
        # Create a patient user
        self.patient_user = User.objects.create_user(
            username="patient_dung",
            email="dung@gmail.com",
            password="password123",
            first_name="Dung",
            last_name="Le Van"
        )
        # Profile is automatically created by signals and has role='patient' by default

    def test_user_profile_signal(self):
        # UserProfile should be auto-created for the patient
        self.assertEqual(self.patient_user.profile.role, 'patient')

    def test_doctor_schedule_validation_past_date(self):
        # Cannot create a schedule in the past
        past_date = timezone.now().date() - datetime.timedelta(days=1)
        schedule = DoctorSchedule(
            doctor=self.doctor,
            date=past_date,
            time_slot="08:00 - 09:00"
        )
        with self.assertRaises(ValidationError):
            schedule.full_clean()

    def test_booking_flow_and_schedule_lock(self):
        # Create a valid schedule for tomorrow
        tomorrow = timezone.now().date() + datetime.timedelta(days=1)
        schedule = DoctorSchedule.objects.create(
            doctor=self.doctor,
            date=tomorrow,
            time_slot="09:00 - 10:00"
        )
        self.assertTrue(schedule.is_available)
        
        # Book the slot
        booking = Booking.objects.create(
            patient=self.patient_user,
            doctor=self.doctor,
            schedule=schedule,
            patient_fullname="Le Van Dung",
            patient_phone="0912345678",
            patient_dob=datetime.date(1995, 5, 20),
            patient_gender="male",
            symptoms_description="Dau dau, met moi keo dai."
        )
        
        # Refresh schedule from DB
        schedule.refresh_from_db()
        # The schedule should now be unavailable
        self.assertFalse(schedule.is_available)
        
        # Try to double book - should raise ValidationError
        double_booking = Booking(
            patient=self.patient_user,
            doctor=self.doctor,
            schedule=schedule,
            patient_fullname="Nguyen Van B",
            patient_phone="0987654321",
            patient_dob=datetime.date(1990, 1, 1),
            patient_gender="male",
            symptoms_description="Dau dau"
        )
        with self.assertRaises(ValidationError):
            double_booking.full_clean()

    def test_booking_cancel_releases_schedule(self):
        # Create schedule
        tomorrow = timezone.now().date() + datetime.timedelta(days=1)
        schedule = DoctorSchedule.objects.create(
            doctor=self.doctor,
            date=tomorrow,
            time_slot="10:00 - 11:00"
        )
        
        # Book
        booking = Booking.objects.create(
            patient=self.patient_user,
            doctor=self.doctor,
            schedule=schedule,
            patient_fullname="Le Van Dung",
            patient_phone="0912345678",
            patient_dob=datetime.date(1995, 5, 20),
            patient_gender="male",
            symptoms_description="Dau bung"
        )
        
        schedule.refresh_from_db()
        self.assertFalse(schedule.is_available)
        
        # Cancel booking
        booking.status = 'cancelled'
        booking.save()
        
        schedule.refresh_from_db()
        # Schedule slot should now be released and available
        self.assertTrue(schedule.is_available)

    def test_vietnamese_phone_validation(self):
        tomorrow = timezone.now().date() + datetime.timedelta(days=1)
        schedule = DoctorSchedule.objects.create(
            doctor=self.doctor,
            date=tomorrow,
            time_slot="14:00 - 15:00"
        )
        
        # Invalid phone number (wrong length or format)
        booking = Booking(
            patient=self.patient_user,
            doctor=self.doctor,
            schedule=schedule,
            patient_fullname="Le Van Dung",
            patient_phone="123456",
            patient_dob=datetime.date(1995, 5, 20),
            patient_gender="male",
            symptoms_description="Dau dau"
        )
        with self.assertRaises(ValidationError):
            booking.full_clean()

    def test_auto_confirm_after_30_minutes(self):
        tomorrow = timezone.now().date() + datetime.timedelta(days=1)
        schedule = DoctorSchedule.objects.create(
            doctor=self.doctor,
            date=tomorrow,
            time_slot="15:00 - 16:00"
        )
        booking = Booking.objects.create(
            patient=self.patient_user,
            doctor=self.doctor,
            schedule=schedule,
            patient_fullname="Le Van Dung",
            patient_phone="0912345678",
            patient_dob=datetime.date(1995, 5, 20),
            patient_gender="male",
            symptoms_description="Dau dau"
        )
        self.assertEqual(booking.status, 'pending')
        
        # Artificially shift created_at back by 31 minutes in database
        Booking.objects.filter(pk=booking.id).update(created_at=timezone.now() - datetime.timedelta(minutes=31))
        
        # When querying the object, the manager should auto-confirm it
        updated_booking = Booking.objects.get(pk=booking.id)
        self.assertEqual(updated_booking.status, 'confirmed')

