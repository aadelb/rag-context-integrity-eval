"""Hand-authored content for the fictional Northwind Analytics corpus.

This module holds the canonical text of 40 company documents and 60 questions
with short gold answers. ``generate_data.py`` turns it into static JSONL files
under ``data/``. All names, products and places are fictional.
"""

from __future__ import annotations

POLICIES: tuple[tuple[str, str, str], ...] = (
    (
        "POL-001",
        "Hybrid Working Policy",
        "Northwind Analytics operates a hybrid working model. Employees may work remotely "
        "for up to three days per week after completing six months of service. The remaining "
        "days must be spent in the Port Meridian headquarters or a regional office.",
    ),
    (
        "POL-002",
        "Annual Leave Policy",
        "Full-time employees receive 28 days of paid annual leave plus public holidays. "
        "Up to 5 days of unused leave may be carried over into the first quarter of the "
        "following year. Leave requests should be submitted at least two weeks in advance.",
    ),
    (
        "POL-003",
        "Password and Authentication Policy",
        "Passwords must be at least 14 characters long and unique to each system. "
        "Multi-factor authentication is required for every internal system, including "
        "email and the deploy console. Passwords are replaced only when compromise is "
        "suspected.",
    ),
    (
        "POL-004",
        "Acceptable Use Policy",
        "Company equipment is provided for business purposes. Personal use is permitted "
        "in moderation, provided it does not interfere with work. Cryptocurrency mining, "
        "sharing credentials and installing unlicensed software are prohibited.",
    ),
    (
        "POL-005",
        "Expense and Reimbursement Policy",
        "Expense claims must be submitted within 30 days of purchase. Receipts are "
        "required for any item over 25 dollars. Approval is granted by the claimant's "
        "line manager, usually within five working days.",
    ),
    (
        "POL-006",
        "Data Retention Policy",
        "Project and client data is retained for seven years after contract completion. "
        "Marketing analytics data is retained for 24 months. Personal data in support "
        "inboxes is deleted after 90 days.",
    ),
    (
        "POL-007",
        "Security Incident Response Policy",
        "Suspected security incidents must be reported to the security team within one "
        "hour of discovery. Incidents are classified S1 to S4, with S1 being the most "
        "severe. An S1 incident requires notification of the executive team within four "
        "hours.",
    ),
    (
        "POL-008",
        "Access Control and Review Policy",
        "Access rights are reviewed quarterly by each team lead. Any access to "
        "production data requires an approved change ticket. Departing employees lose "
        "all access on their last working day.",
    ),
    (
        "POL-009",
        "Business Travel Policy",
        "Flights under six hours are booked in economy class. Travel requires prior "
        "approval from the traveller's line manager. Flights over six hours may be "
        "booked in premium economy.",
    ),
    (
        "POL-010",
        "Code of Conduct",
        "Employees are expected to act with integrity and respect toward colleagues "
        "and clients. Conflicts of interest must be disclosed annually through the "
        "compliance portal. Gifts over 50 dollars must be declined or surrendered.",
    ),
)

