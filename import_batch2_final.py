import csv
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'weraiko.settings')
django.setup()

from accounts.models import Organization

def import_csv(file_path):
    with open(file_path, mode='r', encoding='cp1252') as file:
        reader = csv.DictReader(file)
        
        created_count = 0
        updated_count = 0
        
        for row in reader:
            name = row.get('Name', '').strip()
            if not name:
                continue
            
            # Look for the company by name
            org = Organization.objects.filter(name=name).first()
            
            # Extract data safely (using .get() with fallbacks)
            industry = row.get('Industry', 'Other').strip()
            website = row.get('Website', '').strip()
            brief_desc = row.get('Brief Description (SEO Summary)', '').strip()
            full_desc = row.get('Full Description (SEO Long-Form)', '').strip()
            email = row.get('Contact Email', '').strip()
            phone = row.get('Contact Phone', '').strip()
            address = row.get('Physical Address', '').strip()
            location = row.get('Location', 'Nairobi, Kenya').strip()
            
            # Handle the map link (which has different header names)
            map_link = row.get('Map Embed URL (Iframe Ready)', row.get('Map Link (Google Maps URL)', '')).strip()
            
            year_est = row.get('Year Established', '')
            try:
                year_est = int(float(year_est)) if year_est else None
            except ValueError:
                year_est = None

            if org:
                # Update existing
                org.industry = industry
                org.website = website
                org.brief_description = brief_desc
                org.description = full_desc
                org.contact_email = email
                org.contact_phone = phone
                org.physical_address = address
                org.location = location
                org.map_link = map_link
                org.year_established = year_est
                org.save()
                updated_count += 1
            else:
                # Create new
                Organization.objects.create(
                    name=name,
                    industry=industry,
                    website=website,
                    brief_description=brief_desc,
                    description=full_desc,
                    contact_email=email,
                    contact_phone=phone,
                    physical_address=address,
                    location=location,
                    map_link=map_link,
                    year_established=year_est,
                    is_active=True,
                    is_hiring=True
                )
                created_count += 1
                
        print(f"✅ Import Complete: {created_count} created, {updated_count} updated.")

if __name__ == '__main__':
    csv_file_path = '/root/batch2_final.csv' # Make sure this matches the uploaded file name
    import_csv(csv_file_path)
