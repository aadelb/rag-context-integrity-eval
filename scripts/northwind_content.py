"""Hand-authored document content for the fictional Northwind Analytics corpus.

This module holds the canonical text of the 40 company documents; the 60
gold-answer questions live in ``northwind_questions.py``. All names, products
and places are fictional.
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
