"""V4-F: six kinds of people the owner knows, two pictures and one short WhatsApp text for each, in Telugu, Hindi and English.

The free file comes first; nothing is sold in the text. text(person, language, link) -> ready words. picture(person, language) -> file.
RULES: one card for the owner. Texts are written with care and not yet checked by a native reader.
"""
from pathlib import Path

FORWARD = Path(__file__).resolve().parent / 'site_assets' / 'india' / 'forward'
LANGUAGES = ('te', 'hi', 'en')
# person: (what the owner calls them, page on the site under /india/, {language: text})
PEOPLE = {
    'shop': ('Kirana shop owner', 'kirana-udhaar-stock-sheet', {
        'te': 'నమస్తే! షాప్‌లో ఉద్దర, అమ్మకాలు, స్టాక్ రాసుకోవడానికి ఒక ఉచిత Excel ఫైల్ తయారు చేశాం. తెలుగులో ఉంది, ఫోన్‌లో కూడా తెరుచుకుంటుంది.\n{link}\nమీకు పనికొస్తే వాడండి. ఏదైనా అర్థం కాకపోతే నన్ను అడగండి.',
        'hi': 'नमस्ते! दुकान का उधार, बिक्री और स्टॉक लिखने के लिए हमने एक मुफ़्त Excel फ़ाइल बनाई है। हिंदी में है, फ़ोन पर भी खुलती है।\n{link}\nकाम आए तो इस्तेमाल करें। कुछ समझ न आए तो मुझसे पूछें।',
        'en': 'Hello! We made a free Excel file for a shop: udhaar, daily sales and stock. It is in Telugu, Hindi and English and also opens on a phone.\n{link}\nUse it if it helps. If something is not clear, ask me.'}),
    'teacher': ('Tuition teacher', 'tuition-fees-attendance-sheet', {
        'te': 'నమస్తే! ట్యూషన్ ఫీజు, హాజరు, మార్కులు ఒకే చోట రాసుకోవడానికి ఒక ఉచిత Excel ఫైల్ ఉంది. ఈ నెల ఎవరి ఫీజు బాకీ ఉందో అదే చూపిస్తుంది.\n{link}\n30 మంది విద్యార్థుల వరకు ఉచితం.',
        'hi': 'नमस्ते! ट्यूशन की फ़ीस, हाज़िरी और नंबर एक जगह लिखने के लिए एक मुफ़्त Excel फ़ाइल है। इस महीने किसकी फ़ीस बाकी है, यह खुद दिखाती है।\n{link}\n30 छात्रों तक मुफ़्त।',
        'en': 'Hello! Here is a free Excel file for tuition teachers: fees, absent days and marks in one place. It shows by itself who has not paid this month.\n{link}\nFree for up to 30 students.'}),
    'tailor': ('Tailor or boutique', 'tailor-order-measurement-sheet', {
        'te': 'నమస్తే! కస్టమర్ల కొలతలు, ఆర్డర్లు, డెలివరీ తేదీలు రాసుకోవడానికి ఒక ఉచిత Excel ఫైల్ ఉంది. ఈ వారం ఏ బట్టలు ఇవ్వాలో అదే చూపిస్తుంది.\n{link}\nఫోన్‌లో కూడా తెరుచుకుంటుంది.',
        'hi': 'नमस्ते! ग्राहकों के नाप, ऑर्डर और डिलीवरी की तारीख लिखने के लिए एक मुफ़्त Excel फ़ाइल है। इस हफ़्ते कौन-से कपड़े देने हैं, यह खुद दिखाती है।\n{link}\nफ़ोन पर भी खुलती है।',
        'en': 'Hello! Here is a free Excel file for tailors: measurements, orders and delivery days. It shows what has to be ready this week.\n{link}\nIt also opens on a phone.'}),
    'society': ('Society or apartment secretary', 'housing-society-maintenance-sheet', {
        'te': 'నమస్తే! అపార్ట్‌మెంట్ మెయింటెనెన్స్ వసూళ్లు, ఖర్చులు రాసుకోవడానికి ఒక ఉచిత Excel ఫైల్ ఉంది. ఏ ఫ్లాట్ ఇంకా ఇవ్వాలో అదే చూపిస్తుంది.\n{link}\n30 ఫ్లాట్ల వరకు ఉచితం.',
        'hi': 'नमस्ते! सोसायटी का मेंटेनेंस और खर्च लिखने के लिए एक मुफ़्त Excel फ़ाइल है। किस फ़्लैट का बाकी है, यह खुद दिखाती है।\n{link}\n30 फ़्लैट तक मुफ़्त।',
        'en': 'Hello! Here is a free Excel file for a housing society: maintenance, expenses and complaints. It shows which flats still have to pay.\n{link}\nFree for up to 30 flats.'}),
    'student': ('Student with an exam', 'exam-study-planner', {
        'te': 'హాయ్! పరీక్షకు చదివేవాళ్ల కోసం ఒక ఉచిత స్టడీ ప్లానర్ PDF ఉంది: నెల, వారం, చాప్టర్లు, మాక్ టెస్టులు, తప్పుల పేజీ. ప్రింట్ చేసుకుని వాడొచ్చు.\n{link}\nపేజీలు ఇంగ్లీష్‌లో ఉన్నాయి, మీరు ఏ భాషలోనైనా రాసుకోవచ్చు.',
        'hi': 'हाय! परीक्षा की तैयारी करने वालों के लिए एक मुफ़्त स्टडी प्लानर PDF है: महीना, हफ़्ता, अध्याय, मॉक टेस्ट और गलतियों का पेज। प्रिंट करके इस्तेमाल करें।\n{link}\nपेज अंग्रेज़ी में हैं, आप किसी भी भाषा में लिख सकते हैं।',
        'en': 'Hi! Here is a free study planner PDF for anyone with an exam: month, week, chapters, mock tests and a page for mistakes. Print it and write on it.\n{link}'}),
    'parent': ('Parent who runs the home', 'ghar-kharch-budget-sheet', {
        'te': 'నమస్తే! ఇంటి ఖర్చులు, అద్దె, స్కూల్ ఫీజు, పండుగలు ఒకే పేజీలో చూసుకోవడానికి ఒక ఉచిత Excel ఫైల్ ఉంది. తెలుగులో ఉంది.\n{link}\nఫోన్‌లో కూడా తెరుచుకుంటుంది.',
        'hi': 'नमस्ते! घर का खर्च, किराया, स्कूल फ़ीस और त्योहार एक पेज पर देखने के लिए एक मुफ़्त Excel फ़ाइल है। हिंदी में है।\n{link}\nफ़ोन पर भी खुलती है।',
        'en': 'Hello! Here is a free Excel file for the home: daily spending, rent, school fees and festivals on one page, in Telugu, Hindi and English.\n{link}\nIt also opens on a phone.'}),
}
CALENDAR = ('Everybody, for the new year', 'calendar-2027', {
    'te': 'నమస్తే! 2027 భారత్ క్యాలెండర్, ప్రభుత్వ సెలవులతో, తెలుగులో ఉచితంగా ఉంది. ప్రింట్ చేసి ఇంట్లో లేదా షాప్‌లో పెట్టుకోవచ్చు.\n{link}\nమీ రాష్ట్ర సెలవులు వేరుగా ఉండవచ్చు, అవి రాసుకోండి.',
    'hi': 'नमस्ते! सरकारी छुट्टियों के साथ 2027 का भारत कैलेंडर हिंदी में मुफ़्त है। प्रिंट करके घर या दुकान में लगाएँ।\n{link}\nआपके राज्य की छुट्टियाँ अलग हो सकती हैं, उन्हें लिख लें।',
    'en': 'Hello! Here is a free India 2027 calendar with the public holidays, in English, Hindi and Telugu. Print it for your home or shop.\n{link}\nYour state may have other holidays: write them in.'})
RULES = ('Mimmalni telisina vaallaki, groups ki matrame pampandi.', 'Oka group ki oke message. Rendo sari pampakandi.', 'Evaraina "vaddu" ante akkade aapandi, sorry cheppandi.',
         'Group admin rules mundu chudandi.', 'Vaalla peru, phone number robot ki pampakandi.')


def row_of(person):
    return CALENDAR if person == 'calendar' else PEOPLE[person]


def link(person, base):
    return f"{base.rstrip('/')}/india/{row_of(person)[1]}/"


def text(person, language, url):
    return row_of(person)[2][language].format(link=url)


def picture(person, language):
    """The square picture; the English text goes with the Telugu one."""
    if person == 'calendar':
        return FORWARD.parent / 'india-calendar-2027.jpg'
    return FORWARD / f"{person}-{'te' if language == 'en' else language}.jpg"
