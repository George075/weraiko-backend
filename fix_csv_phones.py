import csv

input_file = '/root/batch2_remake.csv'
output_file = '/root/batch2_clean.csv'

with open(input_file, mode='r', encoding='cp1252') as infile, open(output_file, mode='w', encoding='utf-8', newline='') as outfile:
    reader = csv.DictReader(infile)
    writer = csv.DictWriter(outfile, fieldnames=reader.fieldnames)
    writer.writeheader()

    for row in reader:
        phone = row.get('Contact Phone', '').strip()
        if 'E+' in phone.upper() or '.' in phone:
            # If it's scientific notation, we can't recover the exact digits.
            # We will replace it with a placeholder like '254XXXXXXXXX'
            row['Contact Phone'] = '254700000000'
            print(f"⚠️ Corrupted number for {row['Name']}: {phone} -> set to placeholder.")
        
        writer.writerow(row)

print(f"\n✅ Cleaned CSV saved to {output_file}")
