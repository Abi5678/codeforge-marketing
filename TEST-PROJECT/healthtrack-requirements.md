# HealthTrack MVP - Requirements Brief

## Client: HealthTrack Inc.

## Business Context
HealthTrack is a personal health monitoring platform for patients with chronic conditions. Users can track symptoms, medications, and vital signs, and share reports with their healthcare providers.

## Target Users
- **Patients:** 10,000 expected in first year
- **Healthcare Providers:** 500 doctors/clinics
- **Caregivers:** Family members monitoring patients

## Core Requirements

### 1. User Management
- Patient registration with email/password
- Patient profile (name, DOB, conditions, emergency contact)
- Provider registration (requires manual approval)
- Caregiver access (patient-granted permissions)
- Role-based access (patient, provider, caregiver, admin)

### 2. Health Tracking
- Track daily symptoms (severity 1-10, notes)
- Log medications (name, dosage, frequency, adherence)
- Record vital signs (blood pressure, heart rate, temperature, weight)
- Upload lab results (PDF/images)
- View history with charts (weekly, monthly, yearly)

### 3. Provider Portal
- Provider dashboard (patient list, recent alerts)
- View patient reports (symptoms, vitals, medications)
- Send messages to patients
- Flag concerning trends

### 4. Alerts & Notifications
- Email alerts for concerning trends (e.g., BP > 180/120)
- Medication reminders (daily/weekly)
- Weekly summary reports to providers

### 5. Compliance & Security
- HIPAA compliant (PHI encryption, audit logs)
- GDPR compliant (data export, right to erasure)
- Two-factor authentication for providers
- Data residency: US-only servers

## Technical Constraints
- **Timeline:** 12 weeks to MVP launch
- **Budget:** $120,000 maximum
- **Team:** 2 full-stack devs, 1 part-time DevOps
- **Scale:** Start with 10K users, architect for 100K
- **Integrations:** 
  - Twilio for SMS reminders
  - SendGrid for email
  - Stripe for subscription billing ($29/month/patient)

## Success Metrics
- Patient onboarding: <5 minutes
- App load time: <2 seconds
- 99.9% uptime SLA
- HIPAA audit pass on first attempt

## Questions for Oracle Architect
1. What architecture pattern do you recommend and why?
2. What tech stack (frontend, backend, database, infrastructure)?
3. Generate OpenAPI spec for core resources
4. Design database schema with HIPAA compliance
5. Estimate effort, timeline, and cost breakdown
6. What are the top 3 technical risks and mitigations?

---

**Deliverable Expected:** Full architecture package including:
- Architecture Decision Matrix
- OpenAPI 3.0 Specification
- PostgreSQL Database Schema
- Tech Stack Recommendation
- Effort & Cost Estimate
- Infrastructure Code (Docker, Terraform)
- Risk Assessment