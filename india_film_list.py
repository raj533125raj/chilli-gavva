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
    'medical-stock-te': ('medical', 'te', 'Purchases', 6, 'ఏ సరుకు తేదీ ముగుస్తోంది?', 'వచ్చిన సరుకు రాయండి'),
    'phone-ready-te': ('mobile', 'te', 'Payments', 4, 'ఏ ఫోన్ డబ్బు వచ్చింది?', 'వచ్చిన డబ్బు రాయండి'),
    'gym-plan-te': ('gym', 'te', 'Memberships', 6, 'ఎవరి ప్లాన్ ముగిసింది?', 'కొత్త ప్లాన్ రాయండి'),
    'cable-street-te': ('cable', 'te', 'Collection', 5, 'ఏ ఇళ్లు ఇంకా ఇవ్వాలి?', 'వసూలు రాయండి'),
    'dance-fees-te': ('dance', 'te', 'Fees', 5, 'డాన్స్ ఫీజు ఎవరు ఇచ్చారు?', 'వచ్చిన ఫీజు రాయండి'),
    'driving-fees-te': ('driving', 'te', 'Payments', 5, 'డ్రైవింగ్ ఫీజు ఎవరు ఇచ్చారు?', 'వచ్చిన ఫీజు రాయండి'),
    'pickle-orders-te': ('pickle', 'te', 'Orders', 7, 'ఏ ఆర్డర్ ముందు పంపాలి?', 'కొత్త ఆర్డర్ రాయండి'),
    'shop-evening-hi': ('kirana', 'hi', 'Udhaar', 5, 'शाम को उधार का हिसाब?', 'उधार लिखें'),
    'fees-today-hi': ('tuition', 'hi', 'Fees', 5, 'आज किसने फ़ीस दी?', 'आई हुई फ़ीस लिखें'),
    'gym-plan-hi': ('gym', 'hi', 'Memberships', 6, 'किसका जिम प्लान खत्म हुआ?', 'नया प्लान लिखें'),
    'cable-street-hi': ('cable', 'hi', 'Collection', 5, 'किस घर से पैसा बाकी है?', 'मिला हुआ पैसा लिखें'),
    'pickle-orders-hi': ('pickle', 'hi', 'Orders', 7, 'पहले कौन-सा ऑर्डर भेजना है?', 'नया ऑर्डर लिखें'),
}