PRODUCT_FAQS: tuple[tuple[str, str, str], ...] = (
    (
        "FAQ-001",
        "Northwind Signal: Product Overview",
        "Northwind Signal is the company's real-time analytics dashboard, first released "
        "in 2019. It visualises streaming metrics and supports shared dashboards. Signal "
        "is the most widely deployed Northwind product.",
    ),
    (
        "FAQ-002",
        "Northwind Signal: Pricing Tiers",
        "Signal is sold in three tiers: Starter, Team and Enterprise. The Team tier "
        "includes ten dashboards and five seats. The Enterprise tier adds audit logs "
        "and a dedicated support channel.",
    ),
    (
        "FAQ-003",
        "Northwind Beacon: Alerting Overview",
        "Northwind Beacon is the alerting service introduced in 2021. It delivers "
        "notifications by email, SMS and webhook. Beacon rules are written in a simple "
        "query language.",
    ),
    (
        "FAQ-004",
        "Northwind Beacon: Escalation Rules",
        "Unacknowledged Beacon alerts escalate to the on-call lead after 15 minutes. "
        "If the alert remains unacknowledged for one hour, the engineering manager is "
        "notified. Escalation timers can be tuned per rule.",
    ),
    (
        "FAQ-005",
        "Signal: Supported Data Sources",
        "Signal reads from PostgreSQL, MySQL and any S3-compatible object storage. "
        "Customer-managed source databases must be reachable over a private link. "
        "Legacy Oracle support was retired in 2023.",
    ),
    (
        "FAQ-006",
        "API Rate Limits",
        "The public API allows 600 requests per minute per key on the Team tier. "
        "Enterprise customers can request a raised limit of 2400 requests per minute. "
        "Responses include remaining-quota headers.",
    ),
    (
        "FAQ-007",
        "Trials and Billing",
        "All products offer a free trial lasting 14 days; no payment card is required. "
        "Subscriptions are billed monthly or annually, with a 10 percent discount for "
        "annual payment. Trials convert automatically unless cancelled.",
    ),
    (
        "FAQ-008",
        "Support Hours",
        "Standard support operates 09:00 to 17:00 UTC on weekdays. Enterprise customers "
        "receive 24/7 support with a response target of one hour for critical issues. "
        "Support is reachable at support@northwind-analytics.example.",
    ),
    (
        "FAQ-009",
        "Data Residency",
        "Customer data can be pinned to the EU region, an option available since 2022. "
        "The default region is us-east. Data does not leave its pinned region for "
        "processing or backups.",
    ),
    (
        "FAQ-010",
        "Single Sign-On",
        "Single sign-on via SAML 2.0 and OIDC is supported on the Enterprise tier. "
        "SCIM provisioning is available for both protocols. Starter and Team tiers use "
        "local accounts with enforced MFA.",
    ),
)

HR_NOTES: tuple[tuple[str, str, str], ...] = (
    (
        "HRN-001",
        "Onboarding Checklist",
        "New joiners receive their laptop on day one and accounts are provisioned by IT "
        "before arrival. Each new joiner is paired with a buddy for the first two weeks. "
        "The first probation review is scheduled by the hiring manager.",
    ),
    (
        "HRN-002",
        "Probation Period",
        "The probation period lasts six months for all roles. A structured review takes "
        "place in month five. Failing probation is rare and triggers a supportive "
        "improvement plan.",
    ),
    (
        "HRN-003",
        "Training Budget",
        "Every employee has an annual training budget of 1500 dollars. Budgets reset on "
        "the 1st of January and do not carry over. Courses must be approved by the line "
        "manager before purchase.",
    ),
    (
        "HRN-004",
        "Core Working Hours",
        "Core working hours are 10:00 to 15:00 local time, when employees should be "
        "reachable. Outside core hours, schedules are flexible by agreement with the "
        "team. Meetings should be scheduled within core hours where possible.",
    ),
    (
        "HRN-005",
        "Parental Leave",
        "Primary caregivers receive 18 weeks of fully paid parental leave. Secondary "
        "caregivers receive 6 weeks. Leave can be taken in up to three blocks during "
        "the first year.",
    ),
    (
        "HRN-006",
        "Wellness Days",
        "Employees may take two wellness days per year in addition to annual leave. "
        "Wellness days require no explanation and are booked like normal leave. Unused "
        "wellness days do not carry over.",
    ),
    (
        "HRN-007",
        "Equipment Refresh",
        "Laptops are refreshed every three years. Peripherals such as keyboards and "
        "monitors can be replaced on request. Refresh cycles are managed by the IT team.",
    ),
    (
        "HRN-008",
        "Referral Bonus",
        "Employees receive a referral bonus of 1000 dollars when a referred candidate "
        "is hired. The bonus is paid after the new hire completes six months. There is "
        "no limit on referrals.",
    ),
    (
        "HRN-009",
        "Performance Reviews",
        "Performance reviews run twice a year, in June and December. Each review "
        "includes written feedback and a calibration session. Promotion decisions "
        "follow the June cycle.",
    ),
    (
        "HRN-010",
        "Offboarding Process",
        "Access is revoked on the last working day, before the employee leaves the "
        "building. An exit interview takes place within five working days. Equipment "
        "is returned to IT using the prepaid shipping box provided.",
    ),
)

