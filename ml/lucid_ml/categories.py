"""Job category from title keywords. Used only to break down results, never as a model input."""

import re

# First match wins, so specific groups come before general ones.
_RULES = [
    ("Healthcare", r"nurs|\brn\b|\blpn\b|\blvn\b|\bcna\b|physician|doctor|medical|clinic|therap|pharma|dental|dentist|patient|surg|health|hospital|caregiver|radiolog|psych|veterinar|phlebotom|hygienist|optometr|\bemt\b|paramedic|sonograph|anesthe|patholog|technologist|dietitian|home care|direct support|\bmri\b|behavio"),
    ("Legal", r"attorney|lawyer|paralegal|legal|counsel\b|litigation|law clerk"),
    ("Education", r"teacher|teaching|tutor|professor|faculty|school|instructor|educator|academic|lecturer|principal investigator|preschool|curriculum|childcare|child care"),
    ("Software and data", r"software|developer|devops|\bdata\b|machine learning|\bai\b|cloud|full[- ]?stack|front[- ]?end|back[- ]?end|programmer|\bsre\b|cyber|information security|\bjava\b|python|\bsql\b|\bweb\b"),
    ("IT and support", r"\bit\b|information technology|network|systems? (?:admin|engineer|analyst)|help ?desk|desktop support|technical support|salesforce|\bsap\b|database|\berp\b"),
    ("Finance and accounting", r"account(?:ant|ing)|financ|audit|\btax\b|payroll|bookkeep|controller|\bcpa\b|bank|credit|treasury|invest|underwrit|accounts (?:payable|receivable)|billing|actuar|loan|mortgage|insurance|teller|claims|adjuster"),
    ("Human resources", r"human resources|\bhr\b|recruit|talent|people operations|benefits"),
    ("Marketing and creative", r"market|brand|content|social media|design(?:er)?\b(?!.*engineer)|creative|copywrit|\bseo\b|communications|public relations|editor|writer|photograph|video|graphic|merchandis"),
    ("Engineering", r"engineer|architect|\bcad\b|scientist|chemist|laborator|\blab\b|research"),
    ("Construction and trades", r"construct|electric|plumb|carpent|weld|hvac|superintendent|estimator|foreman|maintenance|mechanic|technician|installer|painter|roof|landscap|surveyor"),
    ("Manufacturing and logistics", r"warehouse|driver|logistic|supply chain|manufactur|production|machin|forklift|operator|assembl|shipping|inventory|procurement|buyer|purchas|dispatch|transport|delivery|quality|\bcdl\b|material handler|packag|fulfillment"),
    ("Hospitality and food", r"restaurant|\bcook\b|chef|server|bartender|barista|hotel|food|kitchen|housekeep|hospitality|catering|dishwasher|\bguest\b|\bhost(?:ess)?\b|culinary|event|crew member|coffee|team member|janitor|cleaner|custodian"),
    ("Sales and retail", r"sales|retail|store|account (?:executive|manager)|business development|cashier|\bkey ?holder|associate - part|territory|stock associate|stocker|beauty advisor"),
    ("Customer service", r"customer|call center|client serv|member serv|concierge"),
    ("Administrative", r"admin|assistant|receptionist|office|secretar|clerk|coordinator|data entry"),
    ("Management and consulting", r"manager|director|president|\bvp\b|chief|\bceo\b|\bcfo\b|consult|project|program|product|operations|analyst|strategy|supervisor|\blead\b|executive"),
]
_COMPILED = [(name, re.compile(pattern, re.I)) for name, pattern in _RULES]
OTHER = "Unclassified"


def category_of(title: str) -> str:
    return next((name for name, rx in _COMPILED if rx.search(title or "")), OTHER)
