import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import core.db as db
from core import app_settings

# Initialize DB (uses SQLite fallback)
db.init()

business_id = 1
print('Initial tax:', app_settings.get_tax(business_id))
print('Setting tax to 0.25')
res = app_settings.set_tax(business_id, 0.25)
print('set_tax returned', res)
print('After set, tax:', app_settings.get_tax(business_id))

# Reset to 0.19 for cleanup
app_settings.set_tax(business_id, 0.19)
print('Reset tax to', app_settings.get_tax(business_id))
