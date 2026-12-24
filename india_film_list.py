"""V4-G: the films for India that india_film.py makes. The finished files stay in .jobs/v4-films, outside git:
secret_guard reads a film as text and takes random bytes for addresses (docs/V4-HANDOFF-secret-guard.patch asks the lead)."""
from pathlib import Path

STORE = Path(__file__).resolve().parent / '.jobs' / 'v4-films'
# name: (workbook, language, tab that is typed, columns of it, question, words over the typing)
FILMS = {
    'shop-evening-te': ('kirana', 'te', 'Udhaar', 5, 'సాయంత్రం ఉద్దర లెక్క ఎంత?', 'ఉద్దర రాయండి'),
    'fees-today-te': ('tuition', 'te', 'Fees', 5, 'ఈ రోజు ఫీజు ఎవరు ఇచ్చారు?', 'వచ్చిన ఫీజు రాయండి'),
    'tailor-delivery-te': ('tailor', 'te', 'Orders', 6, 'ఈ వారం ఏ బట్టలు ఇవ్వాలి?', 'ఆర్డర్ రాయండి'),
    'society-paid-te': ('society', 'te', 'Receipts', 5, 'మెయింటెనెన్స్ ఎవరు ఇచ్చారు?', 'వసూలు రాయండి'),
    'bills-paid-hi': ('billbook', 'hi', 'Payments', 4, 'किस बिल का पैसा आ गया?', 'आया हुआ पैसा लिखें'),
    'tiffin-month-hi': ('tiffin', 'hi', 'Payments', 4, 'टिफ़िन का हिसाब कौन रखे?', 'मिला हुआ पैसा लिखें'),
    'hostel-rent-hi': ('hostel', 'hi', 'Rent Received', 5, 'किसका किराया आ गया?', 'मिला हुआ किराया लिखें'),
    'home-money-hi': ('family', 'hi', 'Spending', 5, 'इस महीने पैसा कहाँ गया?', 'रोज़ का खर्च लिखें'),
}
