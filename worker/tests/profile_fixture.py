"""Canonical dummy candidate profile for deterministic rule tests."""
from worker.autofill.models import UserProfile


PROFILE = UserProfile(
    user_id="00000000-0000-0000-0000-000000000001",
    first_name="Jordan",
    last_name="Lee",
    full_name="Jordan Lee",
    email="jordan.lee@example.com",
    phone_e164="+12125551234",
    phone_national="212-555-1234",
    linkedin_url="https://linkedin.com/in/jordan-lee",
    github_url="https://github.com/jordanlee",
    portfolio_url="https://asion.ai",
    city="New York",
    state="NY",
    country="United States",
    postal_code="10003",
    work_auth_status="opt",
    needs_sponsorship=True,
    current_company="Ravendise",
    current_title="Founder",
    years_experience=2,
    school="New York University",
    degree="Master's",
    major="Computer Science",
    graduation_year=2026,
    willing_to_relocate=True,
    salary_expectation_usd=120000,
    resume_local_path="/tmp/resume.pdf",
)
