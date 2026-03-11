import csv

cols = [
    'award_id_piid',
    'total_dollars_obligated',
    'action_date',
    'action_date_fiscal_year',
    'funding_agency_name',
    'funding_sub_agency_name',
    'funding_office_name',
    'awarding_office_name',
    'recipient_uei',
    'cage_code',
    'transaction_description',
    'prime_award_base_transaction_description',
    'action_type',
    'product_or_service_code',
    'dod_acquisition_program_description',
    'major_program'
]

with open('FY2025_097_Contracts_Full_20260207_1.csv', 'r', newline='', encoding='utf-8') as infile, \
     open('usa_spending_2025_subset.csv', 'w', newline='', encoding='utf-8') as outfile:

    reader = csv.DictReader(infile)
    writer = csv.DictWriter(outfile, fieldnames=cols)
    writer.writeheader()
    count = 0
    for row in reader:
        writer.writerow({c: row[c] for c in cols})
        count += 1

print(f'Done. Rows written: {count:,}')
