"""V4-H-2: ten usual questions about the India files, with an answer in Telugu that the owner copies. Nothing is sent from here.

Facts used: the files have 30 rows (free) or 300 and more; Google Sheets opens .xlsx on a phone; buyers in India see UPI at checkout.
Written with care, not yet checked by a native reader.
"""
import re

# (short name, the question as people type it, words that find it, answer)
ANSWERS = (
    ('phone', 'Phone lo panichestunda?', r'phone|mobile|ఫోన్|ఫోను', 'అవును. ఫోన్‌లో ఉచిత Google Sheets యాప్ వేసుకుని ఫైల్ తెరవండి. పెద్ద జాబితాలు టైప్ చేయడానికి కంప్యూటర్ సులభం.'),
    ('excel', 'Excel ledu, ela?', r'excel|ఎక్సెల్', 'Excel అవసరం లేదు. Google Sheets ఉచితం, అదే ఫైల్ దానిలో తెరుచుకుంటుంది.'),
    ('upi', 'UPI aa?', r'upi|gpay|phonepe|paytm|యూపీఐ', 'ఉచిత ఫైల్‌కి డబ్బు అక్కర్లేదు. పూర్తి ఫైల్ కొనేటప్పుడు భారత్‌లో ఉన్నవారికి పేమెంట్ పేజీలో UPI కనిపిస్తుంది.'),
    ('free', 'Free aa? Enduku free?', r'free|uchit|ఉచిత', 'అవును, ఈ ఫైల్ ఉచితం. ప్రతి జాబితాలో 30 వరుసలు ఉంటాయి. ఎక్కువ వరుసలు కావాలంటే పూర్తి ఫైల్ షాప్‌లో ఉంటుంది, కొనడం మీ ఇష్టం.'),
    ('telugu', 'Telugu lo vastunda?', r'telugu|hindi|bhasha|language|తెలుగు|భాష', 'అవును. Settings ట్యాబ్‌లో English, हिन्दी, తెలుగు ఎంచుకోవచ్చు. మీరు రాసిన వరుసలు అలాగే ఉంటాయి.'),
    ('price', 'Full file entha?', r'entha|price|rate|cost|ధర|ఎంత', 'పూర్తి ఫైల్ ధర దాని పేజీలో కనిపిస్తుంది. ముందు ఉచిత ఫైల్ వాడి చూడండి, సరిపోతే అదే చాలు.'),
    ('safe', 'Naa data evariki veltundi?', r'data|safe|private|secret|డేటా', 'ఫైల్ మీ ఫోన్‌లో లేదా మీ Google Driveలో ఉంటుంది. మీరు రాసింది మాకు రాదు, మేము చూడలేము.'),
    ('tax', 'GST, tax lekka chestunda?', r'gst|tax|టాక్స్|పన్ను', 'లేదు. ఇది మీ సొంత లెక్కలు రాసుకోవడానికి మాత్రమే. పన్ను విషయాలు మీ అకౌంటెంట్‌ని అడగండి.'),
    ('open', 'File open avvatledu', r'open|download|avvatle|work avv|తెరు|ఓపెన్', 'ముందు ఫైల్ డౌన్‌లోడ్ అయిందో చూడండి. తర్వాత Google Sheets యాప్ తెరిచి, ఫోల్డర్ గుర్తు నొక్కి, ఆ ఫైల్ ఎంచుకోండి. అయినా తెరుచుకోకపోతే స్క్రీన్‌షాట్ పంపండి.'),
    ('own', 'Naa shop ki marchagalara?', r'march|change|custom|naa shop|మార్చ', 'పేర్లు, రకాలు Settings ట్యాబ్‌లో మీరే మార్చుకోవచ్చు. ఇంకా వేరేగా కావాలంటే ఏం కావాలో ఒక మెసేజ్‌లో రాయండి, చేయగలమో చూసి చెబుతాం.'),
)
ORDER = ('tax', 'upi', 'own', 'open', 'safe', 'excel', 'telugu', 'phone', 'price', 'free')       # the more special word wins


def find(question):
    """(question, answer) for a number 1-10 or for the words of a question, else None."""
    text = str(question or '').strip().lower()
    if text.isdigit():
        return ANSWERS[int(text) - 1][1::2] if 1 <= int(text) <= len(ANSWERS) else None
    rows = {row[0]: row for row in ANSWERS}
    return next((rows[name][1::2] for name in ORDER if re.search(rows[name][2], text)), None)
