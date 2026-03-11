import csv

INPUT_FILE = 'usa_spending_2025_subset.csv'
OUTPUT_FILE = 'usa_spending_2025_submarine_labeled.csv'

# False positive exclusion terms (food, unrelated contexts)
EXCLUSIONS = ['sandwich', 'hoagie', 'catering', 'sub roll', 'sub rolls', 'food service']

# --- Structured signal mappings ---

# dod_acquisition_program_description exact matches (case-insensitive)
ACQ_PROGRAM_MAP = {
    'ssn 774': 'Virginia-class (SSN 774)',
    'ssbn 826': 'Columbia-class (SSBN 826)',
    'ssbn 726': 'Ohio-class (SSBN/SSGN 726)',
    'ssgn 726': 'Ohio-class (SSBN/SSGN 726)',
    'ssn 688': 'Los Angeles-class (SSN 688)',
    'ssn 21':  'Seawolf-class (SSN 21)',
}

# funding_office_name / awarding_office_name keywords → program
OFFICE_PROGRAM_MAP = [
    ('ssn 774',        'Virginia-class (SSN 774)'),
    ('virginia class', 'Virginia-class (SSN 774)'),
    ('ssbn 826',       'Columbia-class (SSBN 826)'),
    ('columbia class', 'Columbia-class (SSBN 826)'),
    ('ssbn 726',       'Ohio-class (SSBN/SSGN 726)'),
    ('ssgn 726',       'Ohio-class (SSBN/SSGN 726)'),
    ('ohio class',     'Ohio-class (SSBN/SSGN 726)'),
    ('ssn 688',        'Los Angeles-class (SSN 688)'),
    ('los angeles class', 'Los Angeles-class (SSN 688)'),
    ('ssn 21',         'Seawolf-class (SSN 21)'),
    ('seawolf',        'Seawolf-class (SSN 21)'),
]

# Generic submarine office keywords (no specific program)
SUBMARINE_OFFICE_KEYWORDS = [
    'submarine', 'peo submarine', 'commander submarine',
    'naval submarine', 'ssbn', 'ssgn'
]

# product_or_service_code for combat ships (broad — requires Navy filter)
SHIP_PSC_CODES = {'1905', '1910'}

# Text-based program rules (fallback): (program, confidence, keywords)
PROGRAM_RULES = [
    ('Virginia-class (SSN 774)',    'high',   ['ssn 774', 'virginia class', 'virginia-class']),
    ('Ohio-class (SSBN/SSGN 726)', 'high',   ['ssbn 726', 'ssgn 726', 'ohio class', 'ohio-class']),
    ('Los Angeles-class (SSN 688)', 'high',  ['ssn 688', 'los angeles class', 'los angeles-class']),
    ('Seawolf-class (SSN 21)',      'high',   ['ssn 21', 'seawolf class', 'seawolf-class']),
    ('Columbia-class (SSBN 826)',   'high',   ['ssbn 826', 'columbia class', 'columbia-class']),
    ('Virginia-class (SSN 774)',    'medium', ['virginia']),
    ('Ohio-class (SSBN/SSGN 726)', 'medium', ['ohio']),
    ('Seawolf-class (SSN 21)',      'medium', ['seawolf']),
    ('Columbia-class (SSBN 826)',   'medium', ['columbia']),
    ('Submarine (unclassified)',    'low',    ['submarine']),
]


def is_navy(row):
    return (
        'navy' in row['funding_sub_agency_name'].lower() or
        row['award_id_piid'].upper().startswith('N')
    )


def is_excluded(text):
    return any(excl in text for excl in EXCLUSIONS)


def classify(row):
    desc = (
        row['transaction_description'].lower() + ' ' +
        row['prime_award_base_transaction_description'].lower()
    )
    acq = row['dod_acquisition_program_description'].strip().lower()
    funding_office = row['funding_office_name'].strip().lower()
    awarding_office = row['awarding_office_name'].strip().lower()
    psc = row['product_or_service_code'].strip()
    navy = is_navy(row)

    if is_excluded(desc):
        return '', ''

    # 1. dod_acquisition_program_description — highest structured signal
    for key, program in ACQ_PROGRAM_MAP.items():
        if key in acq:
            return program, 'high'

    # 2. funding_office_name or awarding_office_name — specific program office
    for office_text in (funding_office, awarding_office):
        for keyword, program in OFFICE_PROGRAM_MAP:
            if keyword in office_text:
                return program, 'high'
        for keyword in SUBMARINE_OFFICE_KEYWORDS:
            if keyword in office_text:
                return 'Submarine (unclassified)', 'medium'

    # 3. product_or_service_code 1905/1910 + Navy filter — medium confidence
    if psc in SHIP_PSC_CODES and navy:
        # Try to refine using description text first
        for program, confidence, keywords in PROGRAM_RULES:
            if confidence == 'high' and any(kw in desc for kw in keywords):
                return program, 'high'
        return 'Submarine (unclassified)', 'medium'

    # 4. Text description matching (fallback)
    for program, confidence, keywords in PROGRAM_RULES:
        if confidence in ('medium', 'low') and not navy:
            continue
        if any(kw in desc for kw in keywords):
            return program, confidence

    return '', ''


fieldnames_out = list(
    csv.DictReader(open(INPUT_FILE, newline='', encoding='utf-8')).fieldnames
) + ['submarine_program', 'match_confidence']

total = 0
labeled = 0
counts = {}

with open(INPUT_FILE, 'r', newline='', encoding='utf-8') as infile, \
     open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as outfile:

    reader = csv.DictReader(infile)
    writer = csv.DictWriter(outfile, fieldnames=fieldnames_out)
    writer.writeheader()

    for row in reader:
        total += 1
        program, confidence = classify(row)
        row['submarine_program'] = program
        row['match_confidence'] = confidence
        writer.writerow(row)

        if program:
            labeled += 1
            key = (program, confidence)
            counts[key] = counts.get(key, 0) + 1

print(f'Total rows processed : {total:,}')
print(f'Rows labeled         : {labeled:,}')
print(f'Rows unlabeled       : {total - labeled:,}')
print()
print(f'{"Program":<35} {"Confidence":<10} {"Count":>6}')
print('-' * 55)
for (program, confidence), count in sorted(counts.items(), key=lambda x: -x[1]):
    print(f'{program:<35} {confidence:<10} {count:>6}')
