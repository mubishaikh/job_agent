from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
import enum
import datetime
from app.core.database import Base

class ApplicationStatus(enum.Enum):
    IDENTIFIED = "identified"
    TAILORED = "tailored"
    APPLIED = "applied"
    RECRUITER_CONTACTED = "recruiter_contacted"
    INTERVIEW = "interview"
    OFFER = "offer"
    REJECTED = "rejected"

class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    company = Column(String, index=True)
    location = Column(String)
    salary_range = Column(String, nullable=True)
    description = Column(Text)
    url = Column(String, unique=True)
    posted_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    applications = relationship("Application", back_populates="job")

class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"))
    status = Column(Enum(ApplicationStatus), default=ApplicationStatus.IDENTIFIED)
    ats_score = Column(Integer, nullable=True)
    resume_path = Column(String, nullable=True)
    cover_letter_path = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    job = relationship("Job", back_populates="applications")
    outreaches = relationship("Outreach", back_populates="application")

class Outreach(Base):
    __tablename__ = "outreaches"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"))
    recruiter_name = Column(String, nullable=True)
    platform = Column(String) # e.g., "LinkedIn", "Email"
    message_content = Column(Text)
    sent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    application = relationship("Application", back_populates="outreaches")
