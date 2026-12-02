"""Hand-written L1/L2 runbook knowledge base for common SAP incidents.

Each category has:
  patterns  - regex signals used by the rule-based classifier (deterministic, explainable)
  tcodes    - standard SAP transaction codes an L1/L2 analyst would open first
  causes    - most common root causes
  steps     - L1 runbook steps, in order
  ask       - information to request from the user if it is missing
  escalate  - when to hand over to L2/L3 instead of resolving at L1
"""

KB = {
    "idoc_error": {
        "label": "IDoc processing error",
        "patterns": [r"\bidocs?\b", r"status\s*(51|56|02|29|26)\b", r"\b(inbound|outbound)\b.*\b(orders|desadv|invoic|matmas|debmas)\b"],
        "tcodes": {"WE02 / WE05": "Display the IDoc and its status records", "BD87": "Reprocess the IDoc after the cause is fixed",
                   "WE19": "Test tool: copy and re-run the IDoc in a test system", "SM58": "Check tRFC calls if the IDoc never arrived"},
        "causes": ["Master data missing or blocked (customer, material, partner)", "Partner profile or port misconfigured",
                   "Mapping/value error in the incoming data", "Document locked by another user at posting time"],
        "steps": ["Open the IDoc in WE02 and read the status 51/56/02 message text", "Fix the cause named in the status text (usually master data)",
                  "Reprocess the IDoc in BD87", "Confirm the business document (sales order, invoice) was created"],
        "ask": ["IDoc number", "Message type (e.g. ORDERS, INVOIC)", "Status code shown"],
        "escalate": "Mapping or partner-profile changes, or many IDocs failing with the same error (likely an interface problem).",
    },
    "batch_job": {
        "label": "Background job failure",
        "patterns": [r"\bbatch\s*jobs?\b", r"\bbackground\s*jobs?\b", r"\bjob\b.*\b(cancel+ed|failed|aborted|stuck|not run)", r"\bsm37\b"],
        "tcodes": {"SM37": "Job overview: find the job, read the job log", "ST22": "Check for a runtime error (dump) at the failure time",
                   "SM21": "System log around the failure time", "SM50 / SM66": "Check work processes if the job is stuck in 'Active'"},
        "causes": ["Variant or selection parameters changed", "Short dump inside the job program", "Authorization of the job's user changed",
                   "Predecessor job or event did not run"],
        "steps": ["Find the job in SM37 and open its job log", "If the log points to a dump, open it in ST22 and note the error",
                  "Check the job user and variant were not changed", "Re-schedule the job once the cause is fixed and monitor the next run"],
        "ask": ["Job name", "Time it failed", "Is it a one-off or recurring job"],
        "escalate": "Program errors (dumps in custom code), or jobs that are business critical for period-end.",
    },
    "authorization": {
        "label": "Missing authorization",
        "patterns": [r"\bnot authori[sz]ed\b", r"\bno authori[sz]ation\b", r"\bauthori[sz]ation\b.*\b(missing|error|denied)", r"\bsu53\b", r"\baccess denied\b"],
        "tcodes": {"SU53": "Ask the user to run SU53 right after the error to show the failed check",
                   "SU01": "Display the user and assigned roles", "PFCG": "Review the role (changes go through the security team)"},
        "causes": ["Role not assigned or expired", "New transaction or org level not in the role", "Recent role change by security"],
        "steps": ["Ask the user to reproduce the error and run SU53 immediately", "Compare the failed object with the user's roles in SU01",
                  "Raise an access request with the missing object and business approval", "Confirm access once the role is assigned"],
        "ask": ["User ID", "Transaction code being used", "Screenshot of SU53"],
        "escalate": "Role changes must go to the security/GRC team with business approval. L1 should not edit roles.",
    },
    "short_dump": {
        "label": "Runtime error (short dump)",
        "patterns": [r"\bdump\b", r"\bruntime error\b", r"\bst22\b", r"\b(message_type_x|time_out|tsv_tnew_page_alloc_failed|dbif_rsql)", r"\bshort\s*dump\b"],
        "tcodes": {"ST22": "Read the dump: error type, program, line, and the 'what happened' text",
                   "SM21": "System log at the same time", "ST05": "SQL trace if it is a database/time-out issue (L2)"},
        "causes": ["Timeout on a large selection (TIME_OUT)", "Memory exhaustion on large data (TSV_TNEW_PAGE_ALLOC_FAILED)",
                   "Bug or missing data handling in custom code", "Database error"],
        "steps": ["Find the dump in ST22 by user and time", "Note the error type, program and transaction",
                  "If it's a TIME_OUT on a report, suggest narrower selection or running it in background", "Attach the dump details to the ticket"],
        "ask": ["Transaction and inputs used", "Time of the error", "Can it be reproduced"],
        "escalate": "Any dump in custom (Z) code, or repeated dumps across users. These need a developer (L3).",
    },
    "posting_period": {
        "label": "Posting period closed",
        "patterns": [r"\bposting period\b", r"\bperiod\b.*\b(not open|closed)\b", r"\bob52\b", r"\bmmpv\b"],
        "tcodes": {"OB52": "FI posting periods by variant and account type", "MMPV": "Materials Management period (MM side)",
                   "MMRV": "Display the current MM period"},
        "causes": ["Posting date falls in a period finance has closed", "MM period not moved forward at month start",
                   "User posting to the wrong date"],
        "steps": ["Check the posting date the user entered", "Check the period status in OB52 (FI) or MMRV (MM)",
                  "If the date is wrong, ask the user to correct it", "If the period should be open, route to the finance/period-close owner"],
        "ask": ["Company code", "Posting date used", "Document type / transaction"],
        "escalate": "Opening a closed period is a finance decision and usually needs controller approval.",
    },
    "credit_block": {
        "label": "Sales order credit block",
        "patterns": [r"\bcredit\b.*\b(block|limit|hold)", r"\bblocked\b.*\b(delivery|sales order|order)\b", r"\bvkm[13]\b", r"\bukm_bp\b"],
        "tcodes": {"VKM1 / VKM3": "Blocked sales documents: review and release", "UKM_BP": "Credit limit and exposure (S/4HANA credit management)",
                   "VA03": "Display the sales order and its status"},
        "causes": ["Customer exposure above credit limit", "Overdue open items", "Credit check rules on the order type"],
        "steps": ["Display the order in VA03 and confirm the credit status", "Check exposure vs limit in UKM_BP",
                  "Route to the credit controller for release decision", "Once released in VKM1/VKM3, confirm delivery can proceed"],
        "ask": ["Sales order number", "Customer number", "Urgency (shipping date)"],
        "escalate": "Release is a credit-control business decision; L1 should not release without approval.",
    },
    "pricing_error": {
        "label": "Pricing / condition error",
        "patterns": [r"\bpricing\b", r"\bcondition\b.*\b(missing|record|type)", r"\bpr00\b", r"\bincomplete\b.*\bpric", r"\bvk1[13]\b", r"\bwrong price\b"],
        "tcodes": {"VA03": "Order > Item > Conditions, then 'Analysis' to see why a condition was not found",
                   "VK13": "Display condition records", "VK11 / VK12": "Create/change condition records (business-owned)"},
        "causes": ["No valid condition record for the customer/material/date", "Record expired or created for wrong sales org",
                   "Pricing procedure determination issue (configuration)"],
        "steps": ["Open the item conditions in VA03 and run Pricing Analysis", "Check the missing condition in VK13 for the right key and validity",
                  "Ask the pricing team to create/extend the record", "Re-price the order (VA02, update pricing) and confirm"],
        "ask": ["Sales order and item", "Material and customer", "Expected price"],
        "escalate": "Pricing procedure or access-sequence changes are configuration (L2/L3).",
    },
    "transport": {
        "label": "Transport / change import issue",
        "patterns": [r"\btransport", r"\breturn code\s*(8|12)\b", r"\bstms\b", r"\bse(09|10)\b", r"\bimport\b.*\b(fail|error)"],
        "tcodes": {"STMS": "Transport Management: import queue and logs", "SE09 / SE10": "Transport organizer: objects in the request"},
        "causes": ["Missing predecessor transport", "Syntax error in a transported object", "Object locked in another request"],
        "steps": ["Open the import log in STMS and read the return code and error", "Check for missing dependent transports",
                  "Route to the owning developer with the log"],
        "ask": ["Transport request number", "Target system", "Return code"],
        "escalate": "Usually L2/Basis or the developer. L1 collects the log and routes it.",
    },
    "locked_record": {
        "label": "Record locked by another user",
        "patterns": [r"\blocked by\b", r"\bbeing processed by\b", r"\bsm12\b", r"\block entr"],
        "tcodes": {"SM12": "Lock entries: find who holds the lock and since when", "SM04": "User sessions"},
        "causes": ["Another user has the document open", "A session crashed and left a stale lock", "A background job is processing the object"],
        "steps": ["Find the lock in SM12 for the object", "Contact the holding user to exit the transaction",
                  "If the lock is stale and the user is not logged in, escalate for removal"],
        "ask": ["Document/object number", "Error text with the other user's ID"],
        "escalate": "Deleting lock entries can corrupt data. Only Basis/L2 after confirming the session is dead.",
    },
    "user_locked": {
        "label": "User locked / password reset",
        "patterns": [r"\buser\b.*\blocked\b", r"\bpassword\b", r"\bcan'?t log ?in\b", r"\bcannot log ?in\b", r"\blogin\b.*\b(fail|issue)"],
        "tcodes": {"SU01": "Unlock user / reset password (per policy)"},
        "causes": ["Too many wrong password attempts", "Password expired", "Validity date of the user ended"],
        "steps": ["Verify the requester's identity per policy", "Check lock reason and validity in SU01",
                  "Unlock or reset password", "Ask the user to log in and change the initial password"],
        "ask": ["User ID", "System/client"],
        "escalate": "Users locked by an administrator or with expired validity need manager approval.",
    },
}

PRIORITY_RULES = [
    ("P1", [r"\bproduction (is )?down\b", r"\bsystem (is )?down\b", r"\ball users\b", r"\boutage\b", r"\bcannot ship\b", r"\bplant\b.*\bstopped\b"]),
    ("P2", [r"\burgent\b", r"\bmonth[- ]end\b", r"\bperiod[- ]end\b", r"\bblocking\b", r"\bcustomer (is )?waiting\b", r"\btruck\b", r"\basap\b"]),
]
