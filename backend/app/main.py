from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import appointments, doctors, services, auth, patients

app = FastAPI(
    title="Clinic Appointment API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(doctors.router)
app.include_router(services.router)
app.include_router(appointments.router)
app.include_router(patients.router)
app.include_router(auth.router)



@app.get("/health")
def health_check():
    return {"status": "healthy"}