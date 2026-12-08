import csv
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'weraiko.settings')
django.setup()

from accounts.models import Organization
from django.utils.text import slugify

def import_csv(file_path):
    with open(file_path, mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        
        updated_count = 0
        created_count = 0
        
        for row in reader:
            name = row.get('Name', '').strip()
            if not name:
                continue
            
            # Try to find the organization by NAME only
            org = Organization.objects.filter(name=name).first()
            
            if org:
                # It exists, update the fields
                org.industry = row.get('Industry', 'Other').strip()
                org.website = row.get('Website', '').strip()
                org.brief_description = row.get('Brief Description (SEO Summary)', '').strip()
                org.description = row.get('Full Description (SEO Long-Form)', '').strip()
                org.contact_email = row.get('Contact Email', '').strip()
                org.contact_phone = row.get('Contact Phone', '').strip()
                org.physical_address = row.get('Physical Address', '').strip()
                org.location = row.get('Location', 'Nairobi, Kenya').strip()
                org.map_link = row.get('Map Link', '').strip()
                
                year_est = row.get('Year Established', '')
                try:
                    org.year_established = int(float(year_est)) if year_est else None
                except ValueError:
                    pass
                    
                org.save()
                updated_count += 1
            else:
                # It doesn't exist, create a new one
                # The model's save() method will automatically generate a unique slug
                year_est = row.get('Year Established', '')
                try:
                    year_est = int(float(year_est)) if year_est else None
                except ValueError:
                    year_est = None

                Organization.objects.create(
                    name=name,
                    industry=row.get('Industry', 'Other').strip(),
                    website=row.get('Website', '').strip(),
                    brief_description=row.get('Brief Description (SEO Summary)', '').strip(),
                    description=row.get('Full Description (SEO Long-Form)', '').strip(),
                    contact_email=row.get('Contact Email', '').strip(),
                    contact_phone=row.get('Contact Phone', '').strip(),
                    physical_address=row.get('Physical Address', '').strip(),
                    location=row.get('Location', 'Nairobi, Kenya').strip(),
                    map_link=row.get('Map Link', '').strip(),
                    year_established=year_est,
                )
                created_count += 1
                
        print(f"✅ Import Complete: {created_count} created, {updated_count} updated.")

if __name__ == '__main__':
    csv_file_path = '/root/batch1.csv' 
    import_csv(csv_file_path)
