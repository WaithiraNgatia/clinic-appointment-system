# from app.models.patient import Patient
# from app.models.doctor import Doctor
# from app.models.service import Service
# from app.models.appointment import Appointment
# from app.models.appointment_history import AppointmentHistory

# __all__ = [
#     "Patient",
#     "Doctor",
#     "Service",
#     "Appointment",
#     "AppointmentHistory",
# ]
from app.models.appointment import Appointment, AppointmentStatus
from app.models.appointment_history import AppointmentHistory
from app.models.auth_session import AuthSession
from app.models.doctor import Doctor
from app.models.otp_code import OtpCode
from app.models.patient import Patient
from app.models.service import Service
from app.models.working_hours import WorkingHours

__all__ = [
    "Appointment",
    "AppointmentStatus",
    "AppointmentHistory",
    "AuthSession",
    "Doctor",
    "OtpCode",
    "Patient",
    "Service",
    "WorkingHours",
]