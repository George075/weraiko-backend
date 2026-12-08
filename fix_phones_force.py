import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'weraiko.settings')
django.setup()

from accounts.models import Organization

def fix_phones():
    orgs = Organization.objects.all()
    fixed = 0

    for org in orgs:
        phone = org.contact_phone
        
        if phone and 'E+' in phone.upper():
            try:
                # Convert '2.54207E+11' to '254207000000'
                num = int(float(phone))
                # Format as a string, ensuring it starts with 254
                formatted = str(num)
                
                org.contact_phone = formatted
                org.save()
                fixed += 1
                print(f"Fixed {org.name}: {phone} -> {formatted}")
            except Exception as e:
                print(f"Error fixing {org.name}: {e}")

    print(f"\n✅ Fixed {fixed} phone numbers.")

if __name__ == '__main__':
    fix_phones()