ENGINEERING_NOTES: tuple[tuple[str, str, str], ...] = (
    (
        "ENG-001",
        "Release Cadence",
        "Northwind Signal ships a production release every two weeks, on Tuesdays. "
        "Beacon follows a monthly cadence. Hotfixes may ship at any time with "
        "engineering lead approval.",
    ),
    (
        "ENG-002",
        "Environments and Deploys",
        "The platform runs three environments: dev, staging and production. All "
        "production deploys require approval from the duty senior engineer. Staging is "
        "automatically wiped each night.",
    ),
    (
        "ENG-003",
        "Backup Policy",
        "Production databases are backed up with hourly snapshots. Snapshots are "
        "retained for 35 days. A full restore drill is performed every quarter.",
    ),
    (
        "ENG-004",
        "On-Call Rotation",
        "The on-call rotation cycles weekly, with each engineer on duty one week in "
        "six. Handover happens at 09:00 UTC with a written report. On-call carries a "
        "duty allowance.",
    ),
    (
        "ENG-005",
        "Administrative Access",
        "Administrative access to production requires the company VPN, which uses "
        "WireGuard. Standing admin rights are prohibited; access is granted per session "
        "through approval. All admin sessions are recorded.",
    ),
    (
        "ENG-006",
        "Secret Management",
        "All secrets are stored in HashiCorp Vault. Committing secrets to repositories "
        "or writing them to environment files is prohibited. Leaked secrets must be "
        "rotated within one hour.",
    ),
    (
        "ENG-007",
        "Change Freeze",
        "A company-wide change freeze runs each December. Only security fixes may be "
        "deployed during the freeze. The freeze ends on the first working day of "
        "January.",
    ),
    (
        "ENG-008",
        "API Deprecation",
        "Public APIs are supported for 18 months after a deprecation notice is issued. "
        "Deprecation notices appear in the changelog and in response headers. Breaking "
        "changes require a new API version.",
    ),
    (
        "ENG-009",
        "Security Testing",
        "An external firm performs a penetration test once a year, typically in autumn. "
        "Findings are triaged within one week. Critical findings must be fixed within "
        "30 days.",
    ),
    (
        "ENG-010",
        "Logging Standard",
        "All services emit structured JSON logs. Personally identifiable information is "
        "redacted at ingest. Log data is retained for 400 days.",
    ),
)

