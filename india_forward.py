"""V4-F: sixteen kinds of people the owner knows, two pictures and one short WhatsApp text for each, in Telugu, Hindi and English.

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
    'bills': ('Small shop that writes bills', 'bill-book-sheet', {
        'te': 'నమస్తే! బిల్లులు రాయడానికి, ఏ బిల్లు డబ్బు ఇంకా రాలేదో చూడటానికి ఒక ఉచిత Excel ఫైల్ ఉంది. తెలుగులో ఉంది.\n{link}\nఫోన్\u200cలో కూడా తెరుచుకుంటుంది.',
        'hi': 'नमस्ते! बिल लिखने और किस बिल का पैसा बाकी है, यह देखने के लिए एक मुफ़्त Excel फ़ाइल है। हिंदी में है।\n{link}\nफ़ोन पर भी खुलती है।',
        'en': 'Hello! Here is a free Excel file to write bills and to see which ones are not paid yet. In Telugu, Hindi and English.\n{link}\nIt also opens on a phone.'}),
    'tiffin': ('Tiffin service or mess', 'tiffin-service-sheet', {
        'te': 'నమస్తే! టిఫిన్ సర్వీస్ వాళ్ల కోసం ఒక ఉచిత Excel ఫైల్ ఉంది. ఎవరికి ఎన్ని భోజనాలు, ఏ రోజు వద్దన్నారు, ఎంత బాకీ: అన్నీ అదే లెక్కిస్తుంది.\n{link}\nమీకు పనికొస్తే వాడండి.',
        'hi': 'नमस्ते! टिफ़िन सर्विस वालों के लिए एक मुफ़्त Excel फ़ाइल है। किसके कितने टिफ़िन, कौन-सा दिन बंद, कितना बाकी: खुद गिनती है।\n{link}\nकाम आए तो इस्तेमाल करें।',
        'en': 'Hello! Here is a free Excel file for a tiffin service. It counts the meals of each customer, the days off and what is still to pay.\n{link}\nUse it if it helps.'}),
    'hostel': ('Hostel or PG owner', 'hostel-pg-rent-sheet', {
        'te': 'నమస్తే! హాస్టల్, PG నడిపేవాళ్ల కోసం ఒక ఉచిత Excel ఫైల్ ఉంది: గదులు, అద్దె, డిపాజిట్, కరెంటు. ఈ నెల ఎవరు ఇవ్వాలో అదే చూపిస్తుంది.\n{link}\nతెలుగులో ఉంది.',
        'hi': 'नमस्ते! हॉस्टल और PG चलाने वालों के लिए एक मुफ़्त Excel फ़ाइल है: कमरे, किराया, डिपॉज़िट, बिजली। इस महीने किसका बाकी है, खुद दिखाती है।\n{link}\nहिंदी में है।',
        'en': 'Hello! Here is a free Excel file for a hostel or PG: rooms, rent, deposit and electricity. It shows who still has to pay this month.\n{link}'}),
    'medical': ('Medical shop owner', 'medical-shop-stock-expiry-sheet', {
        'te': 'నమస్తే! మెడికల్ షాప్ స్టాక్ రాసుకోవడానికి ఒక ఉచిత Excel ఫైల్ ఉంది. ఏ సరుకు తేదీ ముగుస్తుందో, ఏం కొనాలో ముందే చూపిస్తుంది.\n{link}\nఇది లెక్కల కోసం మాత్రమే, మందుల సలహా కాదు.',
        'hi': 'नमस्ते! मेडिकल दुकान का स्टॉक लिखने के लिए एक मुफ़्त Excel फ़ाइल है। किस माल की तारीख खत्म हो रही है और क्या खरीदना है, पहले ही दिखाती है।\n{link}\nयह सिर्फ़ हिसाब के लिए है, दवा की सलाह नहीं।',
        'en': 'Hello! Here is a free Excel file for a medical shop: stock, last dates and purchases. It shows early what ends soon and what to buy.\n{link}\nIt only keeps records, no advice about medicine.'}),
    'mobile': ('Mobile repair shop', 'mobile-repair-job-sheet', {
        'te': 'నమస్తే! మొబైల్ రిపేర్ షాప్ కోసం ఒక ఉచిత Excel ఫైల్ ఉంది. ఏ ఫోన్, ఏ సమస్య, ఎంత అడ్వాన్స్, ఎప్పుడు ఇవ్వాలి: అన్నీ ఒకే చోట.\n{link}\nతెలుగులో ఉంది, ఫోన్\u200cలో కూడా తెరుచుకుంటుంది.',
        'hi': 'नमस्ते! मोबाइल रिपेयर दुकान के लिए एक मुफ़्त Excel फ़ाइल है। कौन-सा फ़ोन, क्या खराबी, कितना एडवांस, कब देना है: सब एक जगह।\n{link}\nहिंदी में है, फ़ोन पर भी खुलती है।',
        'en': 'Hello! Here is a free Excel file for a mobile repair shop: phone, problem, advance and the day to give it back, all in one place.\n{link}\nIt also opens on a phone.'}),
    'gym': ('Gym owner', 'gym-member-fees-sheet', {
        'te': 'నమస్తే! జిమ్ నడిపేవాళ్ల కోసం ఒక ఉచిత Excel ఫైల్ ఉంది. ఎవరి ప్లాన్ ఈ వారం ముగుస్తుందో, ఎవరికి ఫోన్ చేయాలో అదే చూపిస్తుంది.\n{link}\n30 పేర్ల వరకు ఉచితం.',
        'hi': 'नमस्ते! जिम चलाने वालों के लिए एक मुफ़्त Excel फ़ाइल है। इस हफ़्ते किसका प्लान खत्म हो रहा है और किसे फ़ोन करना है, खुद दिखाती है।\n{link}\n30 नामों तक मुफ़्त।',
        'en': 'Hello! Here is a free Excel file for a gym. It shows whose plan ends this week and whom to call.\n{link}\nFree for up to 30 names.'}),
    'cable': ('Cable or internet collection', 'cable-internet-collection-sheet', {
        'te': 'నమస్తే! కేబుల్, ఇంటర్నెట్ వసూళ్ల కోసం ఒక ఉచిత Excel ఫైల్ ఉంది. ఏ వీధిలో ఏ ఇల్లు ఇంకా ఇవ్వాలో వెళ్లే ముందే కనిపిస్తుంది.\n{link}\n30 ఇళ్ల వరకు ఉచితం.',
        'hi': 'नमस्ते! केबल और इंटरनेट कलेक्शन के लिए एक मुफ़्त Excel फ़ाइल है। किस गली में किस घर का बाकी है, निकलने से पहले दिखता है।\n{link}\n30 घरों तक मुफ़्त।',
        'en': 'Hello! Here is a free Excel file for cable and internet collection. Before you walk you see which homes in which street still have to pay.\n{link}\nFree for up to 30 homes.'}),
    'dance': ('Dance or music teacher', 'dance-music-class-fees-sheet', {
        'te': 'నమస్తే! డాన్స్, సంగీతం టీచర్ల కోసం ఒక ఉచిత Excel ఫైల్ ఉంది: బ్యాచ్\u200cలు, నెల ఫీజు, డ్రెస్ డబ్బు, ఖాళీ సీట్లు.\n{link}\nతెలుగులో ఉంది. 30 మంది వరకు ఉచితం.',
        'hi': 'नमस्ते! डांस और संगीत सिखाने वालों के लिए एक मुफ़्त Excel फ़ाइल है: बैच, महीने की फ़ीस, ड्रेस का पैसा, खाली सीटें।\n{link}\nहिंदी में है। 30 बच्चों तक मुफ़्त।',
        'en': 'Hello! Here is a free Excel file for dance and music teachers: batches, monthly fees, costume money and free seats.\n{link}\nFree for up to 30 students.'}),
    'driving': ('Driving school', 'driving-school-lesson-sheet', {
        'te': 'నమస్తే! డ్రైవింగ్ స్కూల్ కోసం ఒక ఉచిత Excel ఫైల్ ఉంది. ఎవరికి ఎన్ని క్లాసులు మిగిలాయి, టెస్ట్ ఏ రోజు, కారు కాగితాలు ఎప్పటి వరకు: అన్నీ కనిపిస్తాయి.\n{link}\nమీకు పనికొస్తే వాడండి.',
        'hi': 'नमस्ते! ड्राइविंग स्कूल के लिए एक मुफ़्त Excel फ़ाइल है। किसकी कितनी क्लास बची हैं, टेस्ट किस दिन है, गाड़ी के काग़ज़ कब तक हैं: सब दिखता है।\n{link}\nकाम आए तो इस्तेमाल करें।',
        'en': 'Hello! Here is a free Excel file for a driving school: lessons left, test days, fees and until when the car papers run.\n{link}\nUse it if it helps.'}),
    'pickle': ('Pickle or home food seller', 'home-food-pickle-order-sheet', {
        'te': 'నమస్తే! ఇంట్లో పచ్చళ్లు, పొడులు, స్వీట్లు చేసి అమ్మేవాళ్ల కోసం ఒక ఉచిత Excel ఫైల్ ఉంది. ఏ ఆర్డర్ పంపాలి, ఒక జార్\u200cకి ఎంత ఖర్చు: అదే చూపిస్తుంది.\n{link}\nతెలుగులో ఉంది.',
        'hi': 'नमस्ते! घर से अचार, पाउडर, मिठाई बनाकर बेचने वालों के लिए एक मुफ़्त Excel फ़ाइल है। कौन-सा ऑर्डर भेजना है और एक जार कितने का पड़ता है, खुद दिखाती है।\n{link}\nहिंदी में है।',
        'en': 'Hello! Here is a free Excel file for people who sell pickles and home food: orders to send, parcel numbers and what one jar costs you.\n{link}\nIt also opens on a phone.'}),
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