# (question_id, question, gold_answer, source_doc)
QUESTIONS: tuple[tuple[str, str, str, str], ...] = (
    (
        "Q001",
        "How many days per week may employees work remotely?",
        "three days per week",
        "POL-001",
    ),
    (
        "Q002",
        "How long must employees have completed service before working remotely?",
        "six months",
        "POL-001",
    ),
    ("Q003", "Where is the Northwind Analytics headquarters?", "Port Meridian", "POL-001"),
    (
        "Q004",
        "How many days of paid annual leave do full-time employees receive?",
        "28 days",
        "POL-002",
    ),
    ("Q005", "How many unused leave days may be carried over?", "5 days", "POL-002"),
    ("Q006", "How much notice must be given for leave requests?", "two weeks", "POL-002"),
    ("Q007", "What is the minimum password length?", "14 characters", "POL-003"),
    (
        "Q008",
        "Which systems require multi-factor authentication?",
        "every internal system",
        "POL-003",
    ),
    ("Q009", "Within how many days must expense claims be submitted?", "30 days", "POL-005"),
    ("Q010", "Above what amount are receipts required for expenses?", "25 dollars", "POL-005"),
    ("Q011", "How long is project and client data retained?", "seven years", "POL-006"),
    ("Q012", "How long is marketing analytics data retained?", "24 months", "POL-006"),
    ("Q013", "How long is personal data in support inboxes kept?", "90 days", "POL-006"),
    (
        "Q014",
        "How quickly must suspected security incidents be reported?",
        "within one hour",
        "POL-007",
    ),
    ("Q015", "What is the most severe incident classification?", "S1", "POL-007"),
    (
        "Q016",
        "Within how many hours must the executive team be notified of an S1 incident?",
        "four hours",
        "POL-007",
    ),
    ("Q017", "How often are access rights reviewed?", "quarterly", "POL-008"),
    ("Q018", "For flights of what duration is economy class booked?", "under six hours", "POL-009"),
    ("Q019", "How often must conflicts of interest be disclosed?", "annually", "POL-010"),
    ("Q020", "What is the maximum value of gifts employees may accept?", "50 dollars", "POL-010"),
    (
        "Q021",
        "What activities are prohibited under the acceptable use policy?",
        "Cryptocurrency mining, sharing credentials and installing unlicensed software",
        "POL-004",
    ),
    ("Q022", "In which year was Northwind Signal first released?", "2019", "FAQ-001"),
    ("Q023", "What is Northwind Signal?", "real-time analytics dashboard", "FAQ-001"),
    ("Q024", "How many dashboards does the Team tier include?", "ten dashboards", "FAQ-002"),
    ("Q025", "How many seats are included in the Signal Team tier?", "five seats", "FAQ-002"),
    (
        "Q026",
        "What does the Enterprise tier add over Team?",
        "audit logs and a dedicated support channel",
        "FAQ-002",
    ),
    ("Q027", "In which year was Northwind Beacon introduced?", "2021", "FAQ-003"),
    (
        "Q028",
        "Through which channels does Beacon deliver notifications?",
        "email, SMS and webhook",
        "FAQ-003",
    ),
    ("Q029", "After how long do unacknowledged Beacon alerts escalate?", "15 minutes", "FAQ-004"),
    (
        "Q030",
        "Who is notified if an alert is unacknowledged for one hour?",
        "the engineering manager",
        "FAQ-004",
    ),
    (
        "Q031",
        "Which data sources can Signal read from?",
        "PostgreSQL, MySQL and any S3-compatible object storage",
        "FAQ-005",
    ),
    ("Q032", "In which year was legacy Oracle support retired?", "2023", "FAQ-005"),
    (
        "Q033",
        "How many API requests per minute are allowed on the Team tier?",
        "600 requests per minute",
        "FAQ-006",
    ),
    (
        "Q034",
        "What rate limit can Enterprise customers request?",
        "2400 requests per minute",
        "FAQ-006",
    ),
    ("Q035", "How long is the product trial?", "14 days", "FAQ-007"),
    ("Q036", "What discount applies to annual payment?", "10 percent", "FAQ-007"),
    ("Q037", "During which hours does standard support operate?", "09:00 to 17:00 UTC", "FAQ-008"),
    (
        "Q038",
        "What response target do Enterprise customers get for critical issues?",
        "one hour",
        "FAQ-008",
    ),
    ("Q039", "Since which year has the EU data region been available?", "2022", "FAQ-009"),
    ("Q040", "What is the default data region?", "us-east", "FAQ-009"),
    ("Q041", "Which single sign-on protocols are supported?", "SAML 2.0 and OIDC", "FAQ-010"),
    (
        "Q042",
        "Which tiers use local accounts with enforced MFA?",
        "Starter and Team tiers",
        "FAQ-010",
    ),
    ("Q043", "When do new joiners receive their laptop?", "day one", "HRN-001"),
    ("Q044", "For how long is a new joiner paired with a buddy?", "two weeks", "HRN-001"),
    ("Q045", "How long does the probation period last?", "six months", "HRN-002"),
    (
        "Q046",
        "In which month does the structured probation review take place?",
        "month five",
        "HRN-002",
    ),
    ("Q047", "What is the annual training budget per employee?", "1500 dollars", "HRN-003"),
    ("Q048", "What are the core working hours?", "10:00 to 15:00 local time", "HRN-004"),
    (
        "Q049",
        "How many weeks of parental leave do primary caregivers receive?",
        "18 weeks",
        "HRN-005",
    ),
    (
        "Q050",
        "How many weeks of parental leave do secondary caregivers receive?",
        "6 weeks",
        "HRN-005",
    ),
    ("Q051", "How many wellness days do employees get per year?", "two wellness days", "HRN-006"),
    ("Q052", "How often are laptops refreshed?", "every three years", "HRN-007"),
    ("Q053", "What is the referral bonus?", "1000 dollars", "HRN-008"),
    (
        "Q054",
        "When is the referral bonus paid?",
        "after the new hire completes six months",
        "HRN-008",
    ),
    ("Q055", "In which months do performance reviews run?", "June and December", "HRN-009"),
    ("Q056", "Which review cycle governs promotion decisions?", "the June cycle", "HRN-009"),
    (
        "Q057",
        "How soon after departure does the exit interview take place?",
        "within five working days",
        "HRN-010",
    ),
    (
        "Q058",
        "How often does Northwind Signal ship a production release?",
        "every two weeks",
        "ENG-001",
    ),
    ("Q059", "On which day do Signal production releases ship?", "Tuesdays", "ENG-001"),
    ("Q060", "Which environments does the platform run?", "dev, staging and production", "ENG-002"),
)
